"""Compare time-varying weak-path blockage and stationary clutter on the shared frame."""

import csv

import numpy as np

from ofdm_isac_high_mobility import (
    DATA_KEY, NOISE_ONLY_KEY, OUTPUT_DIR, PHASE4_DIR, SENSING_KEY, SENSING_SNR_DB,
    load_mvp, create_mvp_model, mean_power, plt, rng,
)
from ofdm_isac_los_nlos import blockage_cases
from ofdm_isac_multi_target import MAIN, N_CANDIDATES, UNASSOCIATED, WEAK, WEAK_SECONDARY, associate, conditional_errors
from ofdm_isac_relative_velocity import ECHO_LABELS, detect, rd_spectrum


SPEED_POINTS = (-120, 0, "off_grid", 50, 100)
OFFSETS = (0, 6)
BLOCKAGE = ("clear", "constant_partial", "transient", "fully_blocked")
CLUTTER_DB = (None, -10, 3)
CLUTTER_BINS = (36, 39, 43)
CLUTTER_FRACTIONS = (0.60, 0.30, 0.10)
CLUTTER_PHASES = (0.20, -0.80, 1.10)
CLUTTER_LABEL = UNASSOCIATED + 1


def static_clutter(mvp, tx_grid, tx_frame):
    n, m = tx_grid.shape
    coefficients = np.sqrt(CLUTTER_FRACTIONS) * np.exp(1j * np.array(CLUTTER_PHASES))
    response = np.exp(-2j * np.pi * np.outer(np.arange(n), CLUTTER_BINS) / n) @ coefficients
    grid = response[:, None] * tx_grid
    # Verify that the frequency-domain delays equal serialized CP-protected shifts.
    stream = tx_frame.ravel(order="F")
    wave = np.zeros_like(stream)
    for delay, coefficient in zip(CLUTTER_BINS, coefficients):
        assert delay <= mvp["CP_SAMPLES"]
        wave[delay:] += coefficient * stream[:-delay]
    received = mvp["ofdm_receive"](wave.reshape(tx_frame.shape, order="F"))
    np.testing.assert_allclose(received, grid, atol=mvp["ATOL"], rtol=0)
    spectrum = rd_spectrum(grid, tx_grid)
    expected = np.zeros_like(spectrum)
    expected[list(CLUTTER_BINS), m // 2] = np.sqrt(n * m) * coefficients
    np.testing.assert_allclose(spectrum, expected, atol=1e-9, rtol=0)
    np.testing.assert_allclose(mean_power(spectrum), 1, atol=mvp["ATOL"], rtol=0)
    return spectrum


def blocked_spectra(mvp, tx_grid, los, blocked):
    n, m = tx_grid.shape
    time = np.arange(n)[:, None] / mvp["SAMPLE_RATE_HZ"] + np.arange(m) * mvp["T_SYM_S"]
    ramp = np.clip((abs(time / time[-1, -1] - 0.5) - 0.125) / 0.125, 0, 1)
    envelope = 0.5 - 0.5 * np.cos(np.pi * ramp)
    assert envelope[0, 0] == envelope[-1, -1] == 1 and envelope[n // 2, m // 2] == 0

    direct = los - blocked
    slow = np.fft.ifft(np.fft.ifftshift(direct, axes=1), axis=1, norm="ortho")
    direct_grid = np.fft.fft(slow, axis=0, norm="ortho") * tx_grid
    samples = np.fft.ifft(direct_grid, axis=0, norm="ortho")
    np.testing.assert_allclose(rd_spectrum(np.fft.fft(samples, axis=0, norm="ortho"), tx_grid),
                               direct, atol=mvp["ATOL"], rtol=1e-12)
    tapered = rd_spectrum(np.fft.fft(envelope * samples, axis=0, norm="ortho"), tx_grid)
    fraction = mean_power(tapered) / mean_power(direct)
    partial = direct * np.sqrt(fraction)
    np.testing.assert_allclose(mean_power(tapered), mean_power(partial), atol=mvp["ATOL"], rtol=0)
    assert 0 < fraction < 1
    return (direct, partial, tapered, np.zeros_like(direct)), (1.0, fraction, fraction, 0.0)


def measure_case(mvp, tx_grid, case, clutter, noise_trials):
    metadata, truth, cells, (los, blocked), (_, main_direct), _ = case
    direct_terms, fractions = blocked_spectra(mvp, tx_grid, los, blocked)
    assert metadata["weak_cell_in_cfar"] and metadata["weak_secondary_cell_in_cfar"]
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    ground = {(mvp["RANGE_M"][r], 0.0) for r in CLUTTER_BINS}
    assert all(associate(point, truth, widths) == UNASSOCIATED for point in ground)
    shape = (len(BLOCKAGE), len(CLUTTER_DB), len(noise_trials), N_CANDIDATES)
    labels = np.full(shape, -1, dtype=int)
    estimates = np.full((*shape, 2), np.nan)
    nearest = np.zeros((*shape[:-1], 2), dtype=bool)
    echo_confirmed = np.zeros(shape[:-1], dtype=bool)
    clutter_confirmed = np.zeros(shape[:-1], dtype=bool)
    clutter_terms = [np.zeros_like(clutter) if db is None else clutter * np.sqrt(mean_power(los) * 10**(db / 10))
                     for db in CLUTTER_DB]
    for b, direct in enumerate(direct_terms):
        # Use the accepted limits directly, and insert only the changed weak path for the intermediate states.
        target = los if b == 0 else blocked + direct
        for trial, noise in enumerate(noise_trials):
            for j, clutter_term in enumerate(clutter_terms):
                flags, points, hits = detect(mvp, abs(target + clutter_term + noise)**2, truth, widths)
                nearest[b, j, trial] = flags[tuple(cells[:2].T)]
                for rank, (point, hit) in enumerate(zip(points, hits)):
                    estimates[b, j, trial, rank] = point
                    labels[b, j, trial, rank] = CLUTTER_LABEL if point in ground else hit
                echoes = [hit for hit in hits if hit in ECHO_LABELS]
                if echoes:
                    _, _, retained = detect(mvp, abs(main_direct + direct + clutter_term + noise)**2, truth, widths)
                    echo_confirmed[b, j, trial] = any(hit not in retained for hit in echoes)
                if j:
                    ground_hits = {point for point in points if point in ground}
                    control = {tuple(point) for point in estimates[b, 0, trial] if np.all(np.isfinite(point))}
                    clutter_confirmed[b, j, trial] = bool(ground_hits - control)

    main = (labels == MAIN).any(axis=-1)
    weak = (labels == WEAK).any(axis=-1)
    echo = np.isin(labels, ECHO_LABELS).any(axis=-1)
    clutter_hit = (labels == CLUTTER_LABEL).any(axis=-1)
    rows = []
    weak_bin = tuple(cells[WEAK])
    for b, mode in enumerate(BLOCKAGE):
        target = los if b == 0 else blocked + direct_terms[b]
        for j, clutter_db in enumerate(CLUTTER_DB):
            main_r, main_v = conditional_errors(labels[b, j], estimates[b, j], MAIN, truth[MAIN])
            weak_r, weak_v = conditional_errors(labels[b, j], estimates[b, j], WEAK, truth[WEAK])
            rows.append(dict(
                primary_speed_m_s=metadata["velocity_m_s"], delta_velocity_bins=metadata["delta_velocity_bins"],
                delta_velocity_m_s=metadata["delta_velocity_m_s"], weak_speed_m_s=metadata["weak_velocity_m_s"],
                weak_range_mid_m=truth[WEAK, 0], blockage=mode, clutter_db=clutter_db, frames=len(noise_trials),
                direct_energy_fraction=fractions[b], direct_nearest_power=abs(direct_terms[b][weak_bin])**2,
                target_clean_power=mean_power(target), clutter_clean_power=mean_power(clutter_terms[j]),
                main_detected_frames=main[b, j].sum(), weak_detected_frames=weak[b, j].sum(),
                both_detected_frames=(main[b, j] & weak[b, j]).sum(),
                main_nearest_frames=nearest[b, j, :, MAIN].sum(), weak_nearest_frames=nearest[b, j, :, WEAK].sum(),
                main_range_rmse_m=main_r, main_velocity_rmse_m_s=main_v, weak_range_rmse_m=weak_r, weak_velocity_rmse_m_s=weak_v,
                secondary_lock_frames=echo[b, j].sum(), secondary_confirmed_frames=echo_confirmed[b, j].sum(),
                weak_secondary_selected_frames=(labels[b, j] == WEAK_SECONDARY).any(axis=-1).sum(),
                clutter_lock_frames=clutter_hit[b, j].sum(), clutter_confirmed_frames=clutter_confirmed[b, j].sum(),
                main_clear_only_frames=(main[0, 0] & ~main[b, j]).sum(),
                main_condition_only_frames=(main[b, j] & ~main[0, 0]).sum(),
                weak_clear_only_frames=(weak[0, 0] & ~weak[b, j]).sum(),
                weak_condition_only_frames=(weak[b, j] & ~weak[0, 0]).sum(),
            ))
    return rows


def verify_limits(rows, archived):
    names = dict(main_detected_frames="main_detected_frames", weak_detected_frames="weak_selected_frames",
                 both_detected_frames="both_targets_detected_frames", main_nearest_frames="main_nearest_detections",
                 weak_nearest_frames="weak_nearest_detections", main_range_rmse_m="main_cond_range_rmse_m",
                 main_velocity_rmse_m_s="main_cond_velocity_rmse_m_s", weak_range_rmse_m="weak_cond_range_rmse_m",
                 weak_velocity_rmse_m_s="weak_cond_velocity_rmse_m_s", secondary_lock_frames="any_secondary_lock_frames",
                 secondary_confirmed_frames="echo_dependent_lock_frames",
                 weak_secondary_selected_frames="weak_secondary_selected_frames", target_clean_power="total_clean_grid_power")
    for mode, condition in (("clear", "los"), ("fully_blocked", "weak_direct_blocked")):
        row, = (row for row in rows if row["blockage"] == mode and row["clutter_db"] is None)
        reference = archived[row["primary_speed_m_s"], row["delta_velocity_bins"], condition]
        for key, old in names.items():
            np.testing.assert_allclose(row[key], float(reference[old]), atol=1e-12, rtol=1e-12, err_msg=key)


def summarize(rows):
    results = []
    for mode in BLOCKAGE:
        for db in CLUTTER_DB:
            points = [row for row in rows if row["blockage"] == mode and row["clutter_db"] == db]
            names = ("frames", "main_detected_frames", "weak_detected_frames", "both_detected_frames",
                     "main_nearest_frames", "weak_nearest_frames", "clutter_lock_frames", "clutter_confirmed_frames",
                     "secondary_lock_frames", "secondary_confirmed_frames",
                     "main_clear_only_frames", "main_condition_only_frames",
                     "weak_clear_only_frames", "weak_condition_only_frames")
            summary = dict(blockage=mode, clutter_db=db, combinations=len(points),
                           **{key: sum(row[key] for row in points) for key in names})
            for label in ("main", "weak"):
                key = f"{label}_detected_frames"
                summary[f"{label}_pd"] = summary[key] / summary["frames"]
                for axis in ("range_rmse_m", "velocity_rmse_m_s"):
                    column = f"{label}_{axis}"
                    sse = sum(row[key] * row[column]**2 for row in points if row[key])
                    summary[column] = np.sqrt(sse / summary[key]) if summary[key] else np.nan
            results.append(summary)
    return results


def plot_summary(summary):
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
    metrics = (("main_pd", "Main target detection (%)"), ("weak_pd", "Weak target detection (%)"),
               ("secondary_lock_frames", "Secondary-path lock frames"), ("clutter_lock_frames", "Clutter lock frames"))
    x = np.arange(len(BLOCKAGE))
    for j, db in enumerate(CLUTTER_DB):
        points = [row for row in summary if row["clutter_db"] == db]
        legend = "No clutter" if db is None else f"Clutter {db:+d} dB"
        for ax, (key, title) in zip(axes.flat, metrics):
            scale = 100 if key.endswith("_pd") else 1
            ax.bar(x+(j-1)*0.25, [scale*row[key] for row in points], 0.24, label=legend)
            ax.set(xticks=x, xticklabels=("Clear", "Constant partial", "Transient", "Fully blocked"), ylabel=title)
            ax.grid(axis="y", alpha=0.2)
    axes[0, 0].legend(fontsize=8)
    fig.savefig(OUTPUT_DIR / "isac_blockage_clutter_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    n, m = mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"]
    bits = rng(mvp, DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
    tx_grid = mvp["qpsk_map"](bits)
    clutter = static_clutter(mvp, tx_grid, mvp["ofdm_transmit"](tx_grid))
    with (OUTPUT_DIR / "isac_los_nlos_metrics.csv").open(encoding="utf-8", newline="") as source:
        archived = {(float(row["velocity_m_s"]), float(row["delta_velocity_bins"]), row["scenario"]): row
                    for row in csv.DictReader(source)}
    noise_std = np.sqrt(abs(mvp["ALPHA"])**2 * 10**(-SENSING_SNR_DB / 10))
    generator = rng(mvp, SENSING_KEY)
    noise_trials = [rd_spectrum(noise_std * mvp["complex_noise"](generator, tx_grid.shape), tx_grid)
                    for _ in range(mvp["N_TRIALS"])]
    with (PHASE4_DIR / "isac_noise_only_cfar.csv").open(encoding="utf-8", newline="") as source:
        noise_reference, = csv.DictReader(source)
    generator = rng(mvp, NOISE_ONLY_KEY)
    false_alarms = sum(mvp["cfar_detections"](abs(rd_spectrum(
        np.sqrt(float(noise_reference["sensing_noise_var"])) * mvp["complex_noise"](generator, tx_grid.shape),
        tx_grid))**2).sum() for _ in range(mvp["N_TRIALS"]))
    assert false_alarms == int(noise_reference["false_alarms"])
    metrics = []
    for speed_bin in SPEED_POINTS:
        velocity = 25.0 if speed_bin == "off_grid" else speed_bin * mvp["DELTA_V_M_S"]
        for case in blockage_cases(mvp, tx_grid, velocity):
            if case[0]["delta_velocity_bins"] in OFFSETS:
                rows = measure_case(mvp, tx_grid, case, clutter, noise_trials)
                verify_limits(rows, archived)
                metrics.extend(rows)
                print(f"{velocity:+8.3f} m/s, offset {case[0]['delta_velocity_bins']:+g} bins | "
                      f"weak detections: {[row['weak_detected_frames'] for row in rows]}", flush=True)
    summary = summarize(metrics)
    for name, rows in (("isac_blockage_clutter_metrics.csv", metrics), ("isac_blockage_clutter_summary.csv", summary)):
        with (OUTPUT_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_summary(summary)


if __name__ == "__main__":
    main()
