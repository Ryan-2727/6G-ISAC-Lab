"""Phase 7C: full paired integer ASYM_F99 scoring and front-end FFT probes."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import time

import numpy as np

from bittrue_runtime import (
    OUTPUT, REF_F, CFAR_FRACS, TAU_F99, PROFILES, RangeAudit, KernelClient, IntegerScorer,
    IntegerCFAR, compile_kernel, gen, FixedTracker, configs, prepare_replicate, spread_for_config,
    clutter_for_scenario, read_csv,
)
from ofdm_isac_phase_cycle_replicates import GRID
from ofdm_isac_mixed_precision import sequence_key


BASELINE = OUTPUT.parent / "phase7b" / "mixed_precision_replay_metrics.csv"


def pair_key(row):
    return (*sequence_key(row), row["window"])


def prepare_targets(directory):
    directory.mkdir(parents=True,exist_ok=True)
    if not all((directory/f"v{v}_{t}.npy").exists() for v in (5,10,15) for t in ("fixed","walk","truth_walk","truth_static")):
        gen.prepare_speed_targets(directory)


def close_targets(specs):
    for spec in specs.values():
        for _,target,_ in spec[-1]:gen.close_memmap(target)


def trace_metrics(h,a,ref_h,ref_a,w):
    err=gen.SHIFT_GRID[h[w]]-gen.SHIFT_GRID[ref_h[w]]
    return dict(shift_sq=float(np.sum(err**2)),shift_max=float(np.max(abs(err))),
                index_flips=int(np.count_nonzero(err)),gate_flips=int(np.count_nonzero(a[w]!=ref_a[w])),
                shift_cells=err.size,gate_cells=a[w].size)


def verify_mixed_trace(archive,actual):
    for field in ("index_flips","gate_flips","shift_cells","gate_cells"):
        assert int(archive[field])==actual[field],(pair_key(archive),field,archive[field],actual[field])
    for field in ("shift_sq","shift_max"):
        np.testing.assert_allclose(actual[field],float(archive[field]),rtol=0,atol=1e-12,err_msg=str((pair_key(archive),field)))


def rd_probe(client,scorer,cfar,received,h,local,gate,context,buffer):
    norm=received/scorer.noise_std
    codes=client.rd(norm)
    re,im=scorer.rd_codes(received)
    dr=codes[...,0]-re;di=codes[...,1]-im
    error=(codes[...,0]+1j*codes[...,1])/(1<<REF_F)-norm
    m=abs(error)**2
    reference_power=scorer.power_codes(re,im)
    front_power=scorer.power_codes(codes[...,0],codes[...,1])
    score=scorer.score(reference_power,scorer.base_score(reference_power),h,buffer)
    f0=cfar.local_counts(score,*local)[-1]
    d0=cfar.main_detected(score,gate,False) if gate is not None else False
    score=scorer.score(front_power,scorer.base_score(front_power),h,buffer)
    f1=cfar.local_counts(score,*local)[-1]
    d1=cfar.main_detected(score,gate,False) if gate is not None else False
    return dict(**context,rmse=float(np.sqrt(m.mean())),max_complex_error=float(np.sqrt(m.max())),
                nmse=float(m.sum()/np.sum(abs(norm)**2)),max_component_code_delta=int(max(abs(dr).max(),abs(di).max())),
                component_code_flips=int(np.count_nonzero(dr)+np.count_nonzero(di)),components=2*re.size,
                reference_local_flags=int(f0),integer_rd_local_flags=int(f1),reference_detected=bool(d0),integer_rd_detected=bool(d1))


def evaluation(rep,directory,exe,archive,config_limit=None):
    base=gen._setup_base();reg=base["reg"];mvp=base["mvp"];frames=base["frames"];variance=base["variance"]
    rr,pair=reg.rows[:,None],reg.doppler_pair
    audit=RangeAudit();client=KernelClient(exe,reg,audit)
    scorer=IntegerScorer(reg,base["fixed_gain"],base["noise_std"],audit)
    cfar=IntegerCFAR(mvp,base["shape"],audit)
    front_cfar=IntegerCFAR(mvp,base["shape"],audit)
    float_tracker=FixedTracker(reg,0)
    mixed_tracker=FixedTracker(reg,"ema_template20",PROFILES["ema_template20"])
    noise,jitter,specs=prepare_replicate(base,rep,directory)
    by_key={pair_key(r):r for r in archive}
    rows,front=[],[];buf=np.empty(base["shape"],dtype=np.int64)

    def track(samples):
        h0,a0=float_tracker.history(samples,variance)
        hb,ab=mixed_tracker.history(samples,variance)
        hc,ac=client.history(samples,variance)
        return (h0,a0),(hb,ab),(hc,ac)

    try:
        for config_no,(rho,mult,phases,offset,primary) in enumerate(configs()):
            if config_limit is not None and config_no>=config_limit:break
            angles=GRID if primary else gen.ANCHOR_ANGLES
            windows=gen.PHASES if primary else {"late":gen.PHASES["late"]}
            active=sorted({t for w in windows.values() for t in range(*w.indices(frames))})
            weak,paths,phase,cycles,cell,target_scale,targets=specs[mult]
            spread=spread_for_config(base,jitter,rho,phases)
            for scenario_no,(scenario,control) in enumerate(base["controls"].items()):
                drifts,_,_,masks=control
                clutter=clutter_for_scenario(base,spread,control,cycles,offset)
                rotations=[(angle,gen.rotation_for_angle(paths,phase,cell,clutter[0,cell[0],cell[1]],angle)) for angle in angles]
                local=np.nonzero(masks[-1]);context=dict(replicate=rep,coherence=rho,speed_bins=mult,speed_m_s=mult*mvp["DELTA_V_M_S"],
                    interpath_phase="_".join(map(str,phases)),clutter_phase=offset,scenario=scenario,
                    drift36=drifts[0],drift39=drifts[1],drift43=drifts[2])
                # One front-end FFT probe per replicate/configuration/drift; balance empty and moving frames.
                probe_empty=(rep+config_no+scenario_no)%2==0

                def emit(echo,angle,tracks,raw,removed,flags,penalty):
                    h0,a0=tracks[0];hb,ab=tracks[1];hc,ac=tracks[2]
                    confirmed=raw & ~removed
                    for window,w in windows.items():
                        info=dict(**context,echo=echo,angle_deg=angle,window=window)
                        old=by_key[pair_key(info)]
                        verify_mixed_trace(old,trace_metrics(hb,ab,h0,a0,w))
                        # The mixed model's absorption is an offline truth-gate statistic.
                        assert int(old["absorbed"])==int((penalty[1,w]>gen.ABSORPTION_DB).sum()),(pair_key(info),"absorption")
                        verify=trace_metrics(hc,ac,h0,a0,w);mixed=trace_metrics(hc,ac,hb,ab,w)
                        d=penalty[2,w]-penalty[0,w];db=penalty[2,w]-penalty[1,w]
                        rows.append(dict(**info,bits="bittrue",frames=len(hc[w]),cuts=len(hc[w])*len(local[0]),
                            confirmed=int(confirmed[w].sum()),raw=int(raw[w].sum()),removed_gate=int(removed[w].sum()),
                            absorbed=int((penalty[2,w]>gen.ABSORPTION_DB).sum()),local_flags=int(flags[w,-1].sum()),
                            local_flags_q12=int(flags[w,0].sum()),local_flags_q16=int(flags[w,1].sum()),local_flags_q20=int(flags[w,2].sum()),
                            **verify,shift_sq_vs_mixed=mixed["shift_sq"],shift_max_vs_mixed=mixed["shift_max"],
                            index_flips_vs_mixed=mixed["index_flips"],gate_flips_vs_mixed=mixed["gate_flips"],
                            absorption_error_sq=float(np.sum(d*d)),absorption_error_max=float(np.max(abs(d))),
                            absorption_error_sq_vs_mixed=float(np.sum(db*db)),absorption_error_max_vs_mixed=float(np.max(abs(db)))))

                empty=base["scale"]*clutter;empty+=noise
                tracks=track(empty[:,rr,pair]);h=tracks[2][0]
                local_flags=np.zeros((frames,4),int);zeros=np.zeros(frames,bool)
                for t in active:
                    local_flags[t]=cfar.local_received(scorer,empty[t],*local,h[t])
                    if probe_empty and t==64:
                        front.append(rd_probe(client,scorer,front_cfar,empty[t],h[t],local,None,dict(**context,echo="empty",angle_deg=-1,frame=t),buf))
                emit("empty",-1,tracks,zeros,zeros,local_flags,np.zeros((3,frames)))
                del empty

                without=clutter;without*=target_scale;without+=noise;without+=weak;del clutter
                w_pair=without[:,rr,pair];absent=track(w_pair)
                for echo,target,(rg,bg,pg,gates) in targets:
                    t_pair=target[:,rr,pair]
                    no_w=[gen.gate_scores(reg,rg,bg,pg,absent[0][0]),gen.gate_scores(reg,rg,bg,pg,absent[1][0]),
                          scorer.gate_weights(rg,bg,pg,absent[2][0])]
                    all_tracks=[track(w_pair+rot*t_pair) for _,rot in rotations]
                    raw=np.zeros((len(rotations),frames),bool);removed=np.zeros_like(raw);held=np.zeros((len(rotations),frames,4),int)
                    for t in active:
                        cache={}
                        for i,(angle,rot) in enumerate(rotations):
                            h=all_tracks[i][2][0][t];key=tuple(h)
                            if key not in cache:
                                cache[key]=(cfar.main_received(scorer,without[t],gates[t],h),cfar.local_received(scorer,without[t],*local,h))
                            removed[i,t],held[i,t]=cache[key]
                            present=without[t]+rot*target[t]
                            raw[i,t]=cfar.main_received(scorer,present,gates[t],h)
                            if not probe_empty and echo=="walk" and angle==0 and t==64:
                                front.append(rd_probe(client,scorer,front_cfar,present,h,local,gates[t],dict(**context,echo=echo,angle_deg=angle,frame=t),buf))
                    for i,(angle,_) in enumerate(rotations):
                        tr=all_tracks[i]
                        yes=[gen.gate_scores(reg,rg,bg,pg,tr[0][0]),gen.gate_scores(reg,rg,bg,pg,tr[1][0]),scorer.gate_weights(rg,bg,pg,tr[2][0])]
                        penalty=np.array([10*np.log10(n/y) for n,y in zip(no_w,yes)])
                        emit(echo,angle,tr,raw[i],removed[i],held[i],penalty)
                del without
            # Per-configuration checkpoint for independent verification during the long run.
            gen.write_rows(directory/f"metrics_{rep}_config_{config_no}.csv",[r for r in rows if float(r["coherence"])==rho and float(r["speed_bins"])==mult and r["interpath_phase"]==context["interpath_phase"] and int(r["clutter_phase"])==offset])
            print(f"rep {rep} config {config_no+1}/22 rho={rho} speed={mult} offset={offset} phase={phases}",flush=True)
        kernel_stats,sat,sensitivity=client.stats()
        for row in kernel_stats:row["replicate"]=rep;row["source"]="kernel"
        python_stats=[dict(replicate=rep,source="numpy",**row) for row in audit.rows()]
        stats=[dict(replicate=r["replicate"],source=r["source"],**{k:v for k,v in r.items() if k not in ("replicate","source")}) for r in kernel_stats]+python_stats
        sensitivity.extend(cfar.sensitivity())
        for r in sensitivity:r["replicate"]=rep
        gen.write_rows(directory/f"metrics_{rep}.csv",rows)
        gen.write_rows(directory/f"rd_probe_{rep}.csv",front)
        gen.write_rows(directory/f"accumulators_{rep}.csv",stats)
        gen.write_rows(directory/f"sensitivities_{rep}.csv",sensitivity)
        gen.write_rows(directory/f"saturation_{rep}.csv",[dict(replicate=rep,kernel_storage_saturation=sat,numpy_storage_saturation=sum(audit.saturation.values()))])
        return len(rows),len(front)
    finally:
        scorer.near_gain.cache_clear();client.close();close_targets(specs)


def reference_sequence(directory,key):
    rep,rho,mult,label,offset,scenario,echo,angle=key
    base=gen._setup_base();reg=base["reg"];rr,pair=reg.rows[:,None],reg.doppler_pair
    noise,jitter,specs=prepare_replicate(base,rep,directory)
    weak,paths,phase,cycles,cell,scale,targets=specs[mult]
    spread=spread_for_config(base,jitter,rho,tuple(map(int,label.split("_"))))
    clutter=clutter_for_scenario(base,spread,base["controls"][scenario],cycles,offset)
    if echo=="empty":samples=base["scale"]*clutter[:,rr,pair]+noise[:,rr,pair]
    else:
        rotation=gen.rotation_for_angle(paths,phase,cell,clutter[0,cell[0],cell[1]],angle)
        samples=scale*clutter[:,rr,pair]+noise[:,rr,pair];samples+=weak[rr,pair];samples+=rotation*next(target[:,rr,pair] for name,target,_ in targets if name==echo)
    close_targets(specs)
    return base,samples


def gate_probe(directory,exe):
    """Recreate the Phase 7B worst gate event and perturb the actual Q13 threshold by ±1 code."""
    old=read_csv(OUTPUT.parent/"phase7b"/"mixed_precision_gate_probe.csv")
    context=next(r for r in old if r["configuration"]=="ema_template20")
    base,samples=reference_sequence(directory,sequence_key(context));reg=base["reg"];pair=reg.doppler_pair;t=int(context["frame"])
    r=int(np.flatnonzero(reg.rows==int(context["range_bin"]))[0]);b=int(np.flatnonzero(pair-base["center"]==int(context["doppler_bin"]))[0]);variance=base["variance"]
    h0,a0=FixedTracker(reg,0).history(samples,variance);wide={}
    hb,ab=FixedTracker(reg,"ema_template20",PROFILES["ema_template20"]).history(samples,variance,trace=wide)
    results=[]
    def row(name,tau,h,a,total,coh,opened):
        states=total[t-1,r];ratio=float(states[b]/states[1-b]);err=gen.SHIFT_GRID[h]-gen.SHIFT_GRID[h0]
        results.append(dict(configuration=name,frame=t,range_bin=context["range_bin"],doppler_bin=context["doppler_bin"],
                            power_ratio=ratio,threshold=tau,margin=ratio-tau,coherence_applied=bool(coh[t,r,b]),
                            symmetry_open=bool(opened[t,r,b]),effective_compensation=bool(a[t,r,b]),
                            following_error_bins=float(abs(err[t+1]).max()),history_rmse_bins=float(np.sqrt(np.mean(err**2))),
                            gate_flips_vs_mixed=int(np.count_nonzero(a!=ab))))
    row("ema_template20",round(TAU_F99*8192)/8192,hb,ab,wide["total"],wide["applied"],wide["opened"])
    for shift in (-2,-1,0,1,2):
        audit=RangeAudit();client=KernelClient(exe,reg,audit,tau_offset=shift)
        try:
            hc,ac,tr=client.history(samples,variance,trace=True)
            row(f"Q13_offset_{shift}",(round(TAU_F99*8192)+shift)/8192,hc,ac,tr["total"],tr["coherent"],tr["opened"])
            if shift==0:
                print("critical input: mixed/index differences",np.count_nonzero(hc!=hb),"gate changes",np.count_nonzero(ac!=ab),flush=True)
        finally:client.close()
    gen.write_rows(OUTPUT/"bittrue_gate_probe.csv",results)


def difference_probe(directory,exe):
    """Locate the largest actual integer-vs-mixed registration difference in the full run."""
    rows=read_csv(OUTPUT/"bittrue_metrics.csv")
    worst=max(rows,key=lambda r:(float(r["shift_sq_vs_mixed"]),int(r["gate_flips_vs_mixed"])))
    if not float(worst["shift_sq_vs_mixed"]) and not int(worst["gate_flips_vs_mixed"]):
        print("No integer-vs-mixed registration or gate differences",flush=True)
        return
    base,samples=reference_sequence(directory,sequence_key(worst));reg=base["reg"];variance=base["variance"]
    proxy=FixedTracker(reg,"ema_template20",PROFILES["ema_template20"]);wide={}
    hb,ab=proxy.history(samples,variance,trace=wide)
    audit=RangeAudit();client=KernelClient(exe,reg,audit)
    try:hc,ac,tr=client.history(samples,variance,trace=True)
    finally:client.close()
    index_times=np.flatnonzero(np.any(hc!=hb,axis=1));gate_times=np.flatnonzero(np.any(ac!=ab,axis=(1,2)))
    first=int(index_times[0]) if len(index_times) else int(gate_times[0])
    profile_codes=np.rint(wide["profile"]*4096).astype(np.int64);total_codes=np.rint(wide["total"]*4096).astype(np.int64)
    profile_frames=np.flatnonzero(np.any(tr["profile"]!=profile_codes,axis=(1,2)))
    bins=np.rint(wide["slopes"]*256).astype(int)%256
    proxy_choice=proxy.reg.fit(tr["profile"][first-1].min(axis=1)/4096,hc[first-1]) if first>0 else hc[first]
    info={k:worst[k] for k in ("replicate","coherence","speed_bins","interpath_phase","clutter_phase","scenario","echo","angle_deg","window")}
    result=dict(**info,first_index_difference_frame=int(index_times[0]) if len(index_times) else -1,
                first_gate_difference_frame=int(gate_times[0]) if len(gate_times) else -1,
                first_profile_code_difference_frame=int(profile_frames[0]) if len(profile_frames) else -1,
                max_profile_code_difference_before=int(np.max(abs(tr["profile"][:first]-profile_codes[:first]))) if first else 0,
                max_total_code_difference_before=int(np.max(abs(tr["total"][:first]-total_codes[:first]))) if first else 0,
                fft_bin_changes_before=int(np.count_nonzero(tr["bins"][:first]!=bins[:first])),
                coherence_changes_before=int(np.count_nonzero(tr["coherent"][:first]!=wide["applied"][:first])),
                symmetry_changes_before=int(np.count_nonzero(tr["opened"][:first]!=wide["opened"][:first])),
                proxy_fit_on_integer_profile_matches=bool(np.array_equal(proxy_choice,hc[first])),
                integer_indices="/".join(map(str,hc[first])),mixed_indices="/".join(map(str,hb[first])),
                max_index_difference_bins=float(np.max(abs(gen.SHIFT_GRID[hc]-gen.SHIFT_GRID[hb]))))
    gen.write_rows(OUTPUT/"bittrue_difference_probe.csv",[result]);print(result,flush=True)


def narrow_fft_probe():
    """Actually clip each butterfly in a hand-reproducible full-scale 48/256 FFT."""
    n=256;count=48;tw=np.rint(np.stack((np.cos(-2*np.pi*np.arange(n)/n),np.sin(-2*np.pi*np.arange(n)/n)),axis=1)*2**26).astype(np.int64)
    rev=np.array([int(f"{k:08b}"[::-1],2) for k in range(n)])
    rows=[]

    def rne(v,s):
        q,r=divmod(int(v),1<<s);half=1<<(s-1)
        return q+int(r>half or (r==half and q%2!=0))

    for width in (32,34,36):
        re=np.zeros(n,dtype=np.int64);im=np.zeros(n,dtype=np.int64)
        re[rev[:count]]=-(1<<15)<<13;im[rev[:count]]=-(1<<15)<<13
        clipping=0;limit=1<<(width-1)
        for length in (2,4,8,16,32,64,128,256):
            half=length//2
            for start in range(0,n,length):
                for j in range(half):
                    u,v=start+j,start+j+half;k=j*n//length
                    tr=rne(re[v]*tw[k,0]-im[v]*tw[k,1],26);ti=rne(re[v]*tw[k,1]+im[v]*tw[k,0],26)
                    values=[int(re[u])+tr,int(im[u])+ti,int(re[u])-tr,int(im[u])-ti]
                    clipping+=sum(x < -limit or x>=limit for x in values)
                    re[u],im[u],re[v],im[v]=(min(max(x,-limit),limit-1) for x in values)
        power=[rne(x,3)**2+rne(y,3)**2 for x,y in zip(re,im)]
        peak=int(np.argmax(power));den=count*(1<<13)
        rows.append(dict(butterfly_width=width,stage_saturations=clipping,peak_bin=peak,fft_real_code=int(re[peak]),fft_imag_code=int(im[peak]),
                         selected_amplitude_real=float(re[peak]/den),selected_amplitude_imag=float(im[peak]/den)))
    gen.write_rows(OUTPUT/"bittrue_narrow_fft_stress.csv",rows)


def stress_probe(exe):
    base=gen._setup_base();reg=base["reg"];audit=RangeAudit();kernel=KernelClient(exe,reg,audit)
    # Corners test representable full-scale histories, unit-amplitude tone and exact zero.
    patterns={"zero":np.zeros((120,12,2),complex),"full_scale_dc":np.full((120,12,2),(-16-16j),complex),
              "bin_tone":2*np.exp(2j*np.pi*37*np.arange(120)[:,None,None]/256)*np.ones((1,12,2))}
    result=[]
    try:
        for name,samples in patterns.items():
            h,a,tr=kernel.history(samples,1.,trace=True)
            result.append(dict(pattern=name,gate_cells=int(a.sum()),minimum_index=int(h.min()),maximum_index=int(h.max()),
                               max_abs_total_code=int(abs(tr["total"]).max()),max_abs_profile_code=int(abs(tr["profile"]).max())))
        matched=np.full((512,256),-32-32j)
        front=np.fft.fftshift(np.fft.fft(np.fft.ifft(matched,axis=0,norm="ortho"),axis=1,norm="ortho"),axes=1)
        kernel.rd(front)
        narrow_fft_probe()
        # Explicit CA-CFAR accumulation stress: maximum representable Q18 input
        # and Q21 gain; compare actual required widths to the analytical bounds.
        max_power=2*(1<<17)**2;max_gain=(1<<21)-1
        max_score=int((max_power*max_gain+(1<<21))>>22)
        train=96*max_score;coef=round(base["sparse"].scale*2**24)
        clipped32=min(train,2**32-1);clipped40=min(train,2**40-1)
        gen.write_rows(OUTPUT/"bittrue_cfar_width_stress.csv",[dict(power=max_power,gain_code=max_gain,score=max_score,
            training_sum=train,training_required_bits=train.bit_length(),threshold_product=train*coef,threshold_required_bits=(train*coef).bit_length(),
            clipped_32bit_sum=clipped32,clipped_40bit_sum=clipped40,nominal_flag=(max_score<<24)>train*coef,
            clipped_32bit_flag=(max_score<<24)>clipped32*coef,clipped_40bit_flag=(max_score<<24)>clipped40*coef)])
        rows,sat,_=kernel.stats()
        gen.write_rows(OUTPUT/"bittrue_stress_accumulators.csv",rows)
        gen.write_rows(OUTPUT/"bittrue_stress_patterns.csv",[dict(**r,combined_storage_saturations=sat) for r in result])
        # Storage clipping at adversarial full scale is expected; selected arithmetic
        # accumulator widths must still be wide enough even in this stress case.
        bad=[r for r in rows if r["over_nominal"] and r["stage"] not in ("fft_amplitude","prediction_store","residual_store","ema_state","rd_output")]
        assert not bad,bad
        print("Stress storage saturation",sat,"(adversarial inputs)",flush=True)
    finally:kernel.close()


def main():
    parser=argparse.ArgumentParser();parser.add_argument("stage",choices=("pilot","full","difference"));parser.add_argument("--workers",type=int,default=2)
    args=parser.parse_args();directory=OUTPUT/"work";exe=compile_kernel(directory);prepare_targets(directory)
    start=time.perf_counter()
    if args.stage=="pilot":
        gate_probe(directory,exe);stress_probe(exe)
    elif args.stage=="difference":
        difference_probe(directory,exe)
    else:
        archive=[r for r in read_csv(BASELINE) if r["bits"]=="ema_template20"]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            jobs={pool.submit(evaluation,rep,directory,exe,[r for r in archive if int(r["replicate"])==rep]):rep for rep in gen.REPLICATES}
            for job in as_completed(jobs):
                print(f"rep {jobs[job]} completed metrics/RD probes {job.result()}",flush=True)
        for name in ("metrics","rd_probe","accumulators","sensitivities","saturation"):
            rows=[r for rep in gen.REPLICATES for r in read_csv(directory/f"{name}_{rep}.csv")]
            gen.write_rows(OUTPUT/f"bittrue_{name}.csv",rows)
    print(f"{args.stage} elapsed seconds {time.perf_counter()-start:.2f}",flush=True)


if __name__=="__main__":main()
