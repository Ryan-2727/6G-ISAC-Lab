"""Stress the unchanged history guard as target and clutter frame slopes converge."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_clutter_coherence import (
    ALL_METHODS, CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, DRIFT_REGIONS, FRAME_PERIOD_S,
    HISTORY_LENGTH, LOCAL, SCENARIOS, SENSING_KEY, SENSING_SNR_DB, TARGET_GROUPS, WIDTH, ClutterRegistration,
    PathRegistration, accepted_case, background_gain, circular_distance, clutter_spectrum, collect, column_power,
    independent_masks, load_mvp, create_mvp_model, lock_rows, match_spectrum, mean_power, measure_empty, measure_target,
    phase_history, phase_model, plt, projected_detector, random_phases, range_cases, rd_spectrum, rng, shift_paths,
    static_clutter, target_components,
)
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER
from ofdm_isac_multi_target import MAIN
from ofdm_isac_online_background import PHASES
from ofdm_isac_phase_slope_guard import compensated_samples


OUTPUT_DIR = Path(__file__).resolve().parent
COHERENCE = (0.20, 0.35, 0.50, 0.70)
GAPS = (("separated",None), ("near",1/96), ("alias",0))
REFERENCE_CHECK = ("gap_1500",0.35)


def shifted_columns(band, fit_cycles, target_cycles, gap):
    """Rotate only ±1 columns, preserving every complex-magnitude sample and jitter draw."""
    delta = fit_cycles[1]-target_cycles
    delta -= np.round(delta)
    positive = target_cycles+np.sign(delta)*gap
    slopes = np.array([-positive,positive])
    slopes -= np.round(slopes)
    rotation = np.exp(2j*np.pi*np.arange(len(band))[:,None]*(slopes-fit_cycles))
    rotated = band*rotation[:,None,:]
    np.testing.assert_allclose(abs(rotated),abs(band),atol=1e-10,rtol=1e-12)
    np.testing.assert_array_equal(rotated[0],band[0])
    np.testing.assert_allclose(circular_distance(slopes[1],target_cycles),gap,atol=1e-12,rtol=0)
    return rotated, slopes


def direct_matches(applied, slopes, b, target, clutter):
    to_target = applied & (circular_distance(slopes,target) <= 1/HISTORY_LENGTH)
    to_clutter = applied & (circular_distance(slopes,clutter[b]) <= 1/HISTORY_LENGTH)
    return to_target, to_clutter


def lock_diagnostics(applied, slopes, removed_applied, removed_slopes, bright, clutter, direct):
    r, b, target = direct
    wanted, nuisance = direct_matches(applied[:,r,b],slopes[:,r,b],b,target,clutter)
    _, removed_nuisance = direct_matches(removed_applied[:,r,b],removed_slopes[:,r,b],b,target,clutter)
    for row in lock_rows(applied,slopes,bright,clutter,direct):
        w = PHASES[row["phase"]]
        yield dict(row,direct_both_matches=(wanted[w] & nuisance[w]).sum(),
                   direct_target_only=(wanted[w] & ~nuisance[w]).sum(),
                   direct_clutter_only=(~wanted[w] & nuisance[w]).sum(),
                   removed_direct_clutter_matches=removed_nuisance[w].sum())


def reference_rows():
    rows = {}
    for kind in ("metrics","false_alarms","locks"):
        with (OUTPUT_DIR/f"isac_clutter_coherence_{kind}.csv").open(encoding="utf-8",newline="") as source:
            rows[kind] = list(csv.DictReader(source))
    return rows


def compare_archive(actual, previous, fields):
    assert len(actual) == len(previous)
    for a,p in zip(actual,previous,strict=True):
        for key in fields:
            assert str(a[key]) == p[key], (key,a[key],p[key])


def plot_results(metrics, false_alarms, locks):
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    for (regime,_),color in zip(GAPS,("tab:blue","tab:orange","tab:purple"),strict=True):
        hits, loss, fa, empty_locks, overlap = [], [], [], [], []
        for rho in COHERENCE:
            m = [r for r in metrics if r["regime"] == regime and r["coherence"] == rho and r["phase"] == "late"]
            p = [r for r in false_alarms if r["regime"] == regime and r["coherence"] == rho and r["phase"] == "late"
                 and r["cells"] == LOCAL]
            l = [r for r in locks if r["regime"] == regime and r["coherence"] == rho and r["phase"] == "late"]
            ratio = lambda rs,n,d: 100*sum(int(r[n]) for r in rs)/sum(int(r[d]) for r in rs)
            paired = lambda rs,n,d: (ratio([r for r in rs if r["method"] == ALL_METHODS[-1]],n,d)-
                                     ratio([r for r in rs if r["method"] == ALL_METHODS[-2]],n,d))
            hits.append(paired(m,"confirmed_detected_frames","frames"))
            loss.append(paired(m,"absorption_gt_1db_frames","frames"))
            fa.append(paired(p,"false_alarms","cuts"))
            empty_locks.append(ratio([r for r in l if r["scene"] == "empty"],"bright_clutter_locks","bright_cell_frames"))
            overlap.append(ratio([r for r in l if r["scene"] == "target"],"direct_both_matches","direct_cell_frames"))
        axes[0,0].plot(COHERENCE,empty_locks,"o-",color=color,label=f"{regime} · empty clutter")
        axes[0,0].plot(COHERENCE,overlap,"x--",color=color,label=f"{regime} · direct-cell overlap")
        for ax, values in zip((axes[0,1],axes[1,0],axes[1,1]),(hits,loss,fa),strict=True):
            ax.plot(COHERENCE,values,"o-",color=color,label=regime)
    for ax, title, ylabel in zip(axes.flat,("Frequency matches","Confirmed low-speed detection",
                                           "Target attenuation > 1 dB","Local false alarms"),
                                ("Scored cell-frames (%)","Change vs history guard (pp)",
                                 "Change vs history guard (pp)","Change vs history guard (pp)"),strict=True):
        ax.set(title=title,xlabel="Coherent power fraction",ylabel=ylabel,xticks=COHERENCE)
        ax.grid(alpha=0.25)
        if ax is not axes[0,0]:
            ax.axhline(0,color="0.4",linewidth=0.8)
    axes[0,0].legend(fontsize=7,loc="center left")
    axes[0,1].legend(fontsize=8)
    fig.suptitle("3.1 ms frame interval · 0.85 Doppler-bin spread · frames 65–120")
    fig.savefig(OUTPUT_DIR/"isac_clutter_slope_gap_comparison.png",dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"],mvp["N_SYMBOLS"])
    frames = mvp["N_TRIALS"]
    tx = mvp["qpsk_map"](rng(mvp,DATA_KEY).integers(0,2,size=(*shape,2),dtype=np.int8))
    ca = mvp["cfar_detections"]
    detectors = (ca,projected_detector(mvp,shape),ca)
    static = static_clutter(mvp,tx,mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS),shape[1]//2]
    iid = random_phases(mvp,CLUTTER_PHASE_KEY,frames,shape[1])
    bins = np.arange(shape[1])-shape[1]//2
    cycles = (bins-0.2*np.sign(bins))*FRAME_PERIOD_S/(shape[1]*mvp["T_SYM_S"])
    cycles -= np.round(cycles)
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    variance = noise_std**2
    gen = rng(mvp,SENSING_KEY)
    noise = np.array([rd_spectrum(noise_std*mvp["complex_noise"](gen,shape),tx) for _ in range(frames)])
    scale = np.sqrt(mean_power(accepted_case(mvp,tx,25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp,tx,static,scale,noise_std)
    reg, single = PathRegistration(fixed), ClutterRegistration(fixed)
    regs = (single,reg,reg,reg)
    pair = reg.doppler_pair
    target_specs = []
    for group, speed in zip(TARGET_GROUPS,(0.5,1),strict=True):
        case = accepted_case(mvp,tx,speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp,tx,case)
        _, truth, full = next(scene for scene in scenes if scene[0]["separation_label"] == "0")
        paths = target_components(mvp,tx,truth,full-weak)
        phase, target_cycles = phase_history(mvp,FRAME_PERIOD_S,truth,frames)
        r,b = np.unravel_index(np.argmax(abs(paths[0,reg.rows[:,None],pair])),(len(reg.rows),2))
        assert b == 1 and circular_distance(cycles[pair[1]],target_cycles[0]) > 2/HISTORY_LENGTH
        target_specs.append((group,truth,paths,phase,weak,np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10)),
                             (r,b,target_cycles[0])))
    zero = clutter_spectrum(mvp,tx,iid,WIDTH,static)[0]
    spectra = {rho:clutter_spectrum(mvp,tx,phase_model(iid,cycles,rho),WIDTH,static)[0] for rho in COHERENCE}
    archived = reference_rows()
    metrics, false_alarms, locks = [], [], []
    for name, drifts in (*LADDER,*DIAGNOSTICS):
        if name not in SCENARIOS:
            continue
        drifts = np.asarray(drifts)
        bright = np.isin(reg.rows,np.floor(np.asarray(CLUTTER_BINS)+drifts+0.5).astype(int))
        masks = independent_masks(mvp,shape,drifts)
        base, _ = shift_paths(zero,shape[0],drifts)
        power, dc = column_power(base),base[:,:,shape[1]//2].copy()
        del base
        for rho in COHERENCE:
            clutter, _ = shift_paths(spectra[rho],shape[0],drifts)
            match_spectrum(clutter,power,dc)
            band = clutter[:,:,pair]
            context = dict(sigma_bins=WIDTH,scenario=name,coherence=rho,frame_period_s=FRAME_PERIOD_S,
                           path_mismatch_bins=np.ptp(drifts),drift_36_bins=drifts[0],drift_39_bins=drifts[1],
                           drift_43_bins=drifts[2])
            prior = {kind:[r for r in rows if r["scenario"] == name and float(r["coherence"]) == rho]
                     for kind,rows in archived.items()}
            empty = noise+scale*clutter
            if (name,rho) == REFERENCE_CHECK:
                check = []
                collect(measure_empty(empty,fixed,detectors,regs,variance,masks),{},check)
                compare_archive(check,prior["false_alarms"],("phase","method","cells","cuts","false_alarms"))
            for group, truth, paths, phase, weak, target_scale, direct in target_specs:
                without = noise+target_scale*clutter+weak
                target = dict(context,target_group=group,target_offset_bins="0",main_speed_m_s=truth[MAIN,1],
                              target_cycles_per_frame=direct[-1])
                old_metrics = [r for r in prior["metrics"] if r["target_group"] == group]
                old_locks = [r for r in prior["locks"] if r["scene"] == "empty" or r["target_group"] == group]
                if (name,rho) == REFERENCE_CHECK:
                    check = []
                    collect(measure_target(mvp,without,truth,paths,phase,fixed,detectors,regs,variance),{},check)
                    compare_archive(check,old_metrics,("phase","method","raw_detected_frames","removed_gate_frames",
                                                       "confirmed_detected_frames","absorption_gt_1db_frames"))
                for regime,gap in GAPS:
                    slopes = cycles[pair]
                    if gap is not None:
                        rotated, slopes = shifted_columns(band,slopes,direct[-1],gap)
                        empty[:,:,pair] = noise[:,:,pair]+scale*rotated
                        without[:,:,pair] = noise[:,:,pair]+target_scale*rotated+weak[:,pair]
                    extra = dict(target,regime=regime,clutter_cycles_positive_bin=slopes[1],
                                 gap_cycles_per_frame=float(circular_distance(slopes[1],direct[-1])))
                    _, gone, gone_slope = compensated_samples(without[:,reg.rows[:,None],pair]/noise_std)
                    if gap is None:
                        metrics.extend(dict(r,**extra) for r in old_metrics)
                        false_alarms.extend(dict(r,**extra) for r in prior["false_alarms"])
                        for old in old_locks:
                            r = dict(old,**extra)
                            if old["scene"] == "target":
                                a,b,f = direct
                                _, nuisance = direct_matches(gone[:,a,b],gone_slope[:,a,b],b,f,slopes)
                                r.update(direct_both_matches=0,direct_target_only=old["direct_target_locks"],
                                         direct_clutter_only=old["direct_clutter_locks"],
                                         removed_direct_clutter_matches=nuisance[PHASES[old["phase"]]].sum())
                            locks.append(r)
                    else:
                        active, estimate = collect(measure_empty(empty,fixed,detectors,regs,variance,masks),extra,false_alarms)
                        locks.extend(dict(extra,scene="empty",**r)
                                     for r in lock_rows(active,estimate,bright,slopes))
                        active, estimate = collect(measure_target(mvp,without,truth,paths,phase,fixed,detectors,regs,variance),
                                                   extra,metrics)
                        locks.extend(dict(extra,scene="target",**r)
                                     for r in lock_diagnostics(active,estimate,gone,gone_slope,bright,slopes,direct))
                del without
            del empty, clutter, band
            print(f"{name} | coherent power {rho:.2f} complete",flush=True)
    for kind, rows in (("metrics",metrics),("false_alarms",false_alarms),("locks",locks)):
        with (OUTPUT_DIR/f"isac_clutter_slope_gap_{kind}.csv").open("w",encoding="utf-8",newline="") as out:
            writer = csv.DictWriter(out,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics,false_alarms,locks)


if __name__ == "__main__":
    main()
