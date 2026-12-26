"""Causal registration of the empty-scene clutter map and paired target-absorption checks."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    ALL_METHODS, CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY,
    SENSING_SNR_DB, background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt,
    projected_detector, random_phases, rd_spectrum, rng, scored_maps, static_clutter, strongest_peaks,
)
from ofdm_isac_clutter_range_drift import DRIFT_REGIONS, local_masks, receive, shift_clutter
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases
from ofdm_isac_multi_target import MAIN, N_CANDIDATES


OUTPUT_DIR = Path(__file__).resolve().parent
WIDTHS = (0.75, 0.85, 1.0)
DRIFTS = (-0.75, -0.50, -0.375, 0.375, 0.50, 0.75)
METHODS = (*ALL_METHODS, "online_registered_ca_cfar")
ALPHA = 1/8
SHIFT_GRID = np.arange(-40, 41) / 40
PHASES = {"early": slice(0, 24), "late": slice(64, 120)}
ABSORPTION_DB = 1.0


def range_response(offset, n_range):
    return (np.sinc(offset)/np.sinc(offset/n_range))**2


class ClutterRegistration:
    """Track one reference profile, and translate calibrated clutter power only."""

    def __init__(self, fixed_gain):
        n, m = fixed_gain.shape
        mid = m // 2
        self.near = slice(mid-5, mid+6)
        self.zero_column = mid
        calibrated = 1/fixed_gain
        # Choose the farthest of the three strongest DC rows from calibration, not from target truth.
        anchors = np.sort(np.argsort(calibrated[:, mid])[-3:])
        self.rows = anchors[-1] + np.arange(-2, 3)
        self.profile = calibrated[self.rows, mid]-1
        templates = range_response(np.arange(-2, 3)[None, :] - SHIFT_GRID[:, None], n)
        self.templates = templates / np.linalg.norm(templates, axis=1, keepdims=True)
        excess = np.maximum(calibrated[anchors, self.near]-1, 0)
        residual = calibrated[:, self.near].copy()
        residual[anchors] -= excess
        offsets = np.arange(n)[None, :, None] - anchors[None, None, :] - SHIFT_GRID[:, None, None]
        kernels = range_response(offsets, n)
        np.testing.assert_allclose(kernels.sum(axis=1), 1, atol=1e-12, rtol=0)
        self.gains = 1/(residual + kernels @ excess)
        self.center = len(SHIFT_GRID)//2
        np.testing.assert_allclose(self.gains[self.center], fixed_gain[:, self.near], atol=1e-12, rtol=0)
        self.gains[self.center] = fixed_gain[:, self.near]

    def history(self, reference_samples, noise_variance):
        """Index for frame t depends only on profiles observed through frame t-1."""
        profile = self.profile.copy()
        indices = np.empty(len(reference_samples), dtype=int)
        for t, sample in enumerate(reference_samples):
            indices[t] = self.center if t == 0 else np.argmax(self.templates @ profile)
            profile = (1-ALPHA)*profile + ALPHA*(abs(sample)**2/noise_variance-1)
        return indices

    def score(self, received, t_index, fixed_gain):
        power = abs(received)**2
        score = power*fixed_gain
        score[:, self.near] = power[:, self.near]*self.gains[t_index]
        return score


def peaks_for_score(score, flags):
    peaks = np.full((N_CANDIDATES, 2), -1, dtype=int)
    found = strongest_peaks(score, flags)
    if found:
        peaks[:len(found)] = found
    return peaks


def selected_methods(received, fixed_gain, detectors):
    return np.array([peaks_for_score(score, flags) for score, flags in scored_maps(received, fixed_gain, detectors)])


def target_weight_penalty(mvp, truth, isolated, reg, history, removed_history):
    r, b = np.nonzero(
        ((mvp["RANGE_M"][:, None]-truth[MAIN, 0])/mvp["DELTA_R_M"])**2
        + ((mvp["VELOCITY_M_S"]-truth[MAIN, 1])/mvp["DELTA_V_M_S"])**2 <= 1
    )
    assert np.all((b >= reg.near.start) & (b < reg.near.stop))
    power = abs(isolated[r, b])**2
    weights = reg.gains[:, r, b-reg.near.start] @ power
    # Compare against a map updated with the same noise and clutter history but without the main target.
    return 10*np.log10(weights[removed_history]/weights[history]), 10*np.log10(weights[reg.center]/weights[removed_history])


def evaluate_targets(mvp, backgrounds, weak, scenes, fixed, detectors, reg, sample, variance,
                     windows, sigma, drift, group):
    trials = len(backgrounds)
    active = sorted({t for window in windows.values() for t in range(*window.indices(trials))})
    removed = np.full((len(ALL_METHODS), trials, N_CANDIDATES, 2), -1, dtype=int)
    for t in active:
        removed[:, t] = selected_methods(backgrounds[t]+weak, fixed, detectors)
    removed_history = reg.history(sample + weak[reg.rows, reg.zero_column], variance)
    ca = detectors[0]
    rows = []
    for offset, truth, clean in scenes:
        history = reg.history(sample + clean[reg.rows, reg.zero_column], variance)
        penalty, shifted_penalty = target_weight_penalty(mvp, truth, clean-weak, reg, history, removed_history)
        raw = np.zeros((len(METHODS), trials), dtype=bool)
        ambiguous = np.zeros_like(raw)
        for t in active:
            full = backgrounds[t]+clean
            raw[:3, t] = associated_main(mvp, selected_methods(full, fixed, detectors), truth)
            ambiguous[:3, t] = associated_main(mvp, removed[:, t], truth)
            # Freeze the current map in the target-removal scoring control. The diagnostic
            # removed_history above is deliberately not used for detection scoring.
            for received, dest in ((full, raw), (backgrounds[t]+weak, ambiguous)):
                score = reg.score(received, history[t], fixed)
                dest[3, t] = associated_main(mvp, peaks_for_score(score, ca(score)), truth)
        confirmed = raw & ~ambiguous
        for phase, window in windows.items():
            frames = len(range(*window.indices(trials)))
            for j, method in enumerate(METHODS):
                current, fixed_hits = confirmed[j, window], confirmed[2, window]
                row = dict(sigma_bins=sigma, drift_bins=drift, target_group=group, target_offset_bins=offset,
                           main_speed_m_s=truth[MAIN, 1], phase=phase, method=method, frames=frames,
                           raw_detected_frames=raw[j, window].sum(), removed_gate_frames=ambiguous[j, window].sum(),
                           ambiguous_frames=(raw[j, window] & ambiguous[j, window]).sum(),
                           confirmed_detected_frames=current.sum(), confirmed_pd=current.mean(),
                           only_vs_fixed_frames=(current & ~fixed_hits).sum(),
                           fixed_only_frames=(fixed_hits & ~current).sum(),
                           mean_estimated_drift_bins="", estimate_mae_bins="", absorption_mean_db="",
                           absorption_max_db="", absorption_gt_1db_frames="", clutter_overlap_change_db="")
                if j == 3:
                    estimate = SHIFT_GRID[history[window]]
                    row.update(mean_estimated_drift_bins=estimate.mean(), estimate_mae_bins=abs(estimate-drift).mean(),
                               absorption_mean_db=penalty[window].mean(), absorption_max_db=penalty[window].max(),
                               absorption_gt_1db_frames=(penalty[window] > ABSORPTION_DB).sum(),
                               clutter_overlap_change_db=shifted_penalty[window].mean())
                rows.append(row)
    return rows


def evaluate_false(backgrounds, gain, detectors, reg, variance, windows, masks, sigma, drift):
    history = reg.history(backgrounds[:, reg.rows, reg.zero_column], variance)
    counts = {phase: np.zeros((len(METHODS), len(masks)), dtype=int) for phase in windows}
    for phase, window in windows.items():
        for t in range(*window.indices(len(backgrounds))):
            z = backgrounds[t]
            score = reg.score(z, history[t], gain)
            flags = [f for _, f in scored_maps(z, gain, detectors)] + [detectors[0](score)]
            for j, flag in enumerate(flags):
                counts[phase][j] += [np.count_nonzero(flag[mask]) for mask in masks]
    rows = []
    for phase, window in windows.items():
        frames = len(range(*window.indices(len(backgrounds))))
        for j, method in enumerate(METHODS):
            for k, cells in enumerate(DRIFT_REGIONS):
                cuts = frames*masks[k].sum() if j != 1 or cells != "zero_at_clutter_ranges" else 0
                count = counts[phase][j, k]
                rows.append(dict(sigma_bins=sigma, drift_bins=drift, phase=phase, method=method, cells=cells,
                                 frames=frames, cuts=cuts, false_alarms=count, pfa=count/cuts if cuts else np.nan))
    return rows


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    labels = ("CA-CFAR", "Average Removal", "Fixed background", "Online registration")
    for method, label in zip(METHODS, labels, strict=True):
        for ax, group in zip(axes[0], TARGET_GROUPS, strict=True):
            rows = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                    and r["target_group"] == group and r["target_offset_bins"] == "-1" and r["method"] == method]
            ax.plot([r["drift_bins"] for r in rows], [100*r["confirmed_pd"] for r in rows], "o-", label=label)
        rows = [r for r in false_alarms if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                and r["cells"] == "moving_clutter_range_bands" and r["method"] == method]
        axes[1, 0].plot([r["drift_bins"] for r in rows], [100*r["pfa"] for r in rows], "o-", label=label)
    for group, offset in ((g, o) for g in TARGET_GROUPS for o in ("-1", "0")):
        rows = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late" and r["method"] == METHODS[-1]
                and r["target_group"] == group and r["target_offset_bins"] == offset]
        label = f"{rows[0]['main_speed_m_s']:.3f} m/s, {'adjacent' if offset == '-1' else 'co-located'}"
        axes[1, 1].plot([r["drift_bins"] for r in rows], [r["absorption_max_db"] for r in rows], "o-", label=label)
    axes[1, 1].axhline(ABSORPTION_DB, color="0.35", linestyle=":", linewidth=1)
    for ax, title, ylabel in zip(axes.flat, ("Initially adjacent, 1.004 m/s", "Initially adjacent, 2.008 m/s",
                                            "Local false alarms", "Target-induced map attenuation"),
                                 ("Confirmed detection (%)", "Confirmed detection (%)", "False alarms per cell (%)",
                                  "Maximum within late window (dB)"), strict=True):
        ax.set(title=title, xlabel="Signed clutter range drift (bins)", ylabel=ylabel)
        ax.grid(alpha=0.25)
    axes[1, 0].legend(fontsize=8)
    axes[1, 1].legend(fontsize=8)
    fig.suptitle("0.85 Doppler-bin spread · frames 65–120")
    fig.savefig(OUTPUT_DIR / "isac_online_background_comparison.png", dpi=170)
    plt.close(fig)


def verify_zero(metrics, false_rows):
    with (OUTPUT_DIR / "isac_clutter_range_drift_metrics.csv").open(encoding="utf-8", newline="") as source:
        archived = {(r["target_group"], r["target_offset_bins"], r["method"]): r for r in csv.DictReader(source)
                    if float(r["sigma_bins"]) == 0.85 and float(r["drift_bins"]) == 0}
    for key, reference in archived.items():
        rows = [r for r in metrics if tuple(r[k] for k in ("target_group", "target_offset_bins", "method")) == key]
        for field in ("raw_detected_frames", "confirmed_detected_frames"):
            assert sum(r[field] for r in rows) == int(reference[field]), (key, field)
    with (OUTPUT_DIR / "isac_clutter_range_drift_false_alarms.csv").open(encoding="utf-8", newline="") as source:
        archived = {(r["method"], r["cells"]): r for r in csv.DictReader(source)
                    if float(r["sigma_bins"]) == 0.85 and float(r["drift_bins"]) == 0}
    for key, reference in archived.items():
        rows = [r for r in false_rows if (r["method"], r["cells"]) == key]
        for field in ("false_alarms", "cuts"):
            assert sum(r[field] for r in rows) == int(reference[field]), (key, field)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    trials = mvp["N_TRIALS"]
    tx = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    ca = mvp["cfar_detections"]
    detectors = (ca, projected_detector(mvp, shape), ca)
    static = static_clutter(mvp, tx, mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS), shape[1]//2]
    phases = random_phases(mvp, CLUTTER_PHASE_KEY, trials, shape[1])
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    gen = rng(mvp, SENSING_KEY)
    noises = [rd_spectrum(noise_std*mvp["complex_noise"](gen, shape), tx) for _ in range(trials)]
    fixed_targets = []
    for speed in (0.5, 1):
        case = accepted_case(mvp, tx, speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp, tx, case)
        fixed_targets.append((weak, np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10)),
                              [(info["separation_label"], truth, clean) for info, truth, clean in scenes
                               if info["separation_label"] in ("-1", "0")]))
    scale = np.sqrt(mean_power(accepted_case(mvp, tx, 25.0)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp, tx, static, scale, noise_std)
    reg = ClutterRegistration(fixed)
    assert reg.rows[2] == CLUTTER_BINS[-1]
    # Blind one-step jump: changing only the first observed frame must affect later maps only.
    initial = np.sqrt(1+reg.profile)*noise_std
    shifted = np.sqrt(1+20*range_response(np.arange(-2, 3)-0.75, shape[0]))*noise_std
    trial = reg.history(np.vstack((initial, np.tile(shifted, (79, 1)))), noise_std**2)
    assert SHIFT_GRID[trial[0]] == SHIFT_GRID[trial[1]] == 0 and SHIFT_GRID[trial[-1]] == 0.75

    metrics, false_alarms = [], []
    for sigma in WIDTHS:
        lines, _ = clutter_spectrum(mvp, tx, phases, sigma, static)
        drifts = sorted((*DRIFTS, 0)) if sigma == 0.85 else DRIFTS
        for drift in drifts:
            windows = PHASES if drift else {**PHASES, "transition": slice(24, 64)}
            clutter = shift_clutter(lines, shape[0], drift)
            background = np.array(list(receive(noises, clutter, scale)))
            false_rows = evaluate_false(background, fixed, detectors, reg, noise_std**2,
                                        windows, local_masks(mvp, shape, drift), sigma, drift)
            del background
            target_rows = []
            for group, (weak, target_scale, scenes) in zip(TARGET_GROUPS, fixed_targets, strict=True):
                background = np.array(list(receive(noises, clutter, target_scale)))
                sample = background[:, reg.rows, reg.zero_column]
                target_rows.extend(evaluate_targets(mvp, background, weak, scenes, fixed, detectors, reg,
                                                     sample, noise_std**2, windows, sigma, drift, group))
                del background
            if not drift:
                verify_zero(target_rows, false_rows)
            metrics.extend(target_rows)
            false_alarms.extend(false_rows)
            print(f"Doppler sigma {sigma:.2f} | range drift {drift:+g} bins complete", flush=True)
            del clutter
    for name, rows in (("metrics", metrics), ("false_alarms", false_alarms)):
        with (OUTPUT_DIR / f"isac_online_background_{name}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, false_alarms)


if __name__ == "__main__":
    main()
