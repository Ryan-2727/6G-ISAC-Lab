"""Sweep nonzero-Doppler clutter coherence with the Phase 6 algorithms fixed."""

import csv
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, projected_detector,
    random_phases, rd_spectrum, rng, scored_maps, static_clutter,
)
from ofdm_isac_clutter_range_drift import DRIFT_REGIONS
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, gate_scores, in_gate_power, phase_history, target_components
from ofdm_isac_online_background import ABSORPTION_DB, PHASES, SHIFT_GRID, ClutterRegistration, peaks_for_score
from ofdm_isac_per_path_registration import PathRegistration
from ofdm_isac_phase_slope_guard import HISTORY_LENGTH, METHODS, NEW_METHOD, fit_histories


OUTPUT_DIR = Path(__file__).resolve().parent
WIDTH = 0.85
COHERENCE = (0, 0.05, 0.10, 0.20, 0.35, 0.50, 0.70, 0.85, 1)
SCENARIOS = ("gap_0250", "gap_1125", "gap_1500", "middle_reversed")
ALL_METHODS = (*METHODS, NEW_METHOD)
LOCAL = "moving_clutter_range_bands"


def phase_model(iid, cycles, rho):
    """Fix magnitudes, tuning only the width of iid phase jitter around a rotating carrier."""
    if rho == 0:
        return iid
    carrier = iid[:1]*np.exp(2j*np.pi*np.arange(len(iid))[:,None,None]*cycles)
    jitter = np.angle(iid*carrier.conj())
    width = 0 if rho == 1 else brentq(lambda q: np.sinc(q)**2-rho, 0, 1)
    phases = carrier*np.exp(1j*width*jitter)
    phases[0] = iid[0]
    np.testing.assert_allclose(abs(phases), 1, atol=1e-14, rtol=0)
    np.testing.assert_array_equal(phases[:,:,iid.shape[-1]//2], iid[:,:,iid.shape[-1]//2])
    return phases


def column_power(cube):
    return np.einsum("trb,trb->tb", cube.real, cube.real)+np.einsum("trb,trb->tb", cube.imag, cube.imag)


def match_spectrum(clutter, power, dc):
    """Hold the zero-Doppler waveform and each frame's range-integrated power spectrum fixed."""
    observed = column_power(clutter)
    ratio = np.divide(power, observed, out=np.ones_like(power), where=observed > 0)
    clutter *= np.sqrt(ratio)[:,None,:]
    clutter[:,:,clutter.shape[-1]//2] = dc
    np.testing.assert_allclose(column_power(clutter), power, atol=1e-9, rtol=1e-12)


def circular_distance(a, b):
    delta = a-b
    return abs(delta-np.round(delta))


def registrations(received, added, reg, single, variance):
    reference = received[:,single.rows,single.zero_column]
    samples = received[:,reg.rows[:,None],reg.doppler_pair]
    if added is not None:
        paths, phase = added
        reference = reference + phase @ paths[:,single.rows,single.zero_column]
        samples = samples + np.einsum("tq,qrb->trb", phase, paths[:,reg.rows[:,None],reg.doppler_pair])
    tracks, active, slopes, _ = fit_histories(reg, samples, variance)
    return (single.history(reference,variance), *tracks), active, slopes


def evaluated_maps(received, fixed, detectors, registered, regs, t):
    yield from scored_maps(received,fixed,detectors)
    for reg, track in zip(regs,registered,strict=True):
        score = reg.score(received,track[t],fixed)
        yield score, detectors[0](score)


def lock_rows(applied, slopes, bright, cycles, direct=None):
    """Score known clutter slopes only after all estimator outputs are fixed."""
    clutter = applied & (circular_distance(slopes, cycles) <= 1/HISTORY_LENGTH)
    for window, w in PHASES.items():
        d = dict(phase=window, bright_cell_frames=applied[w][:,bright].size,
                 bright_gate_updates=applied[w][:,bright].sum(), bright_clutter_locks=clutter[w][:,bright].sum(),
                 total_gate_updates=applied[w].sum())
        if direct is not None:
            r, b, target_cycles = direct
            active = applied[w,r,b]
            d.update(direct_cell_frames=len(active),direct_gate_updates=active.sum(),
                     direct_clutter_locks=clutter[w,r,b].sum(),
                     direct_target_locks=(active & (circular_distance(slopes[w,r,b],target_cycles) <= 1/HISTORY_LENGTH)).sum())
        yield d


def measure_empty(empty, fixed, detectors, regs, variance, masks):
    reg, single = regs[-1], regs[0]
    tracks, applied, slopes = registrations(empty,None,reg,single,variance)
    for window, w in PHASES.items():
        frames = len(range(*w.indices(len(empty))))
        counts = np.zeros((len(ALL_METHODS),len(masks)),dtype=int)
        for t in range(*w.indices(len(empty))):
            for j, (_, flags) in enumerate(evaluated_maps(empty[t],fixed,detectors,tracks,regs,t)):
                counts[j] += [np.count_nonzero(flags[mask]) for mask in masks]
        for j, method in enumerate(ALL_METHODS):
            for k, region in enumerate(DRIFT_REGIONS):
                cuts = 0 if j == 1 and region == "zero_at_clutter_ranges" else frames*np.count_nonzero(masks[k])
                count = counts[j,k]
                assert cuts or not count
                yield dict(phase=window,method=method,cells=region,frames=frames,cuts=cuts,false_alarms=count,
                           pfa=count/cuts if cuts else np.nan)
    return applied, slopes


def measure_target(mvp, without, truth, paths, phase, fixed, detectors, regs, variance):
    reg, single = regs[-1], regs[0]
    present, applied, slopes = registrations(without,(paths,phase),reg,single,variance)
    absent, _, _ = registrations(without,None,reg,single,variance)
    r, b, power = in_gate_power(mvp,truth,paths,phase,reg)
    penalties = [10*np.log10(gate_scores(fit,r,b,power,no)/gate_scores(fit,r,b,power,yes))
                 for fit, no, yes in zip(regs,absent,present,strict=True)]
    raw = np.zeros((len(ALL_METHODS),len(without)),dtype=bool)
    removed = np.zeros_like(raw)
    for w in PHASES.values():
        for t in range(*w.indices(len(without))):
            full = without[t]+phase[t,0]*paths[0]+phase[t,1]*paths[1]
            for received, store in ((full,raw),(without[t],removed)):
                for j, (score, flags) in enumerate(evaluated_maps(received,fixed,detectors,present,regs,t)):
                    store[j,t] = associated_main(mvp,peaks_for_score(score,flags),truth)
    confirmed = raw & ~removed
    for window, w in PHASES.items():
        for j, method in enumerate(ALL_METHODS):
            row = dict(phase=window,method=method,frames=len(raw[j,w]),raw_detected_frames=raw[j,w].sum(),
                       removed_gate_frames=removed[j,w].sum(),ambiguous_frames=(raw[j,w] & removed[j,w]).sum(),
                       confirmed_detected_frames=confirmed[j,w].sum(),confirmed_pd=confirmed[j,w].mean(),
                       absorption_max_db="",absorption_mean_db="",absorption_gt_1db_frames="",
                       slope_only_frames="",original_only_frames="")
            if j >= 3:
                loss = penalties[j-3][w]
                row.update(absorption_max_db=loss.max(),absorption_mean_db=loss.mean(),
                           absorption_gt_1db_frames=(loss > ABSORPTION_DB).sum())
            if method == NEW_METHOD:
                row.update(slope_only_frames=(confirmed[-1,w] & ~confirmed[-2,w]).sum(),
                           original_only_frames=(~confirmed[-1,w] & confirmed[-2,w]).sum())
            yield row
    return applied, slopes


def collect(generator, context, output):
    """Collect metric rows and return the estimator trace for offline scoring."""
    while True:
        try:
            output.append(dict(context, **next(generator)))
        except StopIteration as done:
            return done.value


def assert_iid_reference(metrics, false_alarms):
    for name, rows, index, fields in (
        ("metrics",metrics,("sigma_bins","scenario","target_group","target_offset_bins","phase","method"),
         ("raw_detected_frames","removed_gate_frames","ambiguous_frames","confirmed_detected_frames","absorption_gt_1db_frames")),
        ("false_alarms",false_alarms,("sigma_bins","scenario","phase","method","cells"),("cuts","false_alarms")),
    ):
        with (OUTPUT_DIR/f"isac_phase_slope_guard_{name}.csv").open(encoding="utf-8",newline="") as source:
            prior = {tuple(r[k] for k in index):r for r in csv.DictReader(source)}
        comparisons = 0
        for row in rows:
            if row["coherence"] != 0:
                continue
            key = tuple(str(row[k]) for k in index)
            if key not in prior:
                assert name == "metrics"
                continue
            for f in fields:
                assert str(row[f]) == prior[key][f], (key,f,row[f],prior[key][f])
            comparisons += 1
        print(f"IID control | {name}: {comparisons} archived rows matched",flush=True)


def plot_results(metrics, false_alarms, locks):
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    labels = ("CA-CFAR","Mean removal","Fixed map","Single ref.","Per path","History guard","Phase slope guard")
    for method, label in zip(ALL_METHODS,labels,strict=True):
        m = [r for r in metrics if r["method"] == method and r["phase"] == "late"]
        p = [r for r in false_alarms if r["method"] == method and r["phase"] == "late" and r["cells"] == LOCAL]
        for ax, rows, numerator, denominator in (
            (axes[0,1],m,"confirmed_detected_frames","frames"), (axes[1,0],p,"false_alarms","cuts"),
            (axes[1,1],m,"absorption_gt_1db_frames","frames"),
        ):
            if rows[0][numerator] == "":
                continue
            y = [100*sum(r[numerator] for r in rows if r["coherence"] == rho)
                 /sum(r[denominator] for r in rows if r["coherence"] == rho) for rho in COHERENCE]
            ax.plot(COHERENCE,y,"o-",label=label)
    for scene, denominator, numerator, label in (
        ("empty","bright_cell_frames","bright_clutter_locks","Clutter lock, empty scene"),
        ("target","bright_cell_frames","bright_clutter_locks","Clutter lock, target scene"),
        ("target","direct_cell_frames","direct_target_locks","Target lock, direct cell"),
        ("target","direct_cell_frames","direct_clutter_locks","Clutter lock, direct cell"),
    ):
        rows = [r for r in locks if r["scene"] == scene and r["phase"] == "late"]
        y = [100*sum(r[numerator] for r in rows if r["coherence"] == rho)
             /sum(r[denominator] for r in rows if r["coherence"] == rho) for rho in COHERENCE]
        axes[0,0].plot(COHERENCE,y,"o-",label=label)
    for ax, title, ylabel in zip(axes.flat,("Gated frequency locks","Confirmed low-speed detection","Local false alarms",
                                           "Target attenuation > 1 dB"),
                                ("Scored cell-frames (%)","Evaluated frames (%)","Local cells (%)","Evaluated frames (%)"),
                                strict=True):
        ax.set(title=title,xlabel="Coherent power fraction",ylabel=ylabel)
        ax.grid(alpha=0.25)
    for ax in (axes[0,0],axes[0,1],axes[1,1]):
        ax.legend(fontsize=8)
    fig.suptitle("0.85 Doppler-bin spread · 3.1 ms interval · frames 65–120")
    fig.savefig(OUTPUT_DIR/"isac_clutter_coherence_comparison.png",dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"],mvp["N_SYMBOLS"])
    frames = mvp["N_TRIALS"]
    tx = mvp["qpsk_map"](rng(mvp,DATA_KEY).integers(0,2,size=(*shape,2),dtype=np.int8))
    detectors = (mvp["cfar_detections"],projected_detector(mvp,shape),mvp["cfar_detections"])
    static = static_clutter(mvp,tx,mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS),shape[1]//2]
    iid = random_phases(mvp,CLUTTER_PHASE_KEY,frames,shape[1])
    bins = np.arange(shape[1])-shape[1]//2
    cycles = (bins-0.2*np.sign(bins))*FRAME_PERIOD_S/(shape[1]*mvp["T_SYM_S"])
    cycles -= np.round(cycles)
    at_one = abs(bins) == 1
    np.testing.assert_allclose(cycles[at_one], [0.07,-0.07], atol=1e-12, rtol=0)
    coherent = phase_model(iid,cycles,1)
    np.testing.assert_allclose((coherent[1:]*coherent[:-1].conj())[:,:,at_one],
                               np.broadcast_to(np.exp(2j*np.pi*cycles[at_one]),coherent[1:,:,at_one].shape),
                               atol=1e-12,rtol=0)
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    gen = rng(mvp,SENSING_KEY)
    noise = np.array([rd_spectrum(noise_std*mvp["complex_noise"](gen,shape),tx) for _ in range(frames)])
    scale = np.sqrt(mean_power(accepted_case(mvp,tx,25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp,tx,static,scale,noise_std)
    reg, single = PathRegistration(fixed), ClutterRegistration(fixed)
    regs = (single,reg,reg,reg)
    fit_cycles = cycles[reg.doppler_pair]
    targets = []
    for group, speed in zip(TARGET_GROUPS,(0.5,1),strict=True):
        case = accepted_case(mvp,tx,speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp,tx,case)
        _, truth, full = next(scene for scene in scenes if scene[0]["separation_label"] == "0")
        paths = target_components(mvp,tx,truth,full-weak)
        phase, target_cycles = phase_history(mvp,FRAME_PERIOD_S,truth,frames)
        assert np.all(circular_distance(fit_cycles,target_cycles[0]) > 2/HISTORY_LENGTH)
        direct = np.unravel_index(np.argmax(abs(paths[0,reg.rows[:,None],reg.doppler_pair])),(len(reg.rows),2))
        targets.append((group,truth,paths,phase,weak,np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10)),
                        (*direct,target_cycles[0])))
    spectra = [clutter_spectrum(mvp,tx,phase_model(iid,cycles,rho),WIDTH,static)[0] for rho in COHERENCE]
    assert COHERENCE[0] == 0
    metrics, false_alarms, locks = [], [], []
    for name, drifts in (*LADDER,*DIAGNOSTICS):
        if name not in SCENARIOS:
            continue
        drifts = np.asarray(drifts)
        bright = np.isin(reg.rows,np.floor(np.asarray(CLUTTER_BINS)+drifts+0.5).astype(int))
        assert bright.sum() == len(CLUTTER_BINS)
        masks = independent_masks(mvp,shape,drifts)
        for rho, lines in zip(COHERENCE,spectra,strict=True):
            context = dict(sigma_bins=WIDTH,scenario=name,coherence=rho,frame_period_s=FRAME_PERIOD_S,
                           drift_36_bins=drifts[0],drift_39_bins=drifts[1],drift_43_bins=drifts[2],
                           path_mismatch_bins=np.ptp(drifts))
            clutter, _ = shift_paths(lines,shape[0],drifts)
            if rho == 0:
                power = column_power(clutter)
                dc = clutter[:,:,shape[1]//2].copy()
            else:
                match_spectrum(clutter,power,dc)
            empty = noise+scale*clutter
            applied, slopes = collect(measure_empty(empty,fixed,detectors,regs,noise_std**2,masks),context,false_alarms)
            locks.extend(dict(context,scene="empty",target_group="",**r)
                         for r in lock_rows(applied,slopes,bright,fit_cycles))
            del empty
            for group, truth, paths, phase, weak, target_scale, direct in targets:
                without = noise+target_scale*clutter+weak
                target = dict(context,target_group=group,target_offset_bins="0",main_speed_m_s=truth[0,1])
                applied, slopes = collect(measure_target(mvp,without,truth,paths,phase,fixed,detectors,regs,noise_std**2),
                                          target,metrics)
                locks.extend(dict(context,scene="target",target_group=group,**r)
                             for r in lock_rows(applied,slopes,bright,fit_cycles,direct))
                del without
            del clutter
            print(f"{name} | coherent power {rho:.2f} complete",flush=True)
    assert_iid_reference(metrics,false_alarms)
    for kind, rows in (("metrics",metrics),("false_alarms",false_alarms),("locks",locks)):
        with (OUTPUT_DIR/f"isac_clutter_coherence_{kind}.csv").open("w",encoding="utf-8",newline="") as out:
            writer = csv.DictWriter(out,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics,false_alarms,locks)


if __name__ == "__main__":
    main()
