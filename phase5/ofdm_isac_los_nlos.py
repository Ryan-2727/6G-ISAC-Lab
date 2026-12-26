"""Pair the accepted LOS scene with selective weak-target direct-path blockage."""

import csv

import numpy as np

from ofdm_isac_high_mobility import (
    DATA_KEY, OUTPUT_DIR, SENSING_KEY, SENSING_SNR_DB, SPEED_BINS, load_mvp, create_mvp_model, mean_power, plt, rng,
)
from ofdm_isac_multi_target import (
    MAIN, MAIN_SECONDARY, N_CANDIDATES, WEAK, WEAK_POWER_DB, WEAK_SECONDARY, conditional_errors,
)
from ofdm_isac_relative_velocity import ECHO_LABELS, PATH_NAMES, build_scenarios, detect, rd_spectrum
from ofdm_isac_two_path import SECONDARY_TAP, match_frame_power, path_grids


STATES = ("los", "weak_direct_blocked")


def blockage_cases(mvp, tx_grid, velocity):
    _, main_paths = path_grids(mvp, tx_grid, velocity)
    main_grid, main_scale = match_frame_power(*main_paths, SECONDARY_TAP)
    main_rd = rd_spectrum(main_grid, tx_grid)
    main_direct_rd = rd_spectrum(main_paths[0], tx_grid) * main_scale / np.sqrt(1 + abs(SECONDARY_TAP)**2)
    base_cases = build_scenarios(mvp, tx_grid, velocity)
    common = all(meta["weak_cell_in_cfar"] and meta["weak_secondary_cell_in_cfar"] for meta, *_ in base_cases)
    cases = []
    for metadata, truth, cells, los, los_direct in base_cases:
        # Recover the LOS component gain and remove just the weak direct term.
        gain = 10**(metadata["main_component_change_db"] / 20)
        main = gain * main_rd
        main_direct = gain * main_direct_rd
        weak_direct = los_direct - main_direct
        blocked = los - weak_direct
        los_weak, blocked_weak = los - main, blocked - main
        weak_ratio = [10 * np.log10(mean_power(grid) / mean_power(main)) for grid in (los_weak, blocked_weak)]
        np.testing.assert_allclose(weak_ratio[0], WEAK_POWER_DB, atol=1e-12, rtol=0)
        np.testing.assert_allclose(mean_power(los), metadata["total_clean_grid_power"], atol=1e-12, rtol=0)
        info = dict(metadata, common_speed_in_cfar=common,
                    scene_power_change_db=10 * np.log10(mean_power(blocked) / mean_power(los)),
                    weak_power_change_db=weak_ratio[1] - weak_ratio[0])
        cases.append((info, truth, cells, (los, blocked), (los_direct, main_direct), weak_ratio))
    return cases


def measure_speed(mvp, tx_grid, velocity):
    cases = blockage_cases(mvp, tx_grid, velocity)
    trials = mvp["N_TRIALS"]
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    shape = (len(cases), len(STATES), trials, N_CANDIDATES)
    labels = np.full(shape, -1, dtype=int)
    estimates = np.full((*shape, 2), np.nan)
    nearest = np.empty((*shape[:-1], len(PATH_NAMES)), dtype=bool)
    dependent = np.zeros(shape[:-1], dtype=int)
    generator = rng(mvp, SENSING_KEY)
    noise_variance = abs(mvp["ALPHA"])**2 * 10**(-SENSING_SNR_DB / 10)
    for trial in range(trials):
        noise = rd_spectrum(np.sqrt(noise_variance) * mvp["complex_noise"](generator, tx_grid.shape), tx_grid)
        for idx, (_, truth, cells, scenes, direct_scenes, _) in enumerate(cases):
            for state, (clean, direct_only) in enumerate(zip(scenes, direct_scenes)):
                flags, points, hits = detect(mvp, abs(clean + noise)**2, truth, widths)
                nearest[idx, state, trial] = flags[tuple(cells.T)]
                for rank, (point, hit) in enumerate(zip(points, hits)):
                    estimates[idx, state, trial, rank] = point
                    labels[idx, state, trial, rank] = hit
                echoes = [hit for hit in hits if hit in ECHO_LABELS]
                if echoes:
                    _, _, retained = detect(mvp, abs(direct_only + noise)**2, truth, widths)
                    dependent[idx, state, trial] = sum(hit not in retained for hit in echoes)

    main = (labels == MAIN).any(axis=-1)
    weak = (labels == WEAK).any(axis=-1)
    reflected = np.isin(labels, ECHO_LABELS)
    lock = reflected.any(axis=-1)
    weak_echo = (labels == WEAK_SECONDARY).any(axis=-1)
    rows = []
    for idx, (metadata, truth, cells, spectra, _, weak_ratios) in enumerate(cases):
        for state, name in enumerate(STATES):
            tags, points = labels[idx, state], estimates[idx, state]
            main_r, main_v = conditional_errors(tags, points, MAIN, truth[MAIN])
            weak_r, weak_v = conditional_errors(tags, points, WEAK, truth[WEAK])
            reflected_r, reflected_v = conditional_errors(tags, points, WEAK_SECONDARY, truth[WEAK])
            clean = spectra[state]
            power = mean_power(clean)
            row = dict(metadata)
            row.update(
                scenario=name, total_clean_grid_power=power, los_reference_grid_power=metadata["total_clean_grid_power"],
                clean_power_minus_reference=power - metadata["total_clean_grid_power"],
                realized_frame_snr_db=10 * np.log10(power / noise_variance),
                received_weak_to_main_power_db=weak_ratios[state],
                main_detected_frames=main[idx, state].sum(), weak_selected_frames=weak[idx, state].sum(),
                main_pd=main[idx, state].mean(),
                weak_pd=weak[idx, state].mean() if metadata["weak_cell_in_cfar"] else np.nan,
                both_targets_detected_frames=(main[idx, state] & weak[idx, state]).sum(),
                main_nearest_detections=nearest[idx, state, :, MAIN].sum(),
                weak_nearest_detections=nearest[idx, state, :, WEAK].sum(),
                main_secondary_nearest_detections=nearest[idx, state, :, MAIN_SECONDARY].sum(),
                weak_secondary_nearest_detections=nearest[idx, state, :, WEAK_SECONDARY].sum(),
                main_cond_range_rmse_m=main_r, main_cond_velocity_rmse_m_s=main_v,
                weak_cond_range_rmse_m=weak_r, weak_cond_velocity_rmse_m_s=weak_v,
                weak_secondary_vs_target_range_rmse_m=reflected_r,
                weak_secondary_vs_target_velocity_rmse_m_s=reflected_v,
                any_secondary_lock_frames=lock[idx, state].sum(),
                any_secondary_lock_candidates=reflected[idx, state].sum(),
                main_secondary_selected_frames=(tags == MAIN_SECONDARY).any(axis=-1).sum(),
                weak_secondary_selected_frames=weak_echo[idx, state].sum(),
                echo_dependent_lock_frames=np.count_nonzero(dependent[idx, state]),
                echo_dependent_lock_candidates=dependent[idx, state].sum(),
                clean_main_nearest_power=abs(clean[tuple(cells[MAIN])])**2,
                clean_weak_nearest_power=abs(clean[tuple(cells[WEAK])])**2,
            )
            for path, events in (("main", main), ("weak", weak), ("lock", lock), ("weak_secondary", weak_echo)):
                row[f"{path}_los_only_frames"] = (events[idx, 0] & ~events[idx, 1]).sum()
                row[f"{path}_blocked_only_frames"] = (events[idx, 1] & ~events[idx, 0]).sum()
            rows.append(row)
    return rows


def verify_los(row, baseline):
    fields = (
        "total_clean_grid_power", "main_detected_frames", "weak_selected_frames", "both_targets_detected_frames",
        "main_nearest_detections", "weak_nearest_detections", "main_secondary_nearest_detections",
        "weak_secondary_nearest_detections", "main_cond_range_rmse_m", "main_cond_velocity_rmse_m_s",
        "weak_cond_range_rmse_m", "weak_cond_velocity_rmse_m_s", "any_secondary_lock_frames",
        "any_secondary_lock_candidates", "main_secondary_selected_frames", "weak_secondary_selected_frames",
        "echo_dependent_lock_frames", "echo_dependent_lock_candidates", "clean_main_nearest_power",
        "clean_weak_nearest_power",
    )
    for key in fields:
        np.testing.assert_allclose(row[key], float(baseline[key]), atol=1e-12, rtol=1e-12, err_msg=key)
    for key in ("weak_cell_in_cfar", "weak_secondary_cell_in_cfar", "common_speed_in_cfar"):
        assert str(row[key]) == baseline[key], key


def summarize(metrics):
    common = [row for row in metrics if row["common_speed_in_cfar"]]
    offsets = sorted({row["delta_velocity_bins"] for row in common})
    summaries = []
    for offset in (None, *offsets):
        for state in STATES:
            rows = [row for row in common if row["scenario"] == state
                    and (offset is None or row["delta_velocity_bins"] == offset)]
            count_names = (
                "frames", "main_detected_frames", "weak_selected_frames", "both_targets_detected_frames",
                "any_secondary_lock_frames", "echo_dependent_lock_frames",
                "main_secondary_selected_frames", "weak_secondary_selected_frames",
                *(f"{path}_{condition}_only_frames" for path in ("main", "weak", "lock", "weak_secondary")
                  for condition in ("los", "blocked")),
            )
            totals = {key: sum(row[key] for row in rows) for key in count_names}
            frames = totals["frames"]
            summary = dict(scenario=state, scope="all_offsets" if offset is None else "offset",
                           delta_velocity_bins=offset, delta_velocity_m_s=rows[0]["delta_velocity_m_s"] if offset is not None else None,
                           combinations=len(rows), **totals, main_pd=totals["main_detected_frames"] / frames,
                           weak_pd=totals["weak_selected_frames"] / frames,
                           joint_pd=totals["both_targets_detected_frames"] / frames,
                           secondary_lock_rate=totals["any_secondary_lock_frames"] / frames,
                           weak_secondary_selection_rate=totals["weak_secondary_selected_frames"] / frames)
            for prefix, count in (("main_cond", "main_detected_frames"), ("weak_cond", "weak_selected_frames"),
                                  ("weak_secondary_vs_target", "weak_secondary_selected_frames")):
                for axis in ("range_rmse_m", "velocity_rmse_m_s"):
                    key = f"{prefix}_{axis}"
                    sum_squared = sum(row[key]**2 * row[count] for row in rows if row[count])
                    summary[key] = np.sqrt(sum_squared / totals[count]) if totals[count] else np.nan
            summaries.append(summary)
    return summaries


def plot_comparison(summary):
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.8), sharex=True, layout="constrained")
    fig.suptitle("Shared-frame OFDM ISAC · weak direct-path blockage")
    panels = (("main_pd", "Main target detection (%)", 100), ("weak_pd", "Weak target detection (%)", 100),
              ("secondary_lock_rate", "Secondary-location lock (%)", 100),
              ("main_cond_range_rmse_m", "Main target range RMSE (m)", 1),
              ("main_cond_velocity_rmse_m_s", "Main target velocity RMSE (m/s)", 1),
              ("weak_secondary_selection_rate", "Weak secondary selected (%)", 100))
    for state, legend, style in zip(STATES, ("LOS", "Weak direct blocked"), ("s--", "o-")):
        rows = [row for row in summary if row["scenario"] == state and row["scope"] == "offset"]
        speed = [row["delta_velocity_m_s"] for row in rows]
        for ax, (key, label, scale) in zip(axes.flat, panels):
            ax.plot(speed, [scale * row[key] for row in rows], style, label=legend, markersize=4)
            ax.set_ylabel(label)
            ax.grid(alpha=0.25)
    axes[0, 0].legend(fontsize=8)
    for ax in axes[-1]:
        ax.set_xlabel("Weak minus main speed (m/s)")
    fig.savefig(OUTPUT_DIR / "isac_los_nlos_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    n, m = mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"]
    bits = rng(mvp, DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
    tx_grid = mvp["qpsk_map"](bits)
    speeds = sorted([25.0] + [index * mvp["DELTA_V_M_S"] for index in SPEED_BINS])
    with (OUTPUT_DIR / "isac_relative_velocity_metrics.csv").open(encoding="utf-8", newline="") as source:
        baseline = {(float(row["velocity_m_s"]), float(row["delta_velocity_bins"])): row for row in csv.DictReader(source)}
    metrics = []
    for speed in speeds:
        rows = measure_speed(mvp, tx_grid, speed)
        for row in rows[::2]:
            verify_los(row, baseline[speed, row["delta_velocity_bins"]])
        metrics.extend(rows)
        print(f"{speed:+8.3f} m/s | weak LOS→blocked by offset: "
              + " ".join(f"{a['weak_selected_frames']}→{b['weak_selected_frames']}" if a["weak_cell_in_cfar"] else "edge"
                         for a, b in zip(rows[::2], rows[1::2])), flush=True)
    assert len(metrics) == 2 * len(baseline)
    summary = summarize(metrics)
    for name, table in (("isac_los_nlos_metrics.csv", metrics), ("isac_los_nlos_summary.csv", summary)):
        with (OUTPUT_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=table[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)
    plot_comparison(summary)


if __name__ == "__main__":
    main()
