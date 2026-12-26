"""Pair one and two targets, each with the accepted time-varying two-path model."""

import csv

import numpy as np
from scipy.stats import binomtest

from ofdm_isac_high_mobility import (
    COMM_SNR_DB, DATA_KEY, OUTPUT_DIR, SENSING_KEY, SENSING_SNR_DB, SPEED_BINS,
    TARGET_RANGE_M, load_mvp, create_mvp_model, mean_power, plt, rng,
)
from ofdm_isac_range_walk import moving_grid
from ofdm_isac_two_path import SECONDARY_DELAY_SAMPLES, SECONDARY_TAP, match_frame_power, path_grids


WEAK_RANGE_OFFSET_BINS = 6
WEAK_POWER_DB = -6.0
N_CANDIDATES = 2
NMS_HALF_WIDTH = 2
MODELS = ("single_target", "two_targets")
MAIN, WEAK, MAIN_SECONDARY, WEAK_SECONDARY, UNASSOCIATED = range(5)


def sensing_waveforms(mvp, tx_grid, velocity):
    _, main_paths = path_grids(mvp, tx_grid, velocity)
    single, main_scale = match_frame_power(*main_paths, SECONDARY_TAP)
    sample_rate = mvp["SAMPLE_RATE_HZ"]
    weak_delay = 2 * TARGET_RANGE_M / mvp["C_M_S"] + WEAK_RANGE_OFFSET_BINS / sample_rate
    weak_direct = moving_grid(mvp, tx_grid, weak_delay, velocity, path_factor=2)
    weak_secondary = moving_grid(mvp, tx_grid, weak_delay + SECONDARY_DELAY_SAMPLES / sample_rate,
                                 -velocity, path_factor=2)
    weak = mvp["ALPHA"] * (weak_direct + SECONDARY_TAP * weak_secondary)
    weak_scale = np.sqrt(mean_power(single) / mean_power(weak))
    weak *= weak_scale
    relative_amplitude = 10**(WEAK_POWER_DB / 20)
    dual, scale = match_frame_power(single, weak, relative_amplitude)
    main_weight = scale / np.sqrt(1 + relative_amplitude**2)
    main_direct = main_scale / np.sqrt(1 + abs(SECONDARY_TAP)**2) * main_paths[0]
    two_direct = main_weight * (main_direct + relative_amplitude * weak_scale * mvp["ALPHA"] * weak_direct)
    return (single, dual), weak, main_weight, (main_direct, two_direct)


def strongest_peaks(power, detected):
    # Same 5x5 local-maximum rule as Phase 3, then cap the detector output at two peaks.
    candidates = np.argwhere(detected)
    order = np.argsort(-power[tuple(candidates.T)], kind="stable")
    peaks = []
    for r, v in candidates[order]:
        width = NMS_HALF_WIDTH
        neighborhood = power[max(0, r-width):r+width+1, max(0, v-width):v+width+1]
        if power[r, v] == neighborhood.max():
            peaks.append((r, v))
            if len(peaks) == N_CANDIDATES:
                break
    return peaks


def associate(point, truth, bin_widths):
    # Truth is used only during scoring, after the detector has chosen its peaks.
    distance = np.linalg.norm((truth - point) / bin_widths, axis=1)
    nearest = int(np.argmin(distance))
    return nearest if distance[nearest] <= 1 else UNASSOCIATED


def validate_detector():
    power = np.zeros((14, 14))
    power[4, 4], power[4, 5], power[8, 8], power[11, 11] = 10, 9, 7, 6
    np.testing.assert_array_equal(strongest_peaks(power, power > 0), [(4, 4), (8, 8)])
    assert strongest_peaks(power, power < 0) == []
    truth = np.array(((4, 4), (10, 4), (7, 4), (13, 4)))
    assert associate((7, 4), truth, (1, 1)) == MAIN_SECONDARY
    assert associate((4, 5), truth, (1, 1)) == MAIN
    assert associate((4, 6), truth, (1, 1)) == UNASSOCIATED


def conditional_errors(labels, estimates, target_index, true_position):
    trial, rank = np.nonzero(labels == target_index)
    _, first = np.unique(trial, return_index=True)
    errors = estimates[trial[first], rank[first]] - true_position
    return np.sqrt(np.mean(errors**2, axis=0)) if len(first) else (np.nan, np.nan)


def compare_speed(mvp, tx_grid, velocity):
    n, m = tx_grid.shape
    trials = mvp["N_TRIALS"]
    midpoint_time = ((m - 1) * mvp["T_SYM_S"] + (n - 1) / mvp["SAMPLE_RATE_HZ"]) / 2
    range_axis, velocity_axis = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    bin_widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    main_mid_range = TARGET_RANGE_M - velocity * midpoint_time
    weak_offset_m = WEAK_RANGE_OFFSET_BINS * bin_widths[0]
    secondary_mid_range = TARGET_RANGE_M + SECONDARY_DELAY_SAMPLES * bin_widths[0] + velocity * midpoint_time
    truth = np.array(((main_mid_range, velocity), (main_mid_range + weak_offset_m, velocity),
                      (secondary_mid_range, -velocity), (secondary_mid_range + weak_offset_m, -velocity)))
    distances = np.linalg.norm((truth[:, None] - truth) / bin_widths, axis=-1)
    assert np.all(distances[np.triu_indices(len(truth), k=1)] > 2)
    cells = np.column_stack((np.argmin(abs(range_axis[:, None] - truth[:, 0]), axis=0),
                             np.argmin(abs(velocity_axis[:, None] - truth[:, 1]), axis=0)))
    trim = mvp["TRAIN_HALF_WIDTH"]
    assert np.all((cells >= trim) & (cells < np.array(tx_grid.shape) - trim))

    (single, dual), weak, amplitude_scale, direct_only = sensing_waveforms(mvp, tx_grid, velocity)
    np.testing.assert_allclose(mean_power(single), mean_power(dual), atol=mvp["ATOL"], rtol=0)
    np.testing.assert_array_equal(match_frame_power(single, weak, 0)[0], single)
    rd_power, cfar, peak_index = mvp["range_doppler_power"], mvp["cfar_detections"], mvp["peak_index"]
    weak_only_peak = peak_index(rd_power(weak, tx_grid))
    assert associate((range_axis[weak_only_peak[0]], velocity_axis[weak_only_peak[1]]), truth, bin_widths) == WEAK
    clean_power = [rd_power(grid, tx_grid) for grid in (single, dual)]

    sensor_rng = rng(mvp, SENSING_KEY)
    noise_std = np.sqrt(abs(mvp["ALPHA"])**2 * 10**(-SENSING_SNR_DB / 10))
    nearest_detections = np.empty((trials, len(MODELS), len(truth)), dtype=bool)
    global_peaks = np.empty((trials, len(MODELS), 2), dtype=int)
    estimates = np.full((trials, len(MODELS), N_CANDIDATES, 2), np.nan)
    labels = np.full(estimates.shape[:-1], -1, dtype=int)
    echo_dependent_counts = np.zeros((trials, len(MODELS)), dtype=int)
    for trial in range(trials):
        noise = noise_std * mvp["complex_noise"](sensor_rng, tx_grid.shape)
        for idx, grid in enumerate((single, dual)):
            power = rd_power(grid + noise, tx_grid)
            detected = cfar(power)
            nearest_detections[trial, idx] = detected[tuple(cells.T)]
            global_peaks[trial, idx] = peak_index(power)
            for rank, (r, v) in enumerate(strongest_peaks(power, detected)):
                point = (range_axis[r], velocity_axis[v])
                estimates[trial, idx, rank] = point
                labels[trial, idx, rank] = associate(point, truth, bin_widths)
            physical_paths = (MAIN_SECONDARY,) if idx == 0 else (MAIN_SECONDARY, WEAK_SECONDARY)
            secondary_labels = [label for label in labels[trial, idx] if label in physical_paths]
            if secondary_labels:
                # Remove only the secondary components, keeping the direct gains and noise fixed.
                no_echo = rd_power(direct_only[idx] + noise, tx_grid)
                retained = {associate((range_axis[r], velocity_axis[v]), truth, bin_widths)
                            for r, v in strongest_peaks(no_echo, cfar(no_echo))}
                echo_dependent_counts[trial, idx] = sum(label not in retained for label in secondary_labels)

    main_selected = (labels == MAIN).any(axis=-1)
    weak_selected = (labels == WEAK).any(axis=-1)
    secondary_physical = labels == MAIN_SECONDARY
    secondary_physical[:, 1] |= labels[:, 1] == WEAK_SECONDARY
    secondary_frames = secondary_physical.any(axis=-1)
    common = dict(velocity_m_s=velocity, frames=trials, comm_reference_snr_db=COMM_SNR_DB,
                  sensing_reference_snr_db=SENSING_SNR_DB, weak_to_main_power_db=WEAK_POWER_DB,
                  main_range_mid_m=truth[MAIN, 0], weak_range_mid_m=truth[WEAK, 0],
                  main_secondary_range_mid_m=truth[MAIN_SECONDARY, 0],
                  weak_secondary_range_mid_m=truth[WEAK_SECONDARY, 0], secondary_velocity_m_s=-velocity)
    for name, (r, v) in zip(("main", "weak", "main_secondary", "weak_secondary"), cells):
        common[f"{name}_range_bin"] = r
        common[f"{name}_doppler_bin"] = v - m // 2
    metrics = []
    for idx, name in enumerate(MODELS):
        has_weak = idx == 1
        counts = nearest_detections[:, idx].sum(axis=0)
        main_found, weak_found = int(main_selected[:, idx].sum()), int(weak_selected[:, idx].sum())
        main_ci = binomtest(main_found, trials).proportion_ci(method="wilson")
        weak_ci = binomtest(weak_found, trials).proportion_ci(method="wilson")
        main_range_rmse, main_velocity_rmse = conditional_errors(labels[:, idx], estimates[:, idx], MAIN, truth[MAIN])
        weak_range_rmse, weak_velocity_rmse = conditional_errors(labels[:, idx], estimates[:, idx], WEAK, truth[WEAK])
        all_r, all_v = global_peaks[:, idx].T
        global_main_range_rmse = np.sqrt(mean_power(range_axis[all_r] - truth[MAIN, 0]))
        global_main_velocity_rmse = np.sqrt(mean_power(velocity_axis[all_v] - velocity))
        metrics.append(dict(
            **common, model=name, total_clean_grid_power=mean_power(single if idx == 0 else dual),
            main_nearest_detections=counts[MAIN], weak_nearest_cell_passes=counts[WEAK],
            main_secondary_nearest_detections=counts[MAIN_SECONDARY],
            weak_secondary_nearest_cell_passes=counts[WEAK_SECONDARY],
            main_detected_frames=main_found, main_pd=main_found / trials,
            main_pd_ci95_low=main_ci.low, main_pd_ci95_high=main_ci.high,
            weak_gate_selected_frames=weak_found, weak_pd=weak_found / trials if has_weak else np.nan,
            weak_pd_ci95_low=weak_ci.low if has_weak else np.nan, weak_pd_ci95_high=weak_ci.high if has_weak else np.nan,
            both_targets_detected_frames=np.count_nonzero(main_selected[:, idx] & weak_selected[:, idx]) if has_weak else 0,
            main_cond_range_rmse_m=main_range_rmse, main_cond_velocity_rmse_m_s=main_velocity_rmse,
            weak_cond_range_rmse_m=weak_range_rmse if has_weak else np.nan,
            weak_cond_velocity_rmse_m_s=weak_velocity_rmse if has_weak else np.nan,
            main_global_range_rmse_m=global_main_range_rmse, main_global_velocity_rmse_m_s=global_main_velocity_rmse,
            main_global_nearest_hits=np.all(global_peaks[:, idx] == cells[MAIN], axis=-1).sum(),
            main_secondary_global_nearest_hits=np.all(global_peaks[:, idx] == cells[MAIN_SECONDARY], axis=-1).sum(),
            main_secondary_selected_frames=(labels[:, idx] == MAIN_SECONDARY).any(axis=-1).sum(),
            weak_secondary_gate_selected_frames=(labels[:, idx] == WEAK_SECONDARY).any(axis=-1).sum(),
            any_secondary_lock_frames=secondary_frames[:, idx].sum(),
            any_secondary_lock_candidates=secondary_physical[:, idx].sum(),
            echo_dependent_lock_frames=np.count_nonzero(echo_dependent_counts[:, idx]),
            echo_dependent_lock_candidates=echo_dependent_counts[:, idx].sum(),
            strongest_cfar_is_secondary_frames=secondary_physical[:, idx, 0].sum(),
            second_cfar_is_secondary_frames=secondary_physical[:, idx, 1].sum(),
            weak_missed_with_secondary_frames=np.count_nonzero(~weak_selected[:, idx] & secondary_frames[:, idx])
            if has_weak else 0,
            clean_main_nearest_power=clean_power[idx][tuple(cells[MAIN])],
            clean_weak_nearest_power=clean_power[idx][tuple(cells[WEAK])],
        ))
    fixed, two = metrics
    paired = dict(
        **common, main_component_change_db=20 * np.log10(amplitude_scale),
        clean_main_nearest_change_db=10 * np.log10(two["clean_main_nearest_power"] / fixed["clean_main_nearest_power"]),
        main_pd_delta=two["main_pd"] - fixed["main_pd"],
        main_single_only_frames=np.count_nonzero(main_selected[:, 0] & ~main_selected[:, 1]),
        main_two_only_frames=np.count_nonzero(main_selected[:, 1] & ~main_selected[:, 0]),
        secondary_lock_single_only_frames=np.count_nonzero(secondary_frames[:, 0] & ~secondary_frames[:, 1]),
        secondary_lock_two_only_frames=np.count_nonzero(secondary_frames[:, 1] & ~secondary_frames[:, 0]),
    )
    return metrics, paired


def verify_single_target(row, reference):
    names = dict(main_nearest_detections="cfar_mid_detections",
                 main_secondary_nearest_detections="cfar_secondary_detections",
                 main_global_nearest_hits="midpoint_peak_hits",
                 main_secondary_global_nearest_hits="secondary_peak_hits",
                 main_global_range_rmse_m="r_mid_rmse_m", main_global_velocity_rmse_m_s="v_rmse_m_s",
                 total_clean_grid_power="sense_clean_mean_power", clean_main_nearest_power="clean_mid_bin_power")
    for column, saved in names.items():
        np.testing.assert_allclose(row[column], float(reference[saved]), atol=1e-12, rtol=1e-12, err_msg=column)


def plot_comparison(metrics):
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.8), sharex=True, layout="constrained")
    fig.suptitle("Shared-frame OFDM ISAC · one versus two targets")
    trials = metrics[0]["frames"]
    panels = (("main_pd", "Main target detection", 1), ("weak_gate_selected_frames", "Weak-location selection rate", trials),
              ("any_secondary_lock_frames", "Secondary-location lock rate", trials),
              ("main_cond_range_rmse_m", "Main target range RMSE (m)", 1),
              ("weak_cond_range_rmse_m", "Weak target range RMSE (m)", 1),
              ("weak_cond_velocity_rmse_m_s", "Weak target velocity RMSE (m/s)", 1))
    for name, label, style in zip(MODELS, ("Single target", "Two targets"), ("s--", "o-")):
        rows = [row for row in metrics if row["model"] == name and row["velocity_m_s"] >= 0]
        negative, = (row for row in metrics if row["model"] == name and row["velocity_m_s"] < 0)
        for ax, (key, ylabel, scale) in zip(axes.flat, panels):
            line, = ax.plot([row["velocity_m_s"] for row in rows], [row[key] / scale for row in rows],
                            style, label=label, markersize=4)
            ax.plot(negative["velocity_m_s"], negative[key] / scale, marker=line.get_marker(),
                    color=line.get_color(), markersize=5)
            ax.set_ylabel(ylabel)
            ax.grid(alpha=0.25)
    axes[0, 0].legend(fontsize=8)
    for ax in axes[-1]:
        ax.set_xlabel("Radial speed (m/s)")
    fig.savefig(OUTPUT_DIR / "isac_multi_target_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    validate_detector()
    n, m = mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"]
    bits = rng(mvp, DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
    tx_grid = mvp["qpsk_map"](bits)
    velocities = sorted([25.0] + [index * mvp["DELTA_V_M_S"] for index in SPEED_BINS])
    with (OUTPUT_DIR / "isac_two_path_metrics.csv").open(encoding="utf-8", newline="") as source:
        references = {float(row["velocity_m_s"]): row for row in csv.DictReader(source) if row["model"] == "two_path"}
    assert velocities == sorted(references)
    metrics, pairs = [], []
    for velocity in velocities:
        rows, paired = compare_speed(mvp, tx_grid, velocity)
        verify_single_target(rows[0], references[velocity])
        metrics.extend(rows)
        pairs.append(paired)
        single, two = rows
        print(f"{velocity:+8.3f} m/s | main {single['main_detected_frames']}→{two['main_detected_frames']}/{two['frames']} "
              f"| weak {two['weak_gate_selected_frames']}/{two['frames']} "
              f"| both {two['both_targets_detected_frames']}/{two['frames']} "
              f"| secondary locks {single['any_secondary_lock_frames']}→{two['any_secondary_lock_frames']}/{two['frames']}",
              flush=True)
    for name, rows in (("isac_multi_target_metrics.csv", metrics), ("isac_multi_target_deltas.csv", pairs)):
        with (OUTPUT_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_comparison(metrics)


if __name__ == "__main__":
    main()
