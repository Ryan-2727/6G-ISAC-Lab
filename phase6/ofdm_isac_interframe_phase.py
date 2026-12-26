"""Retest the history guard with signed target Doppler between OFDM frames."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, projected_detector,
    random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_range_drift import DRIFT_REGIONS, receive
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases
from ofdm_isac_history_target_guard import METHODS, measure_false, protected_history, verify_guard
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_multi_target import MAIN, MAIN_SECONDARY
from ofdm_isac_online_background import ABSORPTION_DB, PHASES, ClutterRegistration, peaks_for_score, scored_maps
from ofdm_isac_per_path_registration import PathRegistration
from ofdm_isac_range_walk import moving_grid
from ofdm_isac_two_path import SECONDARY_TAP


OUTPUT_DIR = Path(__file__).resolve().parent
FRAME_PERIOD_S = 0.0031
WIDTHS = (0.75, 0.85, 1.0)
CONTIGUOUS_CASES = ("gap_0375", "gap_1500", "middle_reversed")
CONTROL = (0.85, "same_reference")


def target_components(mvp, tx, truth, isolated):
    """Recover the direct and secondary components at the same reference time as Phase 6."""
    n, m = tx.shape
    midpoint = ((m-1)*mvp["T_SYM_S"] + (n-1)/mvp["SAMPLE_RATE_HZ"])/2
    components = []
    for path, tap in ((MAIN, 1), (MAIN_SECONDARY, SECONDARY_TAP)):
        r, v = truth[path]
        delay = 2*(r+v*midpoint)/mvp["C_M_S"]
        grid = mvp["ALPHA"]*moving_grid(mvp, tx, delay, v, path_factor=2)
        components.append(tap*rd_spectrum(grid, tx))
    total = components[0]+components[1]
    gain = np.sqrt(mean_power(isolated)/mean_power(total))
    np.testing.assert_allclose(gain*total, isolated, atol=1e-10, rtol=1e-12)
    return gain*np.stack(components)


def phase_history(mvp, period, truth, frames):
    velocities = truth[[MAIN, MAIN_SECONDARY], 1]
    cycles = 2*velocities/mvp["WAVELENGTH_M"]*period
    wrapped = cycles - np.round(cycles)
    wrapped[np.isclose(wrapped, 0, atol=1e-13, rtol=0)] = 0
    phase = np.exp(2j*np.pi*np.arange(frames)[:,None]*wrapped[None,:])
    np.testing.assert_allclose(phase[1:]*phase[:-1].conj(),
                               np.broadcast_to(np.exp(2j*np.pi*cycles), phase[1:].shape), atol=1e-12, rtol=0)
    np.testing.assert_allclose(phase[:,0], phase[:,1].conj(), atol=1e-12, rtol=0)
    return phase, wrapped


def in_gate_power(mvp, truth, paths, phase, reg):
    r, b = np.nonzero(
        ((mvp["RANGE_M"][:, None]-truth[MAIN,0])/mvp["DELTA_R_M"])**2
        + ((mvp["VELOCITY_M_S"]-truth[MAIN,1])/mvp["DELTA_V_M_S"])**2 <= 1
    )
    col = b-reg.near.start
    assert np.all((col >= 0) & (b < reg.near.stop))
    return r, col, abs(phase @ paths[:,r,b])**2


def gate_scores(reg, r, b, target_power, indices):
    if indices.ndim == 1:
        gain = reg.gains[indices[:,None], r, b]
    else:
        kernels = reg.kernels[np.arange(3)[None,:,None], indices[...,None], r]
        gain = 1/(reg.residual[r,b]+np.einsum("tqr,qr->tr", kernels, reg.excess[:,b]))
        np.testing.assert_allclose(gain[-1], reg.gain(indices[-1])[r,b], atol=1e-12, rtol=0)
    return np.sum(gain*target_power, axis=1)


def histories(z_without, addition, single, paths, variance):
    path_cells = np.ix_(paths.rows, paths.doppler_pair)
    ref = z_without[:, single.rows, single.zero_column]
    cells = z_without[:, paths.rows[:,None], paths.doppler_pair]
    if addition is not None:
        components, phase = addition
        ref = ref + phase @ components[:,single.rows,single.zero_column]
        cols = components[:, path_cells[0], path_cells[1]]
        cells = cells + np.einsum("tq,qrb->trb", phase, cols)
    guard, protected = protected_history(paths, cells, variance)
    return (single.history(ref, variance), paths.history(cells, variance), guard), protected


def score_sequence(mvp, z_without, truth, components, phase, fixed, detectors, single, per_path, variance):
    absent, _ = histories(z_without, None, single, per_path, variance)
    present, protection = histories(z_without, (components, phase), single, per_path, variance)
    rows, cols, power = in_gate_power(mvp, truth, components, phase, per_path)
    penalties = np.zeros((len(METHODS), len(z_without)))
    for j, reg in enumerate((single, per_path, per_path)):
        weights = gate_scores(reg, rows, cols, power, present[j])
        control = gate_scores(reg, rows, cols, power, absent[j])
        penalties[j+3] = 10*np.log10(control/weights)
    active = sorted({t for w in PHASES.values() for t in range(*w.indices(len(z_without)))})
    raw = np.zeros_like(penalties, dtype=bool)
    removed = np.zeros_like(raw)
    ca = detectors[0]
    for t in active:
        full = z_without[t]+phase[t,0]*components[0]+phase[t,1]*components[1]
        for received, dst in ((full, raw), (z_without[t], removed)):
            for j, (score, flags) in enumerate(scored_maps(received, fixed, detectors)):
                dst[j,t] = associated_main(mvp, peaks_for_score(score, flags), truth)
            for j, reg in enumerate((single, per_path, per_path)):
                score = reg.score(received, present[j][t], fixed)
                dst[j+3,t] = associated_main(mvp, peaks_for_score(score, ca(score)), truth)
    confirmed = raw & ~removed
    for window, w in PHASES.items():
        for j, method in enumerate(METHODS):
            d = dict(phase=window, method=method, frames=len(confirmed[j,w]),
                     raw_detected_frames=raw[j,w].sum(), removed_gate_frames=removed[j,w].sum(),
                     ambiguous_frames=(raw[j,w] & removed[j,w]).sum(),
                     confirmed_detected_frames=confirmed[j,w].sum(), confirmed_pd=confirmed[j,w].mean(),
                     guard_only_frames="", unguarded_only_frames="", absorption_max_db="",
                     absorption_mean_db="", absorption_gt_1db_frames="", protected_cell_updates="")
            if j >= 3:
                d.update(absorption_max_db=penalties[j,w].max(), absorption_mean_db=penalties[j,w].mean(),
                         absorption_gt_1db_frames=(penalties[j,w] > ABSORPTION_DB).sum())
            if j == 5:
                d.update(guard_only_frames=(confirmed[5,w] & ~confirmed[4,w]).sum(),
                         unguarded_only_frames=(~confirmed[5,w] & confirmed[4,w]).sum(),
                         protected_cell_updates=protection[w].sum())
            yield d


def plot_results(metrics, fa):
    fig, axes = plt.subplots(2, 2, figsize=(11,7), layout="constrained")
    cohort = [r for r in metrics if r["phase"] == "late" and r["prior_affected"]]
    x = np.arange(2)
    position_labels = ("Adjacent", "Co-located")
    for j, (schedule, label) in enumerate((("reset_reference","Fixed phase"), ("period_3p1_ms","3.1 ms"))):
        for i, method in enumerate(METHODS[-2:]):
            rows = [r for r in cohort if r["schedule"] == schedule and r["method"] == method]
            pd = [100*np.mean([r["confirmed_pd"] for r in rows if r["target_offset_bins"] == o]) for o in ("-1","0")]
            ar = [100*sum(r["absorption_gt_1db_frames"] for r in rows if r["target_offset_bins"] == o)
                  / sum(r["frames"] for r in rows if r["target_offset_bins"] == o) for o in ("-1","0")]
            series = f"{label}, {'guarded' if i else 'unguarded'}"
            for ax, data in zip(axes[0], (pd,ar), strict=True):
                ax.bar(x+(j*2+i-1.5)*0.18, data, width=0.18, label=series)
    for ax, title in zip(axes[0], ("Confirmed detections", "Target attenuation > 1 dB"), strict=True):
        ax.set(xticks=x, xticklabels=position_labels, ylabel="Evaluated frames (%)", title=title)
    axes[0,0].legend(fontsize=8)
    label = ("CA-CFAR", "Mean removal", "Fixed map", "Single ref.", "Per path", "Guard")
    examples = (("gap_0375","half_bin","-1"), ("gap_1500","half_bin","0"))
    for j, (name, group, offset) in enumerate(examples):
        pp = [r for r in cohort if r["sigma_bins"] == 0.85 and
              (r["scenario"],r["target_group"],r["target_offset_bins"]) == (name,group,offset)]
        for i, (schedule,l) in enumerate((("reset_reference","Fixed phase"),("period_3p1_ms","3.1 ms"))):
            vals = [r["confirmed_detected_frames"] for r in pp if r["schedule"] == schedule]
            if vals:
                axes[1,j].bar(np.arange(6)+(i-0.5)*0.38,vals,width=0.38,label=l)
        title = "0.375-bin mismatch, adjacent" if j == 0 else "1.50-bin mismatch, co-located"
        axes[1,j].set(title=title,xticks=np.arange(6),xticklabels=label,ylabel="Confirmed frames / 56",ylim=(0,56))
        axes[1,j].tick_params(axis="x",labelrotation=25)
    axes[1,0].legend(fontsize=8)
    for ax in axes.flat:
        ax.grid(axis="y",alpha=0.25)
    fig.suptitle("Phase 6 · previously affected cases · frames 65–120")
    fig.savefig(OUTPUT_DIR / "isac_interframe_phase_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"],mvp["N_SYMBOLS"])
    frames = mvp["N_TRIALS"]
    contiguous = shape[1]*mvp["T_SYM_S"]
    tx = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0,2,size=(*shape,2),dtype=np.int8))
    ca = mvp["cfar_detections"]
    detectors = (ca, projected_detector(mvp,shape), ca)
    static = static_clutter(mvp,tx,mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS),shape[1]//2]
    phases = random_phases(mvp,CLUTTER_PHASE_KEY,frames,shape[1])
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    gen = rng(mvp,SENSING_KEY)
    noises = [rd_spectrum(noise_std*mvp["complex_noise"](gen,shape),tx) for _ in range(frames)]
    fixed_targets = []
    for speed in (0.5,1):
        case = accepted_case(mvp,tx,speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp,tx,case)
        clean = [(info["separation_label"],truth,target_components(mvp,tx,truth,full-weak))
                 for info,truth,full in scenes if info["separation_label"] in ("-1","0")]
        fixed_targets.append((weak, np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10)), clean))
    scale = np.sqrt(mean_power(accepted_case(mvp,tx,25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp,tx,static,scale,noise_std)
    single, per_path = ClutterRegistration(fixed), PathRegistration(fixed)
    verify_guard(per_path)
    with (OUTPUT_DIR / "isac_history_target_guard_metrics.csv").open(encoding="utf-8",newline="") as source:
        prior = {(float(r["sigma_bins"]),r["scenario"],r["target_group"],r["target_offset_bins"],r["phase"],r["method"]): r
                 for r in csv.DictReader(source)}
    with (OUTPUT_DIR / "isac_history_target_guard_false_alarms.csv").open(encoding="utf-8",newline="") as source:
        prior_false = {(float(r["sigma_bins"]),r["scenario"],r["phase"],r["cells"],r["method"]): r
                       for r in csv.DictReader(source)}
    metrics, fa = [], []
    count_phase_locked = 0
    for sigma in WIDTHS:
        lines, _ = clutter_spectrum(mvp,tx,phases,sigma,static)
        for name, drifts in ((*LADDER,*DIAGNOSTICS) if sigma == 0.85 else LADDER):
            if name.startswith("common_"):
                continue
            clutter, _ = shift_paths(lines,shape[0],drifts)
            case_key = (sigma,name)
            common = dict(sigma_bins=sigma,scenario=name,drift_36_bins=drifts[0],drift_39_bins=drifts[1],
                          drift_43_bins=drifts[2],strongest_reference_gap_bins=abs(drifts[0]-drifts[2]))
            empty = np.array(list(receive(noises,clutter,scale)))
            masks = independent_masks(mvp,shape,drifts)
            for w, counts in measure_false(empty,fixed,per_path,ca,noise_std**2,masks):
                for k,cells in enumerate(DRIFT_REGIONS):
                    rows = [prior_false[(*case_key,w,cells,method)] for method in METHODS]
                    assert all(counts[j,k] == int(rows[j+4]["false_alarms"]) for j in (0,1)), (case_key,w,cells)
                    for old in rows:
                        fa.append(dict(**common,phase=w,method=old["method"],cells=cells,frames=int(old["frames"]),
                                       cuts=int(old["cuts"]),false_alarms=int(old["false_alarms"]),pfa=float(old["pfa"])))
            del empty
            for group, (weak,target_scale,scenes) in zip(TARGET_GROUPS,fixed_targets,strict=True):
                z_without = np.array(list(receive(noises,clutter,target_scale))) + weak
                for offset,truth,components in scenes:
                    key = (*case_key,group,offset)
                    affected = int(prior[(*key,"late",METHODS[4])]["absorption_gt_1db_frames"]) > 0
                    tests = []
                    if affected or (case_key == CONTROL and offset == "-1"):
                        tests.append(("period_3p1_ms",FRAME_PERIOD_S))
                    if sigma == 0.85 and name in CONTIGUOUS_CASES:
                        tests.append(("contiguous",contiguous))
                    if not tests:
                        continue
                    context = dict(**common,target_group=group,target_offset_bins=offset,prior_affected=affected,
                                   main_speed_m_s=truth[MAIN,1])
                    for w in PHASES:
                        for method in METHODS:
                            old = prior[(*key,w,method)]
                            counts = {k:int(old[k]) for k in ("frames","raw_detected_frames","removed_gate_frames",
                                                             "ambiguous_frames","confirmed_detected_frames")}
                            diag = {k:old[k] for k in ("guard_only_frames","unguarded_only_frames","absorption_max_db",
                                                      "absorption_mean_db","absorption_gt_1db_frames","protected_cell_updates")}
                            if method in METHODS[3:]:
                                for field in ("absorption_max_db","absorption_mean_db","absorption_gt_1db_frames"):
                                    diag[field] = float(diag[field])
                            metrics.append(dict(**context,schedule="reset_reference",frame_period_s="",
                                                direct_cycles_per_frame=0,phase=w,method=method,**counts,
                                                confirmed_pd=float(old["confirmed_pd"]),**diag))
                    for schedule, period in tests:
                        phase, cycles = phase_history(mvp,period,truth,frames)
                        for row in score_sequence(mvp,z_without,truth,components,phase,fixed,detectors,single,
                                                  per_path,noise_std**2):
                            if not np.any(cycles):
                                old = prior[(*key,row["phase"],row["method"])]
                                assert row["confirmed_detected_frames"] == int(old["confirmed_detected_frames"])
                                assert row["raw_detected_frames"] == int(old["raw_detected_frames"])
                                count_phase_locked += 1
                            metrics.append(dict(**context,schedule=schedule,frame_period_s=period,
                                                direct_cycles_per_frame=cycles[0],**row))
                del z_without
            print(f"Doppler sigma {sigma:.2f} | {name} complete",flush=True)
            del clutter
    if 0.85 in WIDTHS and CONTIGUOUS_CASES:
        assert count_phase_locked > 0
    for name, rows in (("metrics",metrics),("false_alarms",fa)):
        with (OUTPUT_DIR / f"isac_interframe_phase_{name}.csv").open("w",encoding="utf-8",newline="") as out:
            writer = csv.DictWriter(out,fieldnames=rows[0],lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics,fa)


if __name__ == "__main__":
    main()
