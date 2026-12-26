"""Compare fixed empty-scene background normalization with the Phase 6 baselines."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_clutter_spread import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, MAIN, METHODS, SENSING_KEY,
    SENSING_SNR_DB, TARGET_GROUPS, WEAK, associate, build_scenarios, clutter_spectrum,
    load_mvp, create_mvp_model, mean_power, plt, projected_detector, rd_spectrum, rng, static_clutter,
    strongest_peaks,
)
from ofdm_isac_high_mobility import NOISE_ONLY_KEY, PHASE4_DIR


OUTPUT_DIR = Path(__file__).resolve().parent
TEST_WIDTHS = (0.75, 0.80, 0.85, 0.90, 0.95, 1.00)
CALIBRATION_WIDTH = 0.875
CALIBRATION_FRAMES = 512
CALIBRATION_NOISE_KEY = 62
CALIBRATION_PHASE_KEY = 63
NEW_METHOD = "background_normalized_ca_cfar"
ALL_METHODS = (*METHODS, NEW_METHOD)
REGIONS = ("common_nonzero", "nonzero_within_five_bins", "at_clutter_ranges_near_zero",
           "zero_at_clutter_ranges")


def random_phases(mvp, key, frames, columns):
    phases = np.exp(1j * rng(mvp, key).uniform(-np.pi, np.pi, (frames, len(CLUTTER_BINS), columns)))
    phases[:, :, columns // 2] = 1
    return phases


def background_gain(mvp, tx_grid, static_rows, clutter_scale, noise_std):
    """Estimate a single linear-power background map from independent, target-free frames."""
    phases = random_phases(mvp, CALIBRATION_PHASE_KEY, CALIBRATION_FRAMES, tx_grid.shape[1])
    clutter, _ = clutter_spectrum(mvp, tx_grid, phases, CALIBRATION_WIDTH, static_rows)
    calibration_rng = rng(mvp, CALIBRATION_NOISE_KEY)
    total_power = np.zeros(tx_grid.shape)
    for rows in clutter:
        # Unit-modulus QPSK division and the two unitary FFTs preserve iid complex AWGN.
        received = noise_std * mvp["complex_noise"](calibration_rng, tx_grid.shape)
        received[list(CLUTTER_BINS)] += clutter_scale * rows
        total_power += abs(received)**2
    background = total_power / CALIBRATION_FRAMES
    noise_variance = noise_std**2
    gain = noise_variance / background
    # Check the three modeled row-integrated background means against independent power sums.
    expected = tx_grid.shape[1] * noise_variance + abs(static_rows * clutter_scale)**2
    np.testing.assert_allclose(background[list(CLUTTER_BINS)].sum(axis=1), expected, atol=0, rtol=0.02)
    assert np.all(np.isfinite(gain)) and np.all(gain > 0)
    return gain


def scored_maps(received, gain, detectors):
    power = abs(received)**2
    projected = power.copy()
    projected[:, power.shape[1] // 2] = 0
    for score, detector in zip((power, projected, power * gain), detectors, strict=True):
        yield score, detector(score)


def evaluation_masks(mvp, shape):
    trim, zero = mvp["TRAIN_HALF_WIDTH"], shape[1] // 2
    common = np.zeros(shape, dtype=bool)
    common[trim:-trim, trim:-trim] = True
    common[:, zero] = False
    near = common & (abs(np.arange(shape[1]) - zero) <= trim)
    at_ranges = np.isin(np.arange(shape[0]), CLUTTER_BINS)[:, None]
    dc = at_ranges & (np.arange(shape[1]) == zero)
    return common, near, near & at_ranges, dc


def count_false_alarms(received_frames, gain, detectors, masks, background, sigma, trials):
    counts = np.zeros((len(ALL_METHODS), len(REGIONS)), dtype=int)
    for received in received_frames:
        for j, (_, flags) in enumerate(scored_maps(received, gain, detectors)):
            counts[j] += [np.count_nonzero(flags[mask]) for mask in masks]
    rows = []
    for j, method in enumerate(ALL_METHODS):
        for k, cells in enumerate(REGIONS):
            cuts = masks[k].sum() * trials
            if j == 1 and k == 3:
                cuts = 0  # The projected detector never evaluates a zero-Doppler CUT.
            count = counts[j, k]
            assert cuts or not count
            rows.append(dict(background=background, sigma_bins=sigma, method=method, cells=cells,
                             frames=trials, cuts=cuts, false_alarms=count, pfa=count / cuts if cuts else np.nan))
    return rows


def measure_targets(mvp, case, noises, clutter, gain, detectors):
    _, truth, cells, clean, _ = case
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    ranges, velocities = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    scale = np.sqrt(mean_power(clean) * 10**(CLUTTER_DB / 10))
    clutter_ranges = list(CLUTTER_BINS)
    hits = np.zeros((len(ALL_METHODS), len(noises), 5), dtype=bool)
    for trial, (noise, clutter_rows) in enumerate(zip(noises, clutter, strict=True)):
        received = clean + noise
        received[clutter_ranges] = clean[clutter_ranges] + scale * clutter_rows + noise[clutter_ranges]
        for j, (score, flags) in enumerate(scored_maps(received, gain, detectors)):
            peaks = strongest_peaks(score, flags)
            labels = [associate((ranges[r], velocities[b]), truth, widths) for r, b in peaks]
            main_nearest, weak_nearest = flags[tuple(cells[:2].T)]
            hits[j, trial] = (MAIN in labels, WEAK in labels, main_nearest, weak_nearest,
                              any(r in clutter_ranges for r, _ in peaks))
    return hits


def noise_with_clutter(noises, clutter, scale):
    for noise, rows in zip(noises, clutter, strict=True):
        received = noise.copy()
        received[list(CLUTTER_BINS)] += scale * rows
        yield received


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.1), layout="constrained")
    labels = ("CA-CFAR", "Average Removal", "Background normalization")
    for method, label in zip(ALL_METHODS, labels, strict=True):
        for ax, group in zip(axes[:2], ("half_bin", "one_bin"), strict=True):
            points = [row for row in metrics if row["target_group"] == group and row["method"] == method]
            ax.plot([row["sigma_bins"] for row in points], [100 * row["main_pd"] for row in points],
                    marker="o", label=label)
        local = [row for row in false_alarms if row["background"] == "clutter_and_noise"
                 and row["cells"] == "at_clutter_ranges_near_zero" and row["method"] == method]
        axes[2].plot([row["sigma_bins"] for row in local], [100 * row["pfa"] for row in local],
                     marker="o", label=label)
    for ax, title in zip(axes, ("Main target at 1.004 m/s", "Main target at 2.008 m/s", "Local false alarms")):
        ax.set(title=title, xlabel="Clutter spread (sigma in Doppler bins)", xticks=TEST_WIDTHS)
        ax.grid(alpha=0.3)
    for ax in axes[:2]:
        ax.set(ylabel="Main target detection (%)", ylim=(0, 105))
    axes[2].set(ylabel="False alarm rate per cell (%)")
    axes[2].legend(fontsize=8)
    fig.savefig(OUTPUT_DIR / "isac_background_normalization_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    trials = mvp["N_TRIALS"]
    tx_grid = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    ca = mvp["cfar_detections"]
    detectors = (ca, projected_detector(mvp, shape), ca)
    masks = evaluation_masks(mvp, shape)
    static = static_clutter(mvp, tx_grid, mvp["ofdm_transmit"](tx_grid))
    static_rows = static[list(CLUTTER_BINS), shape[1] // 2]
    phases = random_phases(mvp, CLUTTER_PHASE_KEY, trials, shape[1])
    noise_std = abs(mvp["ALPHA"]) * np.sqrt(10**(-SENSING_SNR_DB / 10))
    gen = rng(mvp, SENSING_KEY)
    noises = [rd_spectrum(noise_std * mvp["complex_noise"](gen, shape), tx_grid) for _ in range(trials)]
    cases = []
    for velocity in (25.0, 0.5 * mvp["DELTA_V_M_S"], mvp["DELTA_V_M_S"]):
        case, = (case for case in build_scenarios(mvp, tx_grid, velocity)
                 if case[0]["delta_velocity_bins"] == 6)
        cases.append(case)
    clutter_scale = np.sqrt(mean_power(cases[0][3]) * 10**(CLUTTER_DB / 10))
    gain = background_gain(mvp, tx_grid, static_rows, clutter_scale, noise_std)
    # A flat calibration changes only the units. With a positive normalization the CUT at DC still exists.
    probe = abs(noises[0])**2
    np.testing.assert_array_equal(ca(probe), ca(0.3 * probe))
    r, b = cases[1][2][MAIN]
    assert b == shape[1] // 2 and gain[r, b] > 0

    with (OUTPUT_DIR / "isac_clutter_spread_metrics.csv").open(encoding="utf-8", newline="") as source:
        archived_targets = {(float(row["sigma_bins"]), row["target_group"], row["method"]): row
                            for row in csv.DictReader(source)}
    with (OUTPUT_DIR / "isac_clutter_spread_false_alarms.csv").open(encoding="utf-8", newline="") as source:
        archived_false = {(row["background"], float(row["sigma_bins"]) if row["sigma_bins"] else "",
                           row["method"], row["cells"]): row for row in csv.DictReader(source)}
    with (PHASE4_DIR / "isac_noise_only_cfar.csv").open(encoding="utf-8", newline="") as source:
        noise_reference, = csv.DictReader(source)
    gen = rng(mvp, NOISE_ONLY_KEY)
    noise_only = (rd_spectrum(np.sqrt(float(noise_reference["sensing_noise_var"]))
                              * mvp["complex_noise"](gen, shape), tx_grid) for _ in range(trials))
    false_alarms = count_false_alarms(noise_only, gain, detectors, masks, "noise_only", "", trials)

    metrics = []
    for sigma in TEST_WIDTHS:
        clutter, _ = clutter_spectrum(mvp, tx_grid, phases, sigma, static_rows)
        false_alarms.extend(count_false_alarms(noise_with_clutter(noises, clutter, clutter_scale),
                                               gain, detectors, masks, "clutter_and_noise", sigma, trials))
        for case, group in zip(cases, TARGET_GROUPS, strict=True):
            hits = measure_targets(mvp, case, noises, clutter, gain, detectors)
            for j, method in enumerate(ALL_METHODS):
                main, weak, main_nearest, weak_nearest, clutter_range = hits[j].T
                metrics.append(dict(
                    sigma_bins=sigma, sigma_m_s=sigma * mvp["DELTA_V_M_S"], target_group=group,
                    method=method, main_speed_m_s=case[0]["velocity_m_s"], frames=trials,
                    main_detected_frames=main.sum(), weak_detected_frames=weak.sum(),
                    main_pd=main.mean(), weak_pd=weak.mean(), main_nearest_frames=main_nearest.sum(),
                    weak_nearest_frames=weak_nearest.sum(), clutter_range_candidate_frames=clutter_range.sum(),
                    main_only_vs_ca_frames=(main & ~hits[0, :, 0]).sum(),
                    ca_only_main_frames=(~main & hits[0, :, 0]).sum(),
                    main_only_vs_mean_frames=(main & ~hits[1, :, 0]).sum(),
                    mean_only_main_frames=(~main & hits[1, :, 0]).sum(),
                ))
                if j < len(METHODS):
                    old = archived_targets[sigma, group, method]
                    for key in ("main_detected_frames", "weak_detected_frames", "main_nearest_frames",
                                "weak_nearest_frames", "clutter_range_candidate_frames"):
                        assert metrics[-1][key] == int(old[key]), (sigma, group, method, key)
        local_gain = gain[list(CLUTTER_BINS)]
        residual = np.sum(abs(clutter[0])**2 * local_gain) / np.sum(abs(clutter[0])**2)
        print(f"{sigma:.2f} bins | {10*np.log10(residual):+.2f} dB clutter score change", flush=True)
    for row in false_alarms:
        key = tuple(row[k] for k in ("background", "sigma_bins", "method", "cells"))
        in_archive = row["cells"] in REGIONS[:2] or (
            row["background"] == "clutter_and_noise" and row["cells"] == REGIONS[2]
        )
        if row["method"] in METHODS and in_archive:
            old = archived_false[key]
            assert row["cuts"] == int(old["cuts"]) and row["false_alarms"] == int(old["false_alarms"]), key
        if row["method"] == NEW_METHOD and row["background"] == "noise_only" and row["cells"] == "common_nonzero":
            np.testing.assert_allclose(row["pfa"], mvp["P_FA_DESIGN"], atol=0, rtol=0.20)

    for name, rows in (("metrics", metrics), ("false_alarms", false_alarms)):
        with (OUTPUT_DIR / f"isac_background_normalization_{name}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, false_alarms)


if __name__ == "__main__":
    main()
