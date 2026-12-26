"""Sweep the initial target/clutter phase at aliased slopes and 0.70 clutter coherence."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, projected_detector,
    random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_coherence import (
    ALL_METHODS, LOCAL, SCENARIOS, WIDTH, collect, column_power, match_spectrum,
    measure_empty, phase_model, registrations,
)
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases
from ofdm_isac_clutter_slope_gap import compare_archive, shifted_columns
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, gate_scores, in_gate_power, phase_history, target_components
from ofdm_isac_multi_target import MAIN, WEAK, WEAK_SECONDARY
from ofdm_isac_online_background import ABSORPTION_DB, PHASES, ClutterRegistration, peaks_for_score
from ofdm_isac_per_path_registration import PathRegistration


OUTPUT_DIR = Path(__file__).resolve().parent
COHERENCE = 0.70
ANGLES = tuple(range(0,360,30))
REFINE = True
ARCHIVED = "archived_initial_phase"
OLD, NEW = ALL_METHODS[-2:]


def rotation_for_angle(paths, phase, cell, clutter_first, angle):
    """Set the direct path's phase relative to pure first-frame clutter in one fit cell."""
    r, b = cell
    reference = paths[0,r,b]*phase[0,0]*clutter_first.conjugate()
    assert abs(reference) > 0
    return np.exp(1j*(np.deg2rad(angle)-np.angle(reference)))


def registered_flags(score, fixed_flags, near, trim, detector):
    # One training radius reaches the changed cells and a second supplies padding.
    inner = slice(near.start-trim,near.stop+trim)
    outer = slice(inner.start-trim,inner.stop+trim)
    flags = fixed_flags.copy()
    flags[:,inner] = detector(score[:,outer])[:,trim:-trim]
    return flags


def static_scores(power, fixed, detectors):
    projected = power.copy()
    projected[:,power.shape[1]//2] = 0
    return tuple((score, detector(score)) for score, detector in zip((power,projected,power*fixed),detectors,strict=True))


def measure_angles(mvp, without, truth, paths, phase, rotations, fixed, detectors, regs, variance, local,
                   check_angle=None):
    """Evaluate all requested phase rotations with shared removed-current-frame baseline scores."""
    single, reg = regs[0], regs[-1]
    trim = mvp["TRAIN_HALF_WIDTH"]
    ca = detectors[0]
    assert all(fit.near == reg.near for fit in regs)
    absent, _, _ = registrations(without,None,reg,single,variance)
    r,b,power = in_gate_power(mvp,truth,paths,phase,reg)
    weights = [gate_scores(fit,r,b,power,indices) for fit,indices in zip(regs,absent,strict=True)]
    rotated = [phase*rotation for _,rotation in rotations]
    tracks = [registrations(without,(paths,p),reg,single,variance)[0] for p in rotated]
    penalty = np.array([[10*np.log10(no/gate_scores(fit,r,b,power,on))
                         for no,fit,on in zip(weights,regs,h,strict=True)] for h in tracks])
    raw = np.zeros((len(rotations),len(ALL_METHODS),len(without)),dtype=bool)
    removed = np.zeros_like(raw)
    local_removed = np.zeros(raw.shape,dtype=int)
    for w in PHASES.values():
        for t in range(*w.indices(len(without))):
            no = static_scores(abs(without[t])**2,fixed,detectors)
            for j,(score,flags) in enumerate(no):
                removed[:,j,t] = associated_main(mvp,peaks_for_score(score,flags),truth)
                local_removed[:,j,t] = flags[local].sum()
            for i, p in enumerate(rotated):
                full = without[t]+p[t,0]*paths[0]+p[t,1]*paths[1]
                yes = static_scores(abs(full)**2,fixed,detectors)
                for j,(score,flags) in enumerate(yes):
                    raw[i,j,t] = associated_main(mvp,peaks_for_score(score,flags),truth)
                for j, (fit,h) in enumerate(zip(regs,tracks[i],strict=True),start=3):
                    for received, baseline, store in ((full,yes,raw),(without[t],no,removed)):
                        score = fit.score(received,h[t],fixed)
                        flags = registered_flags(score,baseline[2][1],reg.near,trim,ca)
                        if rotations[i][0] == check_angle and t in (0,23,64,119):
                            np.testing.assert_array_equal(flags,ca(score))
                        store[i,j,t] = associated_main(mvp,peaks_for_score(score,flags),truth)
                        if store is removed:
                            local_removed[i,j,t] = flags[local].sum()
    yield from angle_rows(rotations,raw,removed,penalty,local_removed,len(local[0]))


def angle_rows(rotations,raw,removed,penalty,local_removed,local_cells):
    confirmed = raw & ~removed
    for i,(angle,rotation) in enumerate(rotations):
        for window,w in PHASES.items():
            for j,method in enumerate(ALL_METHODS):
                row = dict(relative_phase_deg=angle,rotation_deg=np.rad2deg(np.angle(rotation)),phase=window,
                           method=method,frames=len(confirmed[i,j,w]),raw_detected_frames=raw[i,j,w].sum(),
                           removed_gate_frames=removed[i,j,w].sum(),
                           ambiguous_frames=(raw[i,j,w] & removed[i,j,w]).sum(),
                           confirmed_detected_frames=confirmed[i,j,w].sum(),confirmed_pd=confirmed[i,j,w].mean(),
                           absorption_max_db="",absorption_mean_db="",absorption_gt_1db_frames="",
                           slope_only_frames="",original_only_frames="",removed_local_cuts=len(confirmed[i,j,w])*local_cells,
                           removed_local_flags=local_removed[i,j,w].sum())
                if j >= 3:
                    loss = penalty[i,j-3,w]
                    row.update(absorption_max_db=loss.max(),absorption_mean_db=loss.mean(),
                               absorption_gt_1db_frames=(loss > ABSORPTION_DB).sum())
                if method == NEW:
                    row.update(slope_only_frames=(confirmed[i,-1,w] & ~confirmed[i,-2,w]).sum(),
                               original_only_frames=(~confirmed[i,-1,w] & confirmed[i,-2,w]).sum())
                yield row


def refine_angles(metrics):
    late = [r for r in metrics if r["phase"] == "late" and r["relative_phase_deg"] in ANGLES]
    extra = set()
    for group in (None,*TARGET_GROUPS):
        rows = [r for r in late if group is None or r["target_group"] == group]
        for key,sign in (("confirmed_detected_frames",1),("absorption_gt_1db_frames",-1),("removed_local_flags",-1)):
            gains = {a:sign*sum((1 if r["method"] == NEW else -1)*r[key] for r in rows
                               if r["relative_phase_deg"] == a and r["method"] in (OLD,NEW)) for a in ANGLES}
            for a, b in zip(ANGLES,(*ANGLES[1:],360),strict=True):
                if (gains[a] < 0) != (gains[b%360] < 0):
                    extra.update(range(a+10,b,10))
    return sorted(extra)


def write_rows(kind, rows):
    with (OUTPUT_DIR/f"isac_initial_phase_{kind}.csv").open("w",encoding="utf-8",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    labels = ("CA-CFAR","Mean removal","Fixed map","Single ref.","Per path","History guard","Phase slope guard")
    late = [r for r in metrics if r["phase"] == "late" and r["relative_phase_deg"] != ARCHIVED]
    angles = sorted({r["relative_phase_deg"] for r in late})
    for i, (method,label) in enumerate(zip(ALL_METHODS,labels,strict=True)):
        rows = [r for r in late if r["method"] == method]
        for ax, numerator, denominator in (
            (axes[0,0],"confirmed_detected_frames","frames"),
            (axes[0,1],"absorption_gt_1db_frames","frames"),
            (axes[1,0],"removed_local_flags","removed_local_cuts"),
        ):
            if rows[0][numerator] == "":
                continue
            rate = []
            for angle in angles:
                matched = [r for r in rows if r["relative_phase_deg"] == angle]
                rate.append(100*sum(r[numerator] for r in matched)/sum(r[denominator] for r in matched))
            ax.plot([*angles,360],[*rate,rate[0]],"o-",color=f"C{i}",label=label,markersize=3)
    local = [r for r in false_alarms if r["phase"] == "late" and r["cells"] == LOCAL]
    cuts = [sum(r["cuts"] for r in local if r["method"] == method) for method in ALL_METHODS]
    rates = [100*sum(r["false_alarms"] for r in local if r["method"] == method)/n
             for method,n in zip(ALL_METHODS,cuts,strict=True)]
    axes[1,1].bar(labels,rates,color=[f"C{i}" for i in range(len(labels))])
    axes[1,1].tick_params(axis="x",labelrotation=40)
    for ax,title,units in zip(axes.flat,("Confirmed low-speed detection","Target attenuation > 1 dB",
                                         "Held-out current-frame local flags","Target-free local false alarms"),
                              ("Scored frames (%)","Scored frames (%)","Local cells (%)","Local cells (%)"),strict=True):
        ax.set(title=title,ylabel=units)
        ax.grid(axis="y",alpha=0.25)
    for ax in (axes[0,0],axes[0,1],axes[1,0]):
        ax.set(xlabel="Initial relative phase (degrees)",xlim=(0,360),xticks=range(0,361,60))
    axes[0,0].legend(fontsize=7,ncol=2)
    fig.suptitle("Aliased frame slopes · 0.70 coherent power · frames 65–120")
    fig.savefig(OUTPUT_DIR/"isac_initial_phase_comparison.png",dpi=170)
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
    reference_cycles = (bins-0.2*np.sign(bins))*FRAME_PERIOD_S/(shape[1]*mvp["T_SYM_S"])
    reference_cycles -= np.round(reference_cycles)
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    variance = noise_std**2
    gen = rng(mvp,SENSING_KEY)
    noise = np.array([rd_spectrum(noise_std*mvp["complex_noise"](gen,shape),tx) for _ in range(frames)])
    scale = np.sqrt(mean_power(accepted_case(mvp,tx,25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp,tx,static,scale,noise_std)
    reg,single = PathRegistration(fixed),ClutterRegistration(fixed)
    regs = (single,reg,reg,reg)
    pair = reg.doppler_pair
    specifications = []
    for group,speed in zip(TARGET_GROUPS,(0.5,1),strict=True):
        case = accepted_case(mvp,tx,speed*mvp["DELTA_V_M_S"])
        weak,scenes = range_cases(mvp,tx,case)
        _,truth,full = next(s for s in scenes if s[0]["separation_label"] == "0")
        paths = target_components(mvp,tx,truth,full-weak)
        phase,cycles = phase_history(mvp,FRAME_PERIOD_S,truth,frames)
        r,b = np.unravel_index(np.argmax(abs(paths[0,reg.rows[:,None],pair])),(len(reg.rows),2))
        assert b == 1
        assert np.all(abs(truth[[WEAK,WEAK_SECONDARY],1]) > 6*mvp["DELTA_V_M_S"])
        target_scale = np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10))
        specifications.append((group,truth,paths,phase,cycles[0],weak,target_scale,(reg.rows[r],pair[b])))
    zero = clutter_spectrum(mvp,tx,iid,WIDTH,static)[0]
    spread = clutter_spectrum(mvp,tx,phase_model(iid,reference_cycles,COHERENCE),WIDTH,static)[0]
    prior = {}
    for kind in ("metrics","false_alarms"):
        with (OUTPUT_DIR/f"isac_clutter_slope_gap_{kind}.csv").open(encoding="utf-8",newline="") as f:
            prior[kind] = [r for r in csv.DictReader(f) if r["regime"] == "alias" and float(r["coherence"]) == COHERENCE]
    metrics,false_alarms = [],[]

    def run_pass(angles, coarse):
        for name, drifts in (*LADDER,*DIAGNOSTICS):
            if name not in SCENARIOS:
                continue
            base,_ = shift_paths(zero,shape[0],drifts)
            power,dc = column_power(base),base[:,:,shape[1]//2].copy()
            del base
            clutter,_ = shift_paths(spread,shape[0],drifts)
            match_spectrum(clutter,power,dc)
            band = clutter[:,:,pair]
            masks = independent_masks(mvp,shape,drifts)
            local = np.nonzero(masks[-1])
            for group,truth,paths,phase,cycles,weak,target_scale,cell in specifications:
                shifted,_ = shifted_columns(band,reference_cycles[pair],cycles,0)
                without = noise+target_scale*clutter+weak
                without[:,:,pair] = noise[:,:,pair]+target_scale*shifted+weak[:,pair]
                r,b = cell
                first = shifted[0,r,1]
                reference = paths[0,r,b]*phase[0,0]*first.conj()
                rotations = [(a,rotation_for_angle(paths,phase,cell,first,a)) for a in angles]
                for a,rotation in rotations:
                    expected = np.exp(1j*np.deg2rad(a))
                    np.testing.assert_allclose(rotation*reference/abs(reference),expected,atol=1e-12,rtol=0)
                context = dict(sigma_bins=WIDTH,scenario=name,coherence=COHERENCE,frame_period_s=FRAME_PERIOD_S,
                               drift_36_bins=drifts[0],drift_39_bins=drifts[1],drift_43_bins=drifts[2],
                               path_mismatch_bins=np.ptp(drifts),target_group=group,main_speed_m_s=truth[MAIN,1],
                               target_cycles_per_frame=cycles,anchor_range_bin=r,anchor_doppler_bin=b-shape[1]//2,
                               archived_phase_deg=np.rad2deg(np.angle(reference))%360)
                if coarse:
                    empty = noise+scale*clutter
                    empty[:,:,pair] = noise[:,:,pair]+scale*shifted
                    check = []
                    collect(measure_empty(empty,fixed,detectors,regs,variance,masks),context,check)
                    old = [q for q in prior["false_alarms"] if q["scenario"] == name and q["target_group"] == group]
                    compare_archive(check,old,("phase","method","cells","cuts","false_alarms"))
                    false_alarms.extend(check)
                    del empty
                    rotations.insert(0,(ARCHIVED,1))
                measured = [dict(context,**r) for r in measure_angles(mvp,without,truth,paths,phase,rotations,
                                                                   fixed,detectors,regs,variance,local,
                                                                   ARCHIVED if coarse else None)]
                if coarse:
                    old = [q for q in prior["metrics"] if q["scenario"] == name and q["target_group"] == group]
                    check = [q for q in measured if q["relative_phase_deg"] == ARCHIVED]
                    compare_archive(check,old,("phase","method","raw_detected_frames","removed_gate_frames",
                                               "ambiguous_frames","confirmed_detected_frames","absorption_gt_1db_frames"))
                    for measured_row,old_row in zip(check,old,strict=True):
                        if measured_row["absorption_max_db"] != "":
                            for key in ("absorption_max_db","absorption_mean_db"):
                                np.testing.assert_allclose(measured_row[key],float(old_row[key]),atol=1e-10,rtol=0)
                metrics.extend(measured)
                del without
                print(f"{name} {group}: {'coarse' if coarse else 'refined'} phase sweep complete",flush=True)
            del clutter, band

    run_pass(ANGLES,True)
    write_rows("metrics",metrics)
    write_rows("false_alarms",false_alarms)
    extra = refine_angles(metrics) if REFINE else []
    print(f"Refinement angles: {extra}",flush=True)
    if extra:
        run_pass(extra,False)
        write_rows("metrics",metrics)
    plot_results(metrics,false_alarms)


if __name__ == "__main__":
    main()
