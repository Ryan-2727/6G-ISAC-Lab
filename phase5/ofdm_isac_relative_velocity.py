"""Sweep weak-target relative velocity with the accepted two-target detector."""

import csv

import numpy as np

from ofdm_isac_high_mobility import (
    COMM_SNR_DB, DATA_KEY, OUTPUT_DIR, SENSING_KEY, SENSING_SNR_DB, SPEED_BINS,
    TARGET_RANGE_M, load_mvp, create_mvp_model, mean_power, plt, rng,
)
from ofdm_isac_multi_target import (
    MAIN, MAIN_SECONDARY, N_CANDIDATES, WEAK, WEAK_SECONDARY, WEAK_POWER_DB,
    WEAK_RANGE_OFFSET_BINS, associate, conditional_errors, sensing_waveforms,
    strongest_peaks, validate_detector,
)
from ofdm_isac_range_walk import moving_grid
from ofdm_isac_two_path import SECONDARY_DELAY_SAMPLES, SECONDARY_TAP, match_frame_power, path_grids


OFFSET_BINS = (-6, -2, -0.5, 0, 0.5, 2, 6)
PATH_NAMES = ("main", "weak", "main_secondary", "weak_secondary")
ECHO_LABELS = (MAIN_SECONDARY, WEAK_SECONDARY)


def rd_spectrum(received, tx_grid):
    delay = np.fft.ifft(received / tx_grid, axis=0, norm="ortho")
    return np.fft.fftshift(np.fft.fft(delay, axis=1, norm="ortho"), axes=1)


def build_scenarios(mvp, tx_grid, velocity):
    _, main_paths = path_grids(mvp, tx_grid, velocity)
    main, main_scale = match_frame_power(*main_paths, SECONDARY_TAP)
    main_direct = main_scale * main_paths[0] / np.sqrt(1 + abs(SECONDARY_TAP)**2)
    (_, accepted_dual), _, _, (_, accepted_direct) = sensing_waveforms(mvp, tx_grid, velocity)
    n, m = tx_grid.shape
    range_axis, velocity_axis = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    midpoint = ((m - 1) * mvp["T_SYM_S"] + (n - 1) / mvp["SAMPLE_RATE_HZ"]) / 2
    main_initial = TARGET_RANGE_M
    weak_initial = main_initial + WEAK_RANGE_OFFSET_BINS * widths[0]
    weak_delay = 2 * main_initial / mvp["C_M_S"] + WEAK_RANGE_OFFSET_BINS / mvp["SAMPLE_RATE_HZ"]
    delay_excess = SECONDARY_DELAY_SAMPLES / mvp["SAMPLE_RATE_HZ"]
    range_excess = SECONDARY_DELAY_SAMPLES * widths[0]
    relative_amplitude = 10**(WEAK_POWER_DB / 20)
    trim = mvp["TRAIN_HALF_WIDTH"]
    unambiguous_half_width = widths[1] * m / 2
    cases = []
    for delta_bins in OFFSET_BINS:
        delta = delta_bins * widths[1]
        weak_speed = velocity + delta
        assert abs(weak_speed) < unambiguous_half_width
        weak_direct = mvp["ALPHA"] * moving_grid(mvp, tx_grid, weak_delay, weak_speed, path_factor=2)
        weak_echo = mvp["ALPHA"] * moving_grid(mvp, tx_grid, weak_delay + delay_excess, -weak_speed, path_factor=2)
        weak = weak_direct + SECONDARY_TAP * weak_echo
        weak_gain = np.sqrt(mean_power(main) / mean_power(weak))
        mixed, scale = match_frame_power(main, weak_gain * weak, relative_amplitude)
        main_weight = scale / np.sqrt(1 + relative_amplitude**2)
        direct_only = main_weight * (main_direct + relative_amplitude * weak_gain * weak_direct)
        np.testing.assert_allclose(mean_power(mixed), mean_power(main), atol=mvp["ATOL"], rtol=0)
        if delta_bins == 0:
            np.testing.assert_allclose(mixed, accepted_dual, atol=mvp["ATOL"], rtol=0)
            np.testing.assert_allclose(direct_only, accepted_direct, atol=mvp["ATOL"], rtol=0)

        truth = np.array(((main_initial - velocity * midpoint, velocity),
                          (weak_initial - weak_speed * midpoint, weak_speed),
                          (main_initial + range_excess + velocity * midpoint, -velocity),
                          (weak_initial + range_excess + weak_speed * midpoint, -weak_speed)))
        distances = np.linalg.norm((truth[:, None] - truth) / widths, axis=-1)
        assert np.all(distances[np.triu_indices(len(truth), k=1)] > 2)
        cells = np.column_stack((np.argmin(abs(range_axis[:, None] - truth[:, 0]), axis=0),
                                 np.argmin(abs(velocity_axis[:, None] - truth[:, 1]), axis=0)))
        in_cfar = np.all((cells >= trim) & (cells < np.array(tx_grid.shape) - trim), axis=1)
        assert in_cfar[MAIN] and in_cfar[MAIN_SECONDARY]
        weak_only = mvp["range_doppler_power"](weak, tx_grid)
        wr, wv = mvp["peak_index"](weak_only)
        assert associate((range_axis[wr], velocity_axis[wv]), truth, widths) == WEAK
        clean = rd_spectrum(mixed, tx_grid)
        np.testing.assert_allclose(abs(clean)**2, mvp["range_doppler_power"](mixed, tx_grid),
                                   atol=mvp["ATOL"], rtol=1e-12)
        metadata = dict(
            velocity_m_s=velocity, delta_velocity_bins=delta_bins, delta_velocity_m_s=delta,
            weak_velocity_m_s=weak_speed, frames=mvp["N_TRIALS"],
            initial_spacing_m=weak_initial-main_initial, midpoint_spacing_m=truth[WEAK, 0]-truth[MAIN, 0],
            weak_to_main_power_db=WEAK_POWER_DB, comm_reference_snr_db=COMM_SNR_DB,
            sensing_reference_snr_db=SENSING_SNR_DB, total_clean_grid_power=mean_power(mixed),
            clean_power_minus_reference=mean_power(mixed)-mean_power(main),
            main_component_change_db=20 * np.log10(main_weight),
            weak_cell_in_cfar=bool(in_cfar[WEAK]), weak_secondary_cell_in_cfar=bool(in_cfar[WEAK_SECONDARY]),
        )
        for name, (r, v), (actual_r, actual_v) in zip(PATH_NAMES, cells, truth):
            metadata[f"{name}_range_mid_m"] = actual_r
            metadata[f"{name}_velocity_m_s"] = actual_v
            metadata[f"{name}_range_bin"] = r
            metadata[f"{name}_doppler_bin"] = v - m // 2
        cases.append((metadata, truth, cells, clean, rd_spectrum(direct_only, tx_grid)))
    return cases


def detect(mvp, power, truth, widths):
    flags = mvp["cfar_detections"](power)
    positions = [(mvp["RANGE_M"][r], mvp["VELOCITY_M_S"][v]) for r, v in strongest_peaks(power, flags)]
    return flags, positions, [associate(point, truth, widths) for point in positions]


def measure_speed(mvp, tx_grid, velocity):
    cases = build_scenarios(mvp, tx_grid, velocity)
    trials = mvp["N_TRIALS"]
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    shape = (len(cases), trials, N_CANDIDATES)
    labels = np.full(shape, -1, dtype=int)
    estimates = np.full((*shape, 2), np.nan)
    nearest = np.empty((len(cases), trials, len(PATH_NAMES)), dtype=bool)
    echo_dependent = np.zeros((len(cases), trials), dtype=int)
    generator = rng(mvp, SENSING_KEY)
    noise_std = np.sqrt(abs(mvp["ALPHA"])**2 * 10**(-SENSING_SNR_DB / 10))
    for trial in range(trials):
        noise = rd_spectrum(noise_std * mvp["complex_noise"](generator, tx_grid.shape), tx_grid)
        for idx, (_, truth, cells, clean, direct_only) in enumerate(cases):
            flags, points, paths = detect(mvp, abs(clean + noise)**2, truth, widths)
            nearest[idx, trial] = flags[tuple(cells.T)]
            for rank, (point, path) in enumerate(zip(points, paths)):
                estimates[idx, trial, rank] = point
                labels[idx, trial, rank] = path
            echoes = [path for path in paths if path in ECHO_LABELS]
            if echoes:
                _, _, retained = detect(mvp, abs(direct_only + noise)**2, truth, widths)
                echo_dependent[idx, trial] = sum(path not in retained for path in echoes)

    main = (labels == MAIN).any(axis=-1)
    weak = (labels == WEAK).any(axis=-1)
    echo_candidates = np.isin(labels, ECHO_LABELS)
    echo_frames = echo_candidates.any(axis=-1)
    zero = OFFSET_BINS.index(0)
    rows = []
    for idx, (metadata, truth, cells, clean, _) in enumerate(cases):
        main_range, main_speed = conditional_errors(labels[idx], estimates[idx], MAIN, truth[MAIN])
        weak_range, weak_speed = conditional_errors(labels[idx], estimates[idx], WEAK, truth[WEAK])
        weak_available = metadata["weak_cell_in_cfar"]
        rows.append(dict(
            **metadata, main_detected_frames=main[idx].sum(), weak_selected_frames=weak[idx].sum(),
            main_pd=main[idx].mean(), weak_pd=weak[idx].mean() if weak_available else np.nan,
            both_targets_detected_frames=(main[idx] & weak[idx]).sum(),
            main_nearest_detections=nearest[idx, :, MAIN].sum(), weak_nearest_detections=nearest[idx, :, WEAK].sum(),
            main_secondary_nearest_detections=nearest[idx, :, MAIN_SECONDARY].sum(),
            weak_secondary_nearest_detections=nearest[idx, :, WEAK_SECONDARY].sum(),
            main_cond_range_rmse_m=main_range, main_cond_velocity_rmse_m_s=main_speed,
            weak_cond_range_rmse_m=weak_range, weak_cond_velocity_rmse_m_s=weak_speed,
            any_secondary_lock_frames=echo_frames[idx].sum(), any_secondary_lock_candidates=echo_candidates[idx].sum(),
            main_secondary_selected_frames=(labels[idx] == MAIN_SECONDARY).any(axis=-1).sum(),
            weak_secondary_selected_frames=(labels[idx] == WEAK_SECONDARY).any(axis=-1).sum(),
            echo_dependent_lock_frames=np.count_nonzero(echo_dependent[idx]),
            echo_dependent_lock_candidates=echo_dependent[idx].sum(),
            clean_main_nearest_power=abs(clean[tuple(cells[MAIN])])**2,
            clean_weak_nearest_power=abs(clean[tuple(cells[WEAK])])**2,
            main_baseline_only_frames=(main[zero] & ~main[idx]).sum(),
            main_offset_only_frames=(main[idx] & ~main[zero]).sum(),
            weak_baseline_only_frames=(weak[zero] & ~weak[idx]).sum(),
            weak_offset_only_frames=(weak[idx] & ~weak[zero]).sum(),
            lock_baseline_only_frames=(echo_frames[zero] & ~echo_frames[idx]).sum(),
            lock_offset_only_frames=(echo_frames[idx] & ~echo_frames[zero]).sum(),
        ))
    common = all(row["weak_cell_in_cfar"] and row["weak_secondary_cell_in_cfar"] for row in rows)
    for row in rows:
        row["common_speed_in_cfar"] = common
    return rows


def verify_zero(row, baseline):
    renames = dict(weak_selected_frames="weak_gate_selected_frames", weak_nearest_detections="weak_nearest_cell_passes",
                   weak_secondary_nearest_detections="weak_secondary_nearest_cell_passes",
                   weak_secondary_selected_frames="weak_secondary_gate_selected_frames")
    columns = (
        "main_detected_frames", "weak_selected_frames", "both_targets_detected_frames",
        "main_nearest_detections", "weak_nearest_detections", "main_secondary_nearest_detections",
        "weak_secondary_nearest_detections", "main_cond_range_rmse_m", "main_cond_velocity_rmse_m_s",
        "weak_cond_range_rmse_m", "weak_cond_velocity_rmse_m_s", "any_secondary_lock_frames",
        "any_secondary_lock_candidates", "main_secondary_selected_frames", "weak_secondary_selected_frames",
        "echo_dependent_lock_frames", "echo_dependent_lock_candidates", "clean_main_nearest_power",
        "clean_weak_nearest_power", "total_clean_grid_power",
    )
    for key in columns:
        np.testing.assert_allclose(row[key], float(baseline[renames.get(key, key)]),
                                   atol=1e-12, rtol=1e-12, err_msg=key)


def summarize(metrics):
    summaries = []
    for offset in OFFSET_BINS:
        rows = [row for row in metrics if row["delta_velocity_bins"] == offset and row["common_speed_in_cfar"]]
        count_names = (
            "frames", "main_detected_frames", "weak_selected_frames", "both_targets_detected_frames",
            "any_secondary_lock_frames", "echo_dependent_lock_frames", "main_secondary_selected_frames",
            "weak_secondary_selected_frames", "main_baseline_only_frames", "main_offset_only_frames",
            "weak_baseline_only_frames", "weak_offset_only_frames", "lock_baseline_only_frames",
            "lock_offset_only_frames",
        )
        counts = {name: sum(row[name] for row in rows) for name in count_names}
        summary = dict(delta_velocity_bins=offset, delta_velocity_m_s=rows[0]["delta_velocity_m_s"],
                       primary_speed_points=len(rows), **counts, main_pd=counts["main_detected_frames"] / counts["frames"],
                       weak_pd=counts["weak_selected_frames"] / counts["frames"],
                       both_pd=counts["both_targets_detected_frames"] / counts["frames"],
                       secondary_lock_rate=counts["any_secondary_lock_frames"] / counts["frames"])
        for target, hits in (("main", "main_detected_frames"), ("weak", "weak_selected_frames")):
            for axis in ("range_rmse_m", "velocity_rmse_m_s"):
                key = f"{target}_cond_{axis}"
                sse = sum(row[key]**2 * row[hits] for row in rows if row[hits])
                summary[key] = np.sqrt(sse / counts[hits]) if counts[hits] else np.nan
        summaries.append(summary)
    return summaries


def plot_sweep(metrics, summaries):
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.2), layout="constrained")
    fig.suptitle("Shared-frame OFDM ISAC · weak-target relative velocity")
    speed = [row["delta_velocity_m_s"] for row in summaries]
    panels = (
        (axes[0, 0], (("main_pd", "Main target"),), "Main target detection (%)", 100),
        (axes[0, 1], (("weak_pd", "Weak target"), ("both_pd", "Both targets")), "Detection (%)", 100),
        (axes[0, 2], (("secondary_lock_rate", "Secondary-location lock"),), "Secondary-location lock (%)", 100),
        (axes[1, 0], (("main_cond_range_rmse_m", "Main target"), ("weak_cond_range_rmse_m", "Weak target")),
         "Conditional range RMSE (m)", 1),
        (axes[1, 1], (("main_cond_velocity_rmse_m_s", "Main target"), ("weak_cond_velocity_rmse_m_s", "Weak target")),
         "Conditional velocity RMSE (m/s)", 1),
    )
    for ax, traces, ylabel, scale in panels:
        for key, label in traces:
            ax.plot(speed, [scale * row[key] for row in summaries], "o-", label=label)
        if len(traces) > 1:
            ax.legend(fontsize=8)
        ax.axvline(0, color="0.45", linestyle=":", linewidth=1)
        ax.set(xlabel="Weak minus main speed (m/s)", ylabel=ylabel)
        ax.grid(alpha=0.25)
    ax = axes[1, 2]
    primary_speeds = sorted({row["velocity_m_s"] for row in metrics})
    heat = np.reshape([100 * row["weak_pd"] for row in metrics], (len(primary_speeds), len(OFFSET_BINS)))
    colors = ax.imshow(heat, aspect="auto", origin="lower", interpolation="nearest", vmin=0)
    ax.set(xticks=range(len(speed)), xticklabels=[f"{value:.1f}" for value in speed],
           yticks=np.arange(0, len(primary_speeds), 3),
           yticklabels=[f"{value:.1f}" for value in primary_speeds[::3]],
           xlabel="Weak minus main speed (m/s)", ylabel="Main speed (m/s)", title="Weak target detection")
    fig.colorbar(colors, ax=ax, label="Detection (%)")
    fig.savefig(OUTPUT_DIR / "isac_relative_velocity_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    validate_detector()
    n, m = mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"]
    bits = rng(mvp, DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
    tx_grid = mvp["qpsk_map"](bits)
    speeds = sorted([25.0] + [index * mvp["DELTA_V_M_S"] for index in SPEED_BINS])
    with (OUTPUT_DIR / "isac_multi_target_metrics.csv").open(encoding="utf-8", newline="") as source:
        baseline = {float(row["velocity_m_s"]): row for row in csv.DictReader(source) if row["model"] == "two_targets"}
    assert speeds == sorted(baseline)
    rows = []
    for speed in speeds:
        measured = measure_speed(mvp, tx_grid, speed)
        verify_zero(measured[OFFSET_BINS.index(0)], baseline[speed])
        rows.extend(measured)
        print(f"{speed:+8.3f} m/s | weak detections by offset: "
              + " ".join(str(row["weak_selected_frames"]) if row["weak_cell_in_cfar"] else "edge"
                         for row in measured), flush=True)
    summaries = summarize(rows)
    for name, table in (("isac_relative_velocity_metrics.csv", rows), ("isac_relative_velocity_summary.csv", summaries)):
        with (OUTPUT_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=table[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)
    plot_sweep(rows, summaries)


if __name__ == "__main__":
    main()
