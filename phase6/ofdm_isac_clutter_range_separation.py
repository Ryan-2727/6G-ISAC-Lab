"""Move only the slow target through a fixed clutter range and fixed background map."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    ALL_METHODS, CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, MAIN,
    SENSING_KEY, SENSING_SNR_DB, TEST_WIDTHS, WEAK, background_gain, build_scenarios,
    clutter_spectrum, count_false_alarms, evaluation_masks, load_mvp, create_mvp_model, mean_power,
    noise_with_clutter, plt, projected_detector, random_phases, rd_spectrum, rng,
    scored_maps, static_clutter, strongest_peaks,
)
from ofdm_isac_multi_target import MAIN_SECONDARY, N_CANDIDATES
from ofdm_isac_range_walk import moving_grid
from ofdm_isac_two_path import SECONDARY_DELAY_SAMPLES, SECONDARY_TAP, match_frame_power, path_grids


OUTPUT_DIR = Path(__file__).resolve().parent
SEPARATIONS = (None, -4, -3, -2, -1.5, -1, -0.75, -0.5, -0.25, 0, 0.5, 1)
TARGET_GROUPS = ("half_bin", "one_bin")


def accepted_case(mvp, tx_grid, velocity):
    case, = (case for case in build_scenarios(mvp, tx_grid, velocity) if case[0]["delta_velocity_bins"] == 6)
    return case


def range_cases(mvp, tx_grid, reference):
    meta, truth, _, clean, _ = reference
    velocity = truth[MAIN, 1]
    dr = mvp["DELTA_R_M"]
    clutter_range = mvp["RANGE_M"][CLUTTER_BINS[0]]
    _, paths = path_grids(mvp, tx_grid, velocity)
    main_grid, _ = match_frame_power(*paths, SECONDARY_TAP)
    main_grid *= 10**(meta["main_component_change_db"] / 20)
    main_reference = rd_spectrum(main_grid, tx_grid)
    main_power = mean_power(main_reference)
    weak = clean - main_reference
    np.testing.assert_allclose(10 * np.log10(mean_power(weak) / main_power), -6, atol=1e-12, rtol=0)
    results = []
    for offset in SEPARATIONS:
        requested = clutter_range + offset * dr if offset is not None else truth[MAIN, 0]
        shift = requested - truth[MAIN, 0]
        # The main target's direct and secondary delays both translate, with their relative
        # delay, Doppler, and tap unchanged. The weak target remains at its original range.
        shifted_truth = truth.copy()
        shifted_truth[[MAIN, MAIN_SECONDARY], 0] += shift
        extra_s = SECONDARY_DELAY_SAMPLES / mvp["SAMPLE_RATE_HZ"]
        delay = 2 * (meta["main_range_mid_m"] + shift) / mvp["C_M_S"]
        n, m = tx_grid.shape
        mid_s = ((m - 1) * mvp["T_SYM_S"] + (n - 1) / mvp["SAMPLE_RATE_HZ"]) / 2
        delay += 2 * velocity * mid_s / mvp["C_M_S"]
        primary = mvp["ALPHA"] * moving_grid(mvp, tx_grid, delay, velocity, path_factor=2)
        echo = mvp["ALPHA"] * moving_grid(mvp, tx_grid, delay + extra_s, -velocity, path_factor=2)
        main = rd_spectrum(primary + SECONDARY_TAP * echo, tx_grid)
        main *= np.sqrt(main_power / mean_power(main))
        np.testing.assert_allclose(mean_power(main), main_power, atol=1e-12, rtol=0)
        if offset is None:
            np.testing.assert_allclose(main, main_reference, atol=1e-10, rtol=1e-12)
            full = clean
        else:
            full = main + weak
        nearest = int(np.argmin(abs(mvp["RANGE_M"] - requested)))
        gap = (requested - clutter_range) / dr
        info = dict(separation_label="reference" if offset is None else f"{offset:g}",
                    separation_bins=gap, separation_m=gap * dr, target_range_m=requested,
                    target_range_bin=nearest, closest_clutter_m=min(abs(requested - mvp["RANGE_M"][list(CLUTTER_BINS)])),
                    reference_clutter_to_scene_db=CLUTTER_DB,
                    actual_clutter_to_scene_db=CLUTTER_DB + 10*np.log10(mean_power(clean) / mean_power(full)))
        results.append((info, shifted_truth, full))
    assert next(info["target_range_bin"] for info, _, _ in results if info["separation_label"] == "0") == CLUTTER_BINS[0]
    return weak, results


def select_peaks(background, target, gain, detectors, trials):
    peaks = np.full((len(ALL_METHODS), trials, N_CANDIDATES, 2), -1, dtype=int)
    for i, received in enumerate(background):
        for j, (score, flags) in enumerate(scored_maps(target + received, gain, detectors)):
            chosen = strongest_peaks(score, flags)
            if chosen:
                peaks[j, i, :len(chosen)] = chosen
    return peaks


def associated_main(mvp, peaks, truth):
    coordinates = np.stack((mvp["RANGE_M"][peaks[..., 0]], mvp["VELOCITY_M_S"][peaks[..., 1]]), axis=-1)
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    distance = np.linalg.norm((coordinates[..., None, :] - truth) / widths, axis=-1)
    valid = peaks[..., 0] >= 0
    return (valid & (distance.argmin(axis=-1) == MAIN) & (distance[..., MAIN] <= 1)).any(axis=-1)


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.1), layout="constrained")
    labels = ("CA-CFAR", "Average Removal", "Background normalization")
    gaps = ["reference" if gap is None else f"{gap:g}" for gap in SEPARATIONS]
    for j, (method, label) in enumerate(zip(ALL_METHODS, labels, strict=True)):
        for ax, group in zip(axes[:2], TARGET_GROUPS, strict=True):
            rates = np.array([[row["confirmed_pd"] for row in metrics if row["method"] == method
                               and row["target_group"] == group and row["separation_label"] == gap]
                              for gap in gaps]) * 100
            ax.plot(range(len(gaps)), rates.mean(axis=1), marker=".", label=label, color=f"C{j}")
            ax.fill_between(range(len(gaps)), rates.min(axis=1), rates.max(axis=1), color=f"C{j}", alpha=0.14)
        rows = [row for row in false_alarms if row["method"] == method
                and row["cells"] == "at_clutter_ranges_near_zero"]
        axes[2].plot([row["sigma_bins"] for row in rows], [100 * row["pfa"] for row in rows],
                     marker="o", label=label)
    for ax, title in zip(axes[:2], ("Main target at 1.004 m/s", "Main target at 2.008 m/s"), strict=True):
        ax.set(title=title, xticks=range(len(gaps)), xticklabels=["Prior", *gaps[1:]],
               xlabel="Signed offset from strongest clutter (range bins)", ylabel="Confirmed detection (%)",
               ylim=(0, 105))
        ax.tick_params(axis="x", labelrotation=40)
    axes[2].set(title="Local false alarms, target-free", xlabel="Clutter spread (Doppler bins)",
                ylabel="False alarms per cell (%)", xticks=TEST_WIDTHS)
    axes[2].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.savefig(OUTPUT_DIR / "isac_clutter_range_separation_comparison.png", dpi=170)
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
    cases = [accepted_case(mvp, tx_grid, k * mvp["DELTA_V_M_S"]) for k in (0.5, 1)]
    fixed_targets = [range_cases(mvp, tx_grid, case) for case in cases]
    fast = accepted_case(mvp, tx_grid, 25.0)
    calibration_scale = np.sqrt(mean_power(fast[3]) * 10**(CLUTTER_DB / 10))
    gain = background_gain(mvp, tx_grid, static_rows, calibration_scale, noise_std)
    with (OUTPUT_DIR / "isac_background_normalization_metrics.csv").open(encoding="utf-8", newline="") as source:
        archived = {(float(row["sigma_bins"]), row["target_group"], row["method"]): row for row in csv.DictReader(source)}
    with (OUTPUT_DIR / "isac_background_normalization_false_alarms.csv").open(encoding="utf-8", newline="") as source:
        false_archive = {(float(row["sigma_bins"]), row["method"], row["cells"]): row
                         for row in csv.DictReader(source) if row["background"] == "clutter_and_noise"}

    metrics, false_alarms = [], []
    for sigma in TEST_WIDTHS:
        clutter, _ = clutter_spectrum(mvp, tx_grid, phases, sigma, static_rows)
        false_rows = count_false_alarms(noise_with_clutter(noises, clutter, calibration_scale),
                                        gain, detectors, masks, "clutter_and_noise", sigma, trials)
        for row in false_rows:
            old = false_archive[sigma, row["method"], row["cells"]]
            assert row["false_alarms"] == int(old["false_alarms"]) and row["cuts"] == int(old["cuts"])
        false_alarms.extend(false_rows)
        for group, case, (weak, scenes) in zip(TARGET_GROUPS, cases, fixed_targets, strict=True):
            scale = np.sqrt(mean_power(case[3]) * 10**(CLUTTER_DB / 10))
            background = list(noise_with_clutter(noises, clutter, scale))
            low_removed = select_peaks(background, weak, gain, detectors, trials)
            for info, truth, clean in scenes:
                peaks = select_peaks(background, clean, gain, detectors, trials)
                raw = associated_main(mvp, peaks, truth)
                false_in_gate = associated_main(mvp, low_removed, truth)
                confirmed = raw & ~false_in_gate
                for j, method in enumerate(ALL_METHODS):
                    raw_count, count = raw[j].sum(), confirmed[j].sum()
                    if info["separation_label"] == "reference":
                        # Re-evaluation adds clutter/noise in a different order but the baseline
                        # must give the same selected hits as the previous experiment.
                        assert raw_count == int(archived[sigma, group, method]["main_detected_frames"])
                    metrics.append(dict(
                        sigma_bins=sigma, target_group=group, main_speed_m_s=truth[MAIN, 1],
                        **info, method=method, frames=trials, raw_detected_frames=raw_count,
                        target_removed_gate_frames=false_in_gate[j].sum(),
                        ambiguous_gate_frames=(raw[j] & false_in_gate[j]).sum(),
                        confirmed_detected_frames=count, confirmed_pd=count / trials,
                        confirmed_only_vs_ca_frames=(confirmed[j] & ~confirmed[0]).sum(),
                        ca_only_confirmed_frames=(~confirmed[j] & confirmed[0]).sum(),
                        confirmed_only_vs_mean_frames=(confirmed[j] & ~confirmed[1]).sum(),
                        mean_only_confirmed_frames=(~confirmed[j] & confirmed[1]).sum(),
                        excess_vs_best_baseline_frames=count - max(confirmed[0].sum(), confirmed[1].sum()),
                    ))
            print(f"{sigma:.2f} Doppler bins | {group} | completed {len(scenes)} separations", flush=True)
    for name, rows in (("metrics", metrics), ("false_alarms", false_alarms)):
        with (OUTPUT_DIR / f"isac_clutter_range_separation_{name}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, false_alarms)


if __name__ == "__main__":
    main()
