"""Compare one and two moving paths at matched frame power and shared noise."""

import csv

import numpy as np
from scipy.special import ndtr
from scipy.stats import binomtest

from ofdm_isac_high_mobility import (
    COMM_KEY, COMM_SNR_DB, DATA_KEY, OUTPUT_DIR, SENSING_KEY, SENSING_SNR_DB, SPEED_BINS,
    TARGET_RANGE_M, load_mvp, create_mvp_model, mean_power, plt, rng,
)
from ofdm_isac_range_walk import moving_grid, verify_fixed_result


SECONDARY_DELAY_SAMPLES = 3
SECONDARY_TAP = 0.35 + 0.20j
MODELS = ("single_path", "two_path")


def path_grids(mvp, tx_grid, velocity):
    excess_delay = SECONDARY_DELAY_SAMPLES / mvp["SAMPLE_RATE_HZ"]
    sensing_delay = 2 * TARGET_RANGE_M / mvp["C_M_S"]
    time = mvp["T_SYM_S"] * np.arange(tx_grid.shape[1])
    # moving_grid for communication removes each path's own symbol-start phase.
    # Restore the secondary's phase relative to the primary receiver reference.
    relative_phase = np.exp(-4j * np.pi * velocity * time / mvp["WAVELENGTH_M"])
    primary_comm = moving_grid(mvp, tx_grid, 0, velocity, path_factor=1)
    secondary_comm = moving_grid(mvp, tx_grid, excess_delay, -velocity, path_factor=1) * relative_phase
    primary_sensing = mvp["ALPHA"] * moving_grid(mvp, tx_grid, sensing_delay, velocity, path_factor=2)
    secondary_sensing = mvp["ALPHA"] * moving_grid(mvp, tx_grid, sensing_delay + excess_delay,
                                                   -velocity, path_factor=2)
    return (primary_comm, secondary_comm), (primary_sensing, secondary_sensing)


def match_frame_power(primary, secondary, tap):
    combined = (primary + tap * secondary) / np.sqrt(1 + abs(tap)**2)
    scale = np.sqrt(mean_power(primary) / mean_power(combined))
    return scale * combined, scale


def validate_paths(mvp, tx_grid):
    n = tx_grid.shape[0]
    k = np.arange(n)
    response = 1 + SECONDARY_TAP * np.exp(-2j * np.pi * k * SECONDARY_DELAY_SAMPLES / n)
    delay = 2 * TARGET_RANGE_M / mvp["C_M_S"]
    sensing_phase = mvp["ALPHA"] * np.exp(-2j * np.pi * k * mvp["DELTA_F_HZ"] * delay)
    stationary = path_grids(mvp, tx_grid, 0)
    for (primary, secondary), input_grid in zip(stationary, (tx_grid, sensing_phase[:, None] * tx_grid)):
        np.testing.assert_allclose(primary + SECONDARY_TAP * secondary, response[:, None] * input_grid,
                                   atol=mvp["ATOL"], rtol=0)

    # With a single tone, independently check retarded envelope and carrier phase for each path.
    tone = np.zeros_like(tx_grid[:, :3])
    tone_bin = n - 3
    tone[tone_bin] = 1
    local = np.arange(n)[:, None] / mvp["SAMPLE_RATE_HZ"]
    start = mvp["T_SYM_S"] * np.arange(tone.shape[1])
    time = start + local
    tone_hz = tone_bin * mvp["DELTA_F_HZ"]
    for velocity in (-200.0, 200.0):
        paths = path_grids(mvp, tone, velocity)
        for factor, pair in enumerate(paths, start=1):
            doppler = factor * velocity / mvp["WAVELENGTH_M"]
            carrier_correction = doppler * start if factor == 1 else 0
            initial_delay = delay if factor == 2 else 0
            alpha = mvp["ALPHA"] if factor == 2 else 1
            for index, grid in enumerate(pair):
                sign = 1 - 2 * index
                tau = initial_delay + index * SECONDARY_DELAY_SAMPLES / mvp["SAMPLE_RATE_HZ"]
                tau = tau - sign * factor * velocity / mvp["C_M_S"] * time
                cycles = tone_hz * (local - tau) + sign * doppler * time - carrier_correction
                expected = alpha * np.exp(2j * np.pi * cycles) / np.sqrt(n)
                np.testing.assert_allclose(np.fft.ifft(grid, axis=0, norm="ortho"), expected,
                                           atol=mvp["ATOL"], rtol=0)
            np.testing.assert_array_equal(match_frame_power(*pair, 0)[0], pair[0])


def verify_awgn_counts(clean_grid, tx_bits, noise_std, trials, bits, symbols):
    axes = np.stack((clean_grid.real, clean_grid.imag), axis=-1)
    signed_margin = axes * (1 - 2 * tx_bits)
    bit_p = ndtr(-np.sqrt(2) * signed_margin / noise_std)
    symbol_p = 1 - np.prod(1 - bit_p, axis=-1)
    expected_rates = []
    standardized_errors = []
    for probabilities, count in ((bit_p, bits), (symbol_p, symbols)):
        expected = trials * probabilities.sum()
        std = np.sqrt(trials * (probabilities * (1 - probabilities)).sum())
        standardized = (count - expected) / std
        assert abs(standardized) <= 5
        expected_rates.append(probabilities.mean())
        standardized_errors.append(standardized)
    return (*expected_rates, *standardized_errors)


def compare_speed(mvp, tx_bits, tx_grid, tx_frame, velocity):
    n, m = tx_grid.shape
    trials = mvp["N_TRIALS"]
    midpoint_time = ((m - 1) * mvp["T_SYM_S"] + (n - 1) / mvp["SAMPLE_RATE_HZ"]) / 2
    primary_range = TARGET_RANGE_M - velocity * midpoint_time
    secondary_range = TARGET_RANGE_M + SECONDARY_DELAY_SAMPLES * mvp["DELTA_R_M"] + velocity * midpoint_time
    range_axis, velocity_axis = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    start_r, main_r, echo_r = (int(np.argmin(abs(range_axis - r)))
                              for r in (TARGET_RANGE_M, primary_range, secondary_range))
    main_v, echo_v = (int(np.argmin(abs(velocity_axis - v))) for v in (velocity, -velocity))
    cells = np.array(((start_r, main_v), (main_r, main_v), (echo_r, echo_v)))
    trim = mvp["TRAIN_HALF_WIDTH"]
    assert np.all((cells >= trim) & (cells < np.array(tx_grid.shape) - trim))
    assert (main_r, main_v) != (echo_r, echo_v)

    comm_paths, sensing_paths = path_grids(mvp, tx_grid, velocity)
    sum_comm, comm_scale = match_frame_power(*comm_paths, SECONDARY_TAP)
    sum_sensing, sensing_scale = match_frame_power(*sensing_paths, SECONDARY_TAP)
    comm, sensing = (comm_paths[0], sum_comm), (sensing_paths[0], sum_sensing)
    for pair in (comm, sensing):
        np.testing.assert_allclose(mean_power(pair[0]), mean_power(pair[1]), atol=mvp["ATOL"], rtol=0)
    rd_power, peak_index = mvp["range_doppler_power"], mvp["peak_index"]
    clean_power = [rd_power(grid, tx_grid) for grid in sensing]
    clean_unshared = rd_power(sensing_paths[1], tx_grid)
    assert peak_index(clean_unshared) == (echo_r, echo_v)

    comm_rng, sensing_rng = rng(mvp, COMM_KEY), rng(mvp, SENSING_KEY)
    comm_std = np.sqrt(10**(-COMM_SNR_DB / 10))
    sensing_std = np.sqrt(abs(mvp["ALPHA"])**2 * 10**(-SENSING_SNR_DB / 10))
    bit_errors, symbol_errors = np.zeros((2, 2), dtype=np.int64)
    evm_sq = np.zeros(2)
    estimates = np.empty((trials, 2, 2), dtype=int)
    detected = np.empty((trials, 2, len(cells)), dtype=bool)
    for trial in range(trials):
        comm_noise = mvp["ofdm_receive"](comm_std * mvp["complex_noise"](comm_rng, tx_frame.shape))
        sensing_noise = sensing_std * mvp["complex_noise"](sensing_rng, tx_grid.shape)
        for idx, (comm_grid, sensing_grid) in enumerate(zip(comm, sensing)):
            rx = comm_grid + comm_noise
            errors = mvp["qpsk_decide"](rx) != tx_bits
            bit_errors[idx] += errors.sum()
            symbol_errors[idx] += errors.any(axis=-1).sum()
            evm_sq[idx] += mean_power(rx - tx_grid)
            power = rd_power(sensing_grid + sensing_noise, tx_grid)
            estimates[trial, idx] = peak_index(power)
            detected[trial, idx] = mvp["cfar_detections"](power)[tuple(cells.T)]

    common = dict(velocity_m_s=velocity, secondary_velocity_m_s=-velocity, frames=trials,
                  comm_snr_es_n0_db=COMM_SNR_DB, sensing_snr_in_db=SENSING_SNR_DB,
                  bit_count=trials * tx_bits.size, symbol_count=trials * tx_grid.size,
                  midpoint_time_s=midpoint_time, range_mid_m=primary_range, secondary_range_mid_m=secondary_range,
                  target_range_bin=start_r, midpoint_range_bin=main_r, target_doppler_bin=main_v - m // 2,
                  secondary_range_bin=echo_r, secondary_doppler_bin=echo_v - m // 2)
    metrics = []
    for idx, name in enumerate(MODELS):
        indices = estimates[:, idx]
        ranges, speeds = range_axis[indices[:, 0]], velocity_axis[indices[:, 1]]
        start_count, main_count, echo_count = detected[:, idx].sum(axis=0)
        ci = binomtest(int(main_count), trials).proportion_ci(method="wilson")
        main_hits = np.all(indices == cells[1], axis=1).sum()
        echo_hits = np.all(indices == cells[2], axis=1).sum()
        clean_r, clean_v = peak_index(clean_power[idx])
        ber_ref, ser_ref, ber_z, ser_z = verify_awgn_counts(comm[idx], tx_bits, comm_std, trials,
                                                          bit_errors[idx], symbol_errors[idx])
        metrics.append(dict(**common, model=name, bit_errors=bit_errors[idx], ber=bit_errors[idx] / common["bit_count"],
                            symbol_errors=symbol_errors[idx], ser=symbol_errors[idx] / common["symbol_count"],
                            conditional_ber=ber_ref, conditional_ser=ser_ref, ber_z_score=ber_z, ser_z_score=ser_z,
                            rms_evm=np.sqrt(evm_sq[idx] / trials), clean_rms_evm=np.sqrt(mean_power(comm[idx] - tx_grid)),
                            comm_clean_mean_power=mean_power(comm[idx]), sense_clean_mean_power=mean_power(sensing[idx]),
                            r_rmse_m=np.sqrt(mean_power(ranges - TARGET_RANGE_M)),
                            r_mid_rmse_m=np.sqrt(mean_power(ranges - primary_range)),
                            v_rmse_m_s=np.sqrt(mean_power(speeds - velocity)),
                            cfar_detections=start_count, cfar_mid_detections=main_count, cfar_mid_pd=main_count / trials,
                            cfar_mid_ci95_low=ci.low, cfar_mid_ci95_high=ci.high,
                            cfar_secondary_detections=echo_count, cfar_secondary_pd=echo_count / trials,
                            peak_hits=np.all(indices == cells[0], axis=1).sum(), midpoint_peak_hits=main_hits,
                            secondary_peak_hits=echo_hits, other_peak_hits=trials - main_hits - echo_hits,
                            clean_peak_range_bin=clean_r, clean_peak_doppler_bin=clean_v - m // 2,
                            clean_truth_bin_power=clean_power[idx][start_r, main_v],
                            clean_mid_bin_power=clean_power[idx][main_r, main_v],
                            clean_secondary_bin_power=clean_power[idx][echo_r, echo_v]))
    single, two = metrics
    delta_columns = ("ber", "ser", "rms_evm", "r_mid_rmse_m", "v_rmse_m_s", "cfar_mid_pd", "cfar_secondary_pd")
    changes = dict(**common, **{f"delta_{key}": two[key] - single[key] for key in delta_columns},
                   comm_frame_power_scale=comm_scale, sensing_frame_power_scale=sensing_scale,
                   comm_evm_power_change_db=10 * np.log10(evm_sq[1] / evm_sq[0]),
                   clean_primary_bin_change_db=10 * np.log10(two["clean_mid_bin_power"] / single["clean_mid_bin_power"]),
                   clean_secondary_vs_primary_db=10 * np.log10(two["clean_secondary_bin_power"] / two["clean_mid_bin_power"]),
                   primary_single_only=np.count_nonzero(detected[:, 0, 1] & ~detected[:, 1, 1]),
                   primary_two_only=np.count_nonzero(detected[:, 1, 1] & ~detected[:, 0, 1]),
                   secondary_single_only=np.count_nonzero(detected[:, 0, 2] & ~detected[:, 1, 2]),
                   secondary_two_only=np.count_nonzero(detected[:, 1, 2] & ~detected[:, 0, 2]))
    return metrics, changes


def plot_comparison(metrics):
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.8), sharex=True, layout="constrained")
    fig.suptitle("Shared-frame OFDM ISAC · time-varying two-path comparison")
    panels = (("ber", "Communication BER", 1), ("rms_evm", "Communication RMS EVM (%)", 100),
              ("cfar_mid_pd", "Primary-bin CFAR detection", 1),
              ("cfar_secondary_pd", "Secondary-bin CFAR detection", 1),
              ("r_mid_rmse_m", "Primary midpoint range RMSE (m)", 1),
              ("v_rmse_m_s", "Primary velocity RMSE (m/s)", 1))
    for name, label, style in zip(MODELS, ("Single path", "Two paths"), ("s--", "o-")):
        rows = [row for row in metrics if row["model"] == name and row["velocity_m_s"] >= 0]
        negative, = (row for row in metrics if row["model"] == name and row["velocity_m_s"] < 0)
        for ax, (key, ylabel, scale) in zip(axes.flat, panels):
            line, = ax.plot([row["velocity_m_s"] for row in rows], [scale * row[key] for row in rows],
                            style, label=label, markersize=4)
            ax.plot(negative["velocity_m_s"], scale * negative[key], marker=line.get_marker(),
                    color=line.get_color(), markersize=5)
            ax.set_ylabel(ylabel)
            ax.grid(alpha=0.25)
    axes[0, 0].set_yscale("log")
    axes[0, 0].legend(fontsize=8)
    for ax in axes[-1]:
        ax.set_xlabel("Primary radial speed (m/s)")
    fig.savefig(OUTPUT_DIR / "isac_two_path_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    n, m = mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"]
    tx_bits = rng(mvp, DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
    tx_grid = mvp["qpsk_map"](tx_bits)
    tx_frame = mvp["ofdm_transmit"](tx_grid)
    validate_paths(mvp, tx_grid)
    velocities = sorted([25.0] + [index * mvp["DELTA_V_M_S"] for index in SPEED_BINS])
    with (OUTPUT_DIR / "isac_range_walk_metrics.csv").open(encoding="utf-8", newline="") as source:
        reference = {float(row["velocity_m_s"]): row for row in csv.DictReader(source) if row["model"] == "moving_delay"}
    assert velocities == sorted(reference)
    metrics, changes = [], []
    for velocity in velocities:
        rows, change = compare_speed(mvp, tx_bits, tx_grid, tx_frame, velocity)
        verify_fixed_result(rows[0], reference[velocity])
        np.testing.assert_allclose(rows[0]["r_mid_rmse_m"], float(reference[velocity]["r_mid_rmse_m"]),
                                   atol=1e-12, rtol=1e-12)
        assert rows[0]["cfar_mid_detections"] == int(reference[velocity]["cfar_mid_detections"])
        metrics.extend(rows)
        changes.append(change)
        print(f"{velocity:+8.3f} m/s | BER {rows[0]['ber']:.5g}→{rows[1]['ber']:.5g} "
              f"| ΔEVM² {change['comm_evm_power_change_db']:+.3f} dB "
              f"| primary {rows[0]['cfar_mid_detections']}→{rows[1]['cfar_mid_detections']}/{rows[0]['frames']} "
              f"| secondary {rows[0]['cfar_secondary_detections']}→{rows[1]['cfar_secondary_detections']}/{rows[0]['frames']}",
              flush=True)
    for name, rows in (("isac_two_path_metrics.csv", metrics), ("isac_two_path_deltas.csv", changes)):
        with (OUTPUT_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_comparison(metrics)


if __name__ == "__main__":
    main()
