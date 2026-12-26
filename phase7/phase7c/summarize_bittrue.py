"""Audit full-pair records, integer accumulator budgets and detector sensitivity."""

from collections import defaultdict
import math

import numpy as np

from ofdm_isac_bittrue import OUTPUT, BASELINE, pair_key, read_csv, gen
from summarize_fixed_point import is_primary, is_generalization


COUNTS=("frames","cuts","confirmed","raw","removed_gate","absorbed","local_flags")


def validate_pairs(rows,archive):
    tables={name:{pair_key(r):r for r in archive if r["bits"]==name} for name in ("0","ema_template20")}
    actual={pair_key(r):r for r in rows}
    assert len(rows)==len(actual)==16832 and all(set(table)==set(actual) for table in tables.values())
    for key,r in actual.items():
        for name,table in tables.items():
            old=table[key]
            for field in ("frames","cuts","shift_cells","gate_cells","drift36","drift39","drift43","speed_m_s"):
                assert float(r[field])==float(old[field]),(key,name,field)
    return tables


def scopes(r):
    k=tuple(r[c] for c in ("coherence","speed_bins","interpath_phase","clutter_phase","echo","window"))
    if is_primary(r):
        yield ("primary_offset",*k)
        yield ("primary_pooled",*k[:3],"all",*k[4:])
    if is_generalization(r):yield ("generalization",*k)


def group_rows(rows,tables,individual=False):
    groups=defaultdict(lambda:defaultdict(float))
    for r in rows:
        scope_keys=list(scopes(r))
        for reference,table in tables.items():
            old=table[pair_key(r)]
            suffix="" if reference=="0" else "_vs_mixed"
            for scope in scope_keys:
                key=(int(r["replicate"]) if individual else 0,reference,*scope)
                a=groups[key]
                for k in COUNTS:
                    a[k]+=int(r[k]);a[f"ref_{k}"]+=int(old[k])
                for k in ("shift_cells","gate_cells"):
                    a[k]+=int(r[k])
                for k in ("index_flips","gate_flips"):
                    a[k]+=int(r[k+suffix])
                for k in ("shift_sq","absorption_error_sq"):
                    a[k]+=float(r[k+suffix])
                for k in ("shift_max","absorption_error_max"):
                    a[k]=max(a[k],float(r[k+suffix]))
                for frac in (12,16,20):a[f"local_flags_q{frac}"]+=int(r[f"local_flags_q{frac}"])
    out=[]
    for key,a in groups.items():
        row=dict(zip(("replicate","reference","scope","coherence","speed_bins","interpath_phase","clutter_phase","echo","window"),key))
        f,c=a["frames"],a["cuts"]
        row.update({k:int(a[k]) for k in (*COUNTS,*(f"ref_{k}" for k in COUNTS))})
        row.update(confirmed_pct=100*a["confirmed"]/f,absorbed_pct=100*a["absorbed"]/f,local_flags_pct=100*a["local_flags"]/c,
                   confirmed_delta_pp=100*(a["confirmed"]-a["ref_confirmed"])/f,
                   absorbed_delta_pp=100*(a["absorbed"]-a["ref_absorbed"])/f,
                   local_flags_delta=int(a["local_flags"]-a["ref_local_flags"]),
                   local_flags_allowance=max(5,math.ceil(0.1*a["ref_local_flags"])),
                   shift_rmse_bins=math.sqrt(a["shift_sq"]/a["shift_cells"]),shift_max_bins=a["shift_max"],
                   shift_flip_pct=100*a["index_flips"]/a["shift_cells"],gate_flip_pct=100*a["gate_flips"]/a["gate_cells"],
                   absorption_error_rmse_db=math.sqrt(a["absorption_error_sq"]/f),absorption_error_max_db=a["absorption_error_max"])
        for frac in (12,16,20):
            row[f"local_flags_q{frac}"]=int(a[f"local_flags_q{frac}"])
            row[f"local_delta_q{frac}"]=int(a[f"local_flags_q{frac}"]-a["local_flags"])
        row["performance_pass"]=abs(row["confirmed_delta_pp"])<=1 and row["absorbed_delta_pp"]<=1 and row["local_flags_delta"]<=row["local_flags_allowance"]
        row["passes"]=row["performance_pass"] and row["shift_rmse_bins"]<=0.025
        out.append(row)
    return out


def summarize_audit(rows):
    groups={}
    for r in rows:
        stage=r["source"],r["stage"]
        if stage not in groups:
            groups[stage]=dict(source=stage[0],stage=stage[1],narrow_width=int(r["narrow_width"]),middle_width=int(r["middle_width"]),
                               nominal_width=int(r["nominal_width"]),measurements=0,observed_required_bits=0,over_narrow=0,over_middle=0,over_nominal=0,saturation=0)
        a=groups[stage]
        for k in ("measurements","over_narrow","over_middle","over_nominal"):a[k]+=int(r[k])
        a["saturation"]+=int(r["saturation"] or 0)
        a["observed_required_bits"]=max(a["observed_required_bits"],int(r["observed_required_bits"]))
    return list(groups.values())


def summarize_sensitivity(rows):
    groups=defaultdict(lambda: [0,0,0])
    for r in rows:
        a=groups[r["kind"],int(r["fraction_bits"])];a[0]+=int(r["comparison_events"]);a[1]+=int(r["decision_changes"]);a[2]+=int(r["effective_changes"] or 0)
    return [dict(kind=k,fraction_bits=f,comparison_events=n,decision_changes=d,decision_change_pct=100*d/n,
                 effective_changes=e if k=="F99" else "") for (k,f),(n,d,e) in groups.items()]


def summarize_front(rows):
    assert len(rows)==704 and len({(r["replicate"],r["coherence"],r["speed_bins"],r["interpath_phase"],r["clutter_phase"],r["scenario"]) for r in rows})==704
    result=[]
    for name,sub in [("all",rows),*((echo,[r for r in rows if r["echo"]==echo]) for echo in ("empty","walk"))]:
        maximum=max(float(r["rmse"]) for r in sub);code=max(int(r["max_component_code_delta"]) for r in sub)
        result.append(dict(echo=name,frames=len(sub),mean_frame_rmse=float(np.mean([float(r["rmse"]) for r in sub])),
                           max_frame_rmse=maximum,max_complex_error=max(float(r["max_complex_error"]) for r in sub),
                           max_component_code_delta=code,component_code_flip_pct=100*sum(int(r["component_code_flips"]) for r in sub)/sum(int(r["components"]) for r in sub),
                           reference_local_flags=sum(int(r["reference_local_flags"]) for r in sub),integer_rd_local_flags=sum(int(r["integer_rd_local_flags"]) for r in sub),
                           detection_flips=sum(r["reference_detected"]!=r["integer_rd_detected"] for r in sub),passes=maximum<=1/2048 and code<=2))
    return result


def decision(pooled,individual,stats,saturation,front):
    result=[]
    overflow=sum(r["over_nominal"] for r in stats)
    sat=sum(int(r["kernel_storage_saturation"])+int(r["numpy_storage_saturation"]) for r in saturation)
    for reference in ("0","ema_template20"):
        p=[r for r in pooled if r["scope"]!="primary_pooled" and r["reference"]==reference]
        i=[r for r in individual if r["scope"]!="primary_pooled" and r["reference"]==reference]
        assert len(p)==96 and len(i)==768
        pf=sum(not r["passes"] for r in p);indf=sum(not r["passes"] for r in i)
        result.append(dict(reference=reference,pooled_failures=pf,individual_failures=indf,
                           individual_performance_failures=sum(not r["performance_pass"] for r in i),
                           individual_rmse_failures=sum(r["shift_rmse_bins"]>0.025 for r in i),
                           worst_pooled_rmse_bins=max(r["shift_rmse_bins"] for r in p),worst_individual_rmse_bins=max(r["shift_rmse_bins"] for r in i),
                           max_shift_bins=max(r["shift_max_bins"] for r in i),max_pooled_gate_flip_pct=max(r["gate_flip_pct"] for r in p),
                           max_pooled_detection_delta_pp=max(abs(r["confirmed_delta_pp"]) for r in p),max_pooled_absorption_increase_pp=max(r["absorbed_delta_pp"] for r in p),
                           max_individual_detection_delta_pp=max(abs(r["confirmed_delta_pp"]) for r in i),max_individual_absorption_increase_pp=max(r["absorbed_delta_pp"] for r in i),
                           max_pooled_empty_flags_increase=max(r["local_flags_delta"] for r in p if r["echo"]=="empty"),
                           max_pooled_removed_flags_increase=max(r["local_flags_delta"] for r in p if r["echo"]!="empty"),
                           nominal_overflow_events=overflow,storage_saturations=sat,rd_probe_pass=all(r["passes"] for r in front),
                           pooled_pass=not pf and not overflow and not sat,strict_pass=not pf and not indf and not overflow and not sat and all(r["passes"] for r in front)))
    return result


def plot(pooled,stats,sensitivity,front,decisions):
    fig,axes=gen.plt.subplots(2,3,figsize=(15,9),layout="constrained")
    selected=("history_fft_butterfly","history_fft_twiddle","history_fft_rank","history_power_sum","coherence_cross","total_ema_acc","profile_ema_acc","f99_cross","fit_dot","fit_norm_squared","fit_cross","gain_denominator","score_product","cfar_training_sum","cfar_threshold_product")
    a=[next(r for r in stats if r["stage"]==name) for name in selected]
    y=np.arange(len(a));axes[0,0].barh(y,[r["nominal_width"] for r in a],color="C0",alpha=.25,label="Allocated")
    axes[0,0].barh(y,[r["observed_required_bits"] for r in a],color="C0",label="Observed")
    axes[0,0].set(yticks=y,yticklabels=[r["stage"].replace("_"," ") for r in a],xlabel="Bits",title="Accumulator widths")
    axes[0,0].invert_yaxis();axes[0,0].legend(fontsize=8)
    axes[0,1].bar(range(2),[r["worst_individual_rmse_bins"] for r in decisions],color=["C0","C2"])
    axes[0,1].axhline(.025,color="black",linestyle="--");axes[0,1].set(title="Worst per-group registration RMSE",ylabel="Range bins",xticks=range(2),xticklabels=("vs float","vs mixed"))
    errors=[float(r["rmse"])*2048 for r in front]
    axes[0,2].hist(errors,bins=24,color="C0")
    axes[0,2].set(title="RD FFT front-end probes",xlabel="Complex RMSE (output LSB)",ylabel="Frames")
    ticks=np.linspace(min(errors),max(errors),5)
    axes[0,2].set_xticks(ticks,[f"{v:.4f}" for v in ticks])
    axes[0,2].text(.98,.96,f"Maximum {max(errors):.4f} LSB\nAcceptance limit 1 LSB",transform=axes[0,2].transAxes,
                   ha="right",va="top",fontsize=9,bbox=dict(facecolor="white",alpha=.9,edgecolor="lightgray"))
    for kind,nominal in (("F99",13),("coherence",20),("CA_CFAR",24)):
        sub=sorted([(r["fraction_bits"],r["decision_change_pct"]) for r in sensitivity if r["kind"]==kind]+[(nominal,0)])
        axes[1,0].plot([p[0] for p in sub],[p[1] for p in sub],"o-",label=kind)
    axes[1,0].set(title="Conditional threshold sensitivity",xlabel="Threshold fractional bits",ylabel="Comparison changes (%)");axes[1,0].legend(fontsize=8)
    probe=read_csv(OUTPUT/"bittrue_gate_probe.csv");q=[r for r in probe if r["configuration"].startswith("Q13")]
    axes[1,1].plot([-2,-1,0,1,2],[float(r["following_error_bins"]) for r in q],"o-")
    axes[1,1].set(title="Critical F99 gate: propagated error",xlabel="Threshold perturbation (Q13 LSB)",ylabel="Next frame error (bins)")
    for echo,label in (("empty","Independent empty"),("fixed","Fixed target removed"),("walk","Moving target removed")):
        r=next(r for r in pooled if r["reference"]=="0" and r["scope"]=="primary_pooled" and float(r["coherence"])==1 and r["window"]=="late" and r["echo"]==echo)
        axes[1,2].plot((12,16,20,24),[r[f"local_delta_q{frac}"] for frac in (12,16,20)]+[0],"o-",label=label)
    axes[1,2].set(title="CA-CFAR local flag sensitivity (ρ=1)",xlabel="CFAR threshold fractional bits",ylabel="Count change vs Q24");axes[1,2].legend(fontsize=8)
    for ax in axes.flat:ax.grid(alpha=.2)
    fig.savefig(OUTPUT/"bittrue_comparison.png",dpi=170);gen.plt.close(fig)


def main():
    rows=read_csv(OUTPUT/"bittrue_metrics.csv");archive=read_csv(BASELINE);tables=validate_pairs(rows,archive)
    pooled=group_rows(rows,tables);individual=group_rows(rows,tables,True)
    stats=summarize_audit(read_csv(OUTPUT/"bittrue_accumulators.csv"));sens=summarize_sensitivity(read_csv(OUTPUT/"bittrue_sensitivities.csv"))
    saturation=read_csv(OUTPUT/"bittrue_saturation.csv");front_rows=read_csv(OUTPUT/"bittrue_rd_probe.csv");front=summarize_front(front_rows)
    decisions=decision(pooled,individual,stats,saturation,front)
    for name,records in (("summary",pooled),("replicate_summary",individual),("accumulator_summary",stats),("threshold_summary",sens),("rd_probe_summary",front),("decision",decisions)):
        gen.write_rows(OUTPUT/f"bittrue_{name}.csv",records)
    plot(pooled,stats,sens,front_rows,decisions)
    print("Matched",len(rows),"complete paired windows; RD probes",len(front_rows))
    for r in decisions:print(r)
    for r in front:print(r)


if __name__=="__main__":main()
