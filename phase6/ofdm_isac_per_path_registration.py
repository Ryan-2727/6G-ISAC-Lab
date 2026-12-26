"""Causally fit and translate individual clutter paths on the paired Phase 6 streams."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_range_drift import DRIFT_REGIONS, receive
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_online_background import (
    ABSORPTION_DB, ALPHA, METHODS, PHASES, SHIFT_GRID, WIDTHS, ClutterRegistration, peaks_for_score, range_response,
)
from ofdm_isac_multi_target import MAIN


OUTPUT_DIR = Path(__file__).resolve().parent
NEW_METHOD = "per_path_registered_ca_cfar"
ALL_METHODS = (*METHODS, NEW_METHOD)


class PathRegistration:
    """Fit three independent shifts without updating per-cell clutter amplitudes."""

    def __init__(self, fixed_gain):
        n, m = fixed_gain.shape
        zero = m // 2
        self.doppler_pair = np.array([zero-1, zero+1])
        self.near = slice(zero-5, zero+6)
        self.center = len(SHIFT_GRID)//2
        calibrated = 1 / fixed_gain
        self.anchors = np.sort(np.argsort(calibrated[:, zero])[-3:])
        self.rows = np.arange(self.anchors[0]-2, self.anchors[-1]+3)
        self.profile = calibrated[np.ix_(self.rows, self.doppler_pair)] - 1
        # Calibrated amplitudes give the relative strength of the three paths. Profiling out
        # a common multiplier lets the observed ±1-band power change with Doppler spread.
        amplitudes = (calibrated[np.ix_(self.anchors, self.doppler_pair)]-1).min(axis=1)
        self.kernels = range_response(
            np.arange(n)[None, None, :] - self.anchors[:, None, None] - SHIFT_GRID[None, :, None], n
        )
        np.testing.assert_allclose(self.kernels.sum(axis=2), 1, atol=1e-12, rtol=0)
        self.templates = self.kernels[:, :, self.rows] * amplitudes[:, None, None]
        self.excess = np.maximum(calibrated[self.anchors, self.near]-1, 0)
        self.residual = calibrated[:, self.near].copy()
        self.residual[self.anchors] -= self.excess
        self.fixed_near = fixed_gain[:, self.near]
        np.testing.assert_allclose(self.gain(np.full(3, self.center)), self.fixed_near, atol=1e-12, rtol=0)

    def fit(self, observation, start):
        indices = start.copy()
        selected = self.templates[np.arange(3), indices]
        profile = selected.sum(axis=0)
        # Coordinate search fits the sum of the three lobes, including overlap between neighbors.
        for _ in range(2):
            for q in range(3):
                other = profile - selected[q]
                candidates = other + self.templates[q]
                similarity = (candidates @ observation) / np.linalg.norm(candidates, axis=1)
                indices[q] = np.argmax(similarity)
                selected[q] = self.templates[q, indices[q]]
                profile = other + selected[q]
        return indices

    def history(self, reference_samples, noise_variance):
        profile = self.profile.copy()
        previous = np.full(3, self.center, dtype=int)
        history = np.empty((len(reference_samples), 3), dtype=int)
        for t, received in enumerate(reference_samples):
            if t:
                previous = self.fit(profile.min(axis=1), previous)
            history[t] = previous
            profile = (1-ALPHA)*profile + ALPHA*(abs(received)**2/noise_variance - 1)
        return history

    def gain(self, indices):
        components = self.kernels[np.arange(3), indices]
        return 1/(self.residual + components.T @ self.excess)

    def score(self, received, indices, fixed_gain):
        power = abs(received)**2
        score = power*fixed_gain
        if not np.all(indices == self.center):
            score[:, self.near] = power[:, self.near]*self.gain(indices)
        return score


def verify_tracking(reg, noise_std):
    known = np.array([-0.75, 0.50, 0.75])
    desired = np.array([np.flatnonzero(SHIFT_GRID == d)[0] for d in known])
    profile = reg.templates[np.arange(3), desired].sum(axis=0)
    clean = np.repeat((noise_std*np.sqrt(1+profile))[:, None], 2, axis=1)
    samples = np.repeat(clean[None, ...], 120, axis=0)
    history = reg.history(samples, noise_std**2)
    assert np.all(history[0] == reg.center)
    np.testing.assert_allclose(SHIFT_GRID[history[-1]], known, atol=0.025, rtol=0)
    # Replacing samples from frame 31 onward cannot change any map through frame 31.
    altered = samples.copy()
    altered[30:] *= 0.2
    np.testing.assert_array_equal(history[:31], reg.history(altered, noise_std**2)[:31])


def gate_weights(mvp, truth, isolated, reg, history):
    r, b = np.nonzero(
        ((mvp["RANGE_M"][:, None]-truth[MAIN, 0])/mvp["DELTA_R_M"])**2
        + ((mvp["VELOCITY_M_S"]-truth[MAIN, 1])/mvp["DELTA_V_M_S"])**2 <= 1
    )
    b -= reg.near.start
    assert np.all((b >= 0) & (b < reg.excess.shape[1]))
    kernels = reg.kernels[np.arange(3)[None, :, None], history[..., None], r]
    # Calculate the very same normalization as the full map, at only the truth-gate cells.
    gain = 1 / (reg.residual[r, b] + np.einsum("tqr,qr->tr", kernels, reg.excess[:, b]))
    for t in (0, len(history)-1):
        np.testing.assert_allclose(gain[t], reg.gain(history[t])[r, b], atol=1e-12, rtol=0)
    return gain @ abs(isolated[r, b+reg.near.start])**2


def measure_targets(mvp, background, weak, scenes, fixed, single, per_path, ca, variance):
    sample = background[:, per_path.rows[:, None], per_path.doppler_pair]
    single_sample = background[:, single.rows, single.zero_column]
    absent = per_path.history(sample + weak[np.ix_(per_path.rows, per_path.doppler_pair)], variance)
    active = sorted({t for window in PHASES.values() for t in range(*window.indices(len(background)))})
    for offset, truth, clean in scenes:
        history = per_path.history(sample + clean[np.ix_(per_path.rows, per_path.doppler_pair)], variance)
        single_history = single.history(single_sample + clean[single.rows, single.zero_column], variance)
        isolated = clean - weak
        score_with = gate_weights(mvp, truth, isolated, per_path, history)
        score_absent = gate_weights(mvp, truth, isolated, per_path, absent)
        penalty = 10*np.log10(score_absent / score_with)
        raw = np.zeros((2, len(background)), dtype=bool)
        removed = np.zeros_like(raw)
        for t in active:
            for j, reg, trajectory in ((0, single, single_history), (1, per_path, history)):
                # Keep the map frozen for the same-frame detection counterfactual.
                for signal, dst in ((clean, raw), (weak, removed)):
                    score = reg.score(background[t]+signal, trajectory[t], fixed)
                    dst[j, t] = associated_main(mvp, peaks_for_score(score, ca(score)), truth)
        confirmed = raw & ~removed
        for phase, w in PHASES.items():
            estimate = SHIFT_GRID[history[w]]
            detector_rows = []
            for j in range(2):
                detector_rows.append(dict(raw_detected_frames=raw[j, w].sum(), removed_gate_frames=removed[j, w].sum(),
                                          ambiguous_frames=(raw[j, w] & removed[j, w]).sum(),
                                          confirmed_detected_frames=confirmed[j, w].sum()))
            yield offset, phase, detector_rows, dict(
                only_vs_single_frames=(confirmed[1, w] & ~confirmed[0, w]).sum(),
                single_only_frames=(~confirmed[1, w] & confirmed[0, w]).sum(),
                estimate_36_bins=estimate[:, 0].mean(), estimate_39_bins=estimate[:, 1].mean(),
                estimate_43_bins=estimate[:, 2].mean(),
                absorption_mean_db=penalty[w].mean(), absorption_max_db=penalty[w].max(),
                absorption_gt_1db_frames=(penalty[w] > ABSORPTION_DB).sum(),
            )


def measure_false(background, fixed, single, per_path, ca, variance, masks):
    one = single.history(background[:, single.rows, single.zero_column], variance)
    paths = per_path.history(background[:, per_path.rows[:, None], per_path.doppler_pair], variance)
    for phase, w in PHASES.items():
        counts = np.zeros((2, len(masks)), dtype=int)
        for t in range(*w.indices(len(background))):
            for j, reg, trajectory in ((0, single, one), (1, per_path, paths)):
                flags = ca(reg.score(background[t], trajectory[t], fixed))
                counts[j] += [np.count_nonzero(flags[mask]) for mask in masks]
        yield phase, counts


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    names = {name for name, _ in LADDER}
    labels = ("CA-CFAR", "Average Removal", "Fixed background", "Single reference", "Per path")
    for method, label in zip(ALL_METHODS, labels, strict=True):
        for ax, group in zip(axes[0], TARGET_GROUPS, strict=True):
            points = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                      and r["scenario"] in names and r["target_group"] == group
                      and r["target_offset_bins"] == "-1" and r["method"] == method]
            ax.plot([r["strongest_reference_gap_bins"] for r in points], [100*r["confirmed_pd"] for r in points],
                    "o-", label=label)
        points = [r for r in false_alarms if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                  and r["scenario"] in names and r["cells"] == "moving_clutter_range_bands" and r["method"] == method]
        axes[1, 0].plot([r["strongest_reference_gap_bins"] for r in points], [100*r["pfa"] for r in points],
                        "o-", label=label)
    for group in TARGET_GROUPS:
        for offset in ("-1", "0"):
            points = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                      and r["scenario"] in names and r["target_group"] == group
                      and r["target_offset_bins"] == offset and r["method"] == NEW_METHOD]
            if points:
                label = f"{points[0]['main_speed_m_s']:.3f} m/s, {'adjacent' if offset == '-1' else 'co-located'}"
                axes[1, 1].plot([r["strongest_reference_gap_bins"] for r in points],
                                [r["absorption_max_db"] for r in points], "o-", label=label)
    axes[1, 1].axhline(ABSORPTION_DB, color="0.4", linestyle=":")
    for ax, title, ylabel in zip(axes.flat, ("Initially adjacent, 1.004 m/s", "Initially adjacent, 2.008 m/s",
                                            "Local false alarms", "Target-induced map attenuation"),
                                 ("Confirmed detection (%)", "Confirmed detection (%)", "False alarms per cell (%)",
                                  "Maximum within late window (dB)"), strict=True):
        ax.set(title=title, xlabel="Strongest-path to reference drift gap (range bins)", ylabel=ylabel)
        ax.grid(alpha=0.25)
    axes[1, 0].legend(fontsize=8)
    axes[1, 1].legend(fontsize=8)
    fig.suptitle("0.85 Doppler-bin spread · frames 65–120")
    fig.savefig(OUTPUT_DIR / "isac_per_path_registration_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    trials = mvp["N_TRIALS"]
    tx = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    ca = mvp["cfar_detections"]
    static = static_clutter(mvp, tx, mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS), shape[1]//2]
    phases = random_phases(mvp, CLUTTER_PHASE_KEY, trials, shape[1])
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    gen = rng(mvp, SENSING_KEY)
    noises = [rd_spectrum(noise_std*mvp["complex_noise"](gen, shape), tx) for _ in range(trials)]
    targets = []
    for speed in (0.5, 1):
        case = accepted_case(mvp, tx, speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp, tx, case)
        targets.append((weak, np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10)),
                        [(r["separation_label"], truth, clean) for r, truth, clean in scenes
                         if r["separation_label"] in ("-1", "0")]))
    scale = np.sqrt(mean_power(accepted_case(mvp, tx, 25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp, tx, static, scale, noise_std)
    single, per_path = ClutterRegistration(fixed), PathRegistration(fixed)
    verify_tracking(per_path, noise_std)
    with (OUTPUT_DIR / "isac_independent_clutter_drift_metrics.csv").open(encoding="utf-8", newline="") as src:
        prior_pd = {(float(r["sigma_bins"]), r["scenario"], r["target_group"], r["target_offset_bins"], r["phase"], r["method"]): r
                    for r in csv.DictReader(src)}
    with (OUTPUT_DIR / "isac_independent_clutter_drift_false_alarms.csv").open(encoding="utf-8", newline="") as src:
        prior_fa = {(float(r["sigma_bins"]), r["scenario"], r["phase"], r["cells"], r["method"]): r for r in csv.DictReader(src)}

    metrics, false_alarms = [], []
    for sigma in WIDTHS:
        lines, _ = clutter_spectrum(mvp, tx, phases, sigma, static)
        for name, drifts in ((*LADDER, *DIAGNOSTICS) if sigma == 0.85 else LADDER):
            clutter, _ = shift_paths(lines, shape[0], drifts)
            common = dict(sigma_bins=sigma, scenario=name, drift_36_bins=drifts[0], drift_39_bins=drifts[1],
                          drift_43_bins=drifts[2], strongest_reference_gap_bins=abs(drifts[0]-drifts[2]))
            masks = independent_masks(mvp, shape, drifts)
            background = np.array(list(receive(noises, clutter, scale)))
            for phase, counts in measure_false(background, fixed, single, per_path, ca, noise_std**2, masks):
                for k, cells in enumerate(DRIFT_REGIONS):
                    key = (sigma, name, phase, cells)
                    originals = [prior_fa[(*key, method)] for method in METHODS]
                    assert counts[0, k] == int(originals[-1]["false_alarms"]), key
                    cuts = int(originals[-1]["cuts"])
                    n = int(counts[1, k])
                    for r in originals:
                        false_alarms.append(dict(**common, phase=phase, cells=cells, method=r["method"],
                                                 frames=int(r["frames"]), cuts=int(r["cuts"]),
                                                 false_alarms=int(r["false_alarms"]), pfa=float(r["pfa"])))
                    false_alarms.append(dict(**common, phase=phase, cells=cells, method=NEW_METHOD,
                                             frames=int(originals[-1]["frames"]), cuts=cuts, false_alarms=n, pfa=n/cuts))
            del background
            for group, (weak, target_scale, scenes) in zip(TARGET_GROUPS, targets, strict=True):
                background = np.array(list(receive(noises, clutter, target_scale)))
                for offset, phase, (old, new), diagnostics in measure_targets(
                    mvp, background, weak, scenes, fixed, single, per_path, ca, noise_std**2
                ):
                    key = (sigma, name, group, offset, phase)
                    originals = [prior_pd[(*key, method)] for method in METHODS]
                    assert all(value == int(originals[-1][col]) for col, value in old.items()), key
                    last = originals[-1]
                    setup = dict(**common, target_group=group, target_offset_bins=offset, phase=phase,
                                 main_speed_m_s=float(last["main_speed_m_s"]), frames=int(last["frames"]))
                    blank = dict.fromkeys(diagnostics, "")
                    for r in originals:
                        counts = {col: int(r[col]) for col in new}
                        prior_diag = dict(blank, absorption_mean_db=r["absorption_mean_db"],
                                          absorption_max_db=r["absorption_max_db"],
                                          absorption_gt_1db_frames=r["absorption_gt_1db_frames"])
                        metrics.append(dict(**setup, method=r["method"], **counts,
                                            confirmed_pd=float(r["confirmed_pd"]), **prior_diag))
                    metrics.append(dict(**setup, method=NEW_METHOD, **new,
                                        confirmed_pd=new["confirmed_detected_frames"]/setup["frames"], **diagnostics))
                del background
            print(f"Doppler sigma {sigma:.2f} | {name} | path drifts {drifts} complete", flush=True)
            del clutter
    for name, rows in (("metrics", metrics), ("false_alarms", false_alarms)):
        with (OUTPUT_DIR / f"isac_per_path_registration_{name}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, false_alarms)


if __name__ == "__main__":
    main()
