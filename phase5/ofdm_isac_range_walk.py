"""Pair fixed and sample-varying delays with the accepted Phase 5 ICI model."""

import csv

import numpy as np
from scipy.stats import binomtest

from ofdm_isac_high_mobility import (
    COMM_KEY, COMM_SNR_DB, DATA_KEY, MODELS as ICI_MODELS, OUTPUT_DIR, SENSING_KEY,
    SENSING_SNR_DB, SPEED_BINS, TARGET_RANGE_M, clean_grids, load_mvp, create_mvp_model, mean_power, plt, rng,
)


MODELS = ("fixed_delay", "moving_delay")


def moving_useful_samples(mvp, tx_grid, delay_s, delay_rate):
    """Evaluate the CP-extended OFDM symbols at their retarded sample times."""
    n, m = tx_grid.shape
    sample = np.arange(n)
    fs = mvp["SAMPLE_RATE_HZ"]
    symbol_start = np.arange(m) * mvp["T_SYM_S"]
    fractional_start = (-delay_s - delay_rate * symbol_start) * fs
    shifted_samples = sample[:, None] * (1 - delay_rate) + fractional_start
    assert shifted_samples.min() >= -mvp["CP_SAMPLES"] and shifted_samples.max() < n

    # Split the retarded time into a within-symbol basis and one phase per tone/symbol.
    basis = np.exp(2j * np.pi * np.outer(sample * (1 - delay_rate) / n, sample))
    symbol_phase = np.exp(2j * np.pi * np.outer(sample / n, fractional_start))
    return (basis @ (tx_grid * symbol_phase)) / np.sqrt(n)


def moving_grid(mvp, tx_grid, delay_s, velocity, path_factor):
    delay_rate = -path_factor * velocity / mvp["C_M_S"]
    useful = moving_useful_samples(mvp, tx_grid, delay_s, delay_rate)
    sample_time = np.arange(tx_grid.shape[0]) / mvp["SAMPLE_RATE_HZ"]
    doppler_hz = path_factor * velocity / mvp["WAVELENGTH_M"]
    # Communication keeps the old symbol-start phase correction. Sensing keeps slow-time phase.
    phase_time = sample_time[:, None]
    if path_factor == 2:
        phase_time = phase_time + np.arange(tx_grid.shape[1]) * mvp["T_SYM_S"]
    return np.fft.fft(useful * np.exp(2j * np.pi * doppler_hz * phase_time), axis=0, norm="ortho")


def verify_delay_model(mvp, tx_grid, delayed_frame, delay_s):
    cp = mvp["CP_SAMPLES"]
    np.testing.assert_allclose(moving_useful_samples(mvp, tx_grid, delay_s, 0), delayed_frame[cp:],
                               atol=mvp["ATOL"], rtol=0)
    # A high-frequency tone must acquire the delay phase and the tone-dependent Doppler slope.
    tone = np.zeros_like(tx_grid[:, :2])
    k = tone.shape[0] - 1
    tone[k] = 1
    local_time = np.arange(tone.shape[0])[:, None] / mvp["SAMPLE_RATE_HZ"]
    time = local_time + np.arange(tone.shape[1]) * mvp["T_SYM_S"]
    tone_hz = k * mvp["DELTA_F_HZ"]
    for velocity in (-240.0, 240.0):
        for factor in (1, 2):
            slope = -factor * velocity / mvp["C_M_S"]
            initial_delay = delay_s if factor == 2 else 0
            carrier_time = time if factor == 2 else local_time
            expected = np.exp(2j * np.pi * (tone_hz * (local_time - initial_delay - slope * time)
                                           - mvp["FC_HZ"] * slope * carrier_time)) / np.sqrt(tone.shape[0])
            measured = moving_grid(mvp, tone, initial_delay, velocity, factor)
            np.testing.assert_allclose(np.fft.ifft(measured, axis=0, norm="ortho"), expected,
                                       atol=mvp["ATOL"], rtol=0)


def compare_speed(mvp, tx_bits, tx_grid, tx_frame, delayed_frame, delay_s, velocity):
    n, m = tx_grid.shape
    trials = mvp["N_TRIALS"]
    last_time = (m - 1) * mvp["T_SYM_S"] + (n - 1) / mvp["SAMPLE_RATE_HZ"]
    drift = -velocity * last_time
    mid_range = TARGET_RANGE_M + drift / 2
    range_axis, velocity_axis = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    start_bin, mid_bin = (int(np.argmin(abs(range_axis - r))) for r in (TARGET_RANGE_M, mid_range))
    v_bin = int(np.argmin(abs(velocity_axis - velocity)))
    comm_models, sensing_models = clean_grids(mvp, tx_grid, tx_frame, delayed_frame, velocity)
    fixed_comm, fixed_sensing = comm_models[1], sensing_models[1]
    comm = (fixed_comm, moving_grid(mvp, tx_grid, 0, velocity, path_factor=1))
    sensing = (fixed_sensing, mvp["ALPHA"] * moving_grid(mvp, tx_grid, delay_s, velocity, path_factor=2))
    if velocity == 0:
        for pair in (comm, sensing):
            np.testing.assert_allclose(*pair, atol=mvp["ATOL"], rtol=0)
        np.testing.assert_array_equal(mvp["qpsk_decide"](comm[1]), tx_bits)

    rd_power, peak_index = mvp["range_doppler_power"], mvp["peak_index"]
    clean_power = [rd_power(grid, tx_grid) for grid in sensing]
    clean_peaks = [peak_index(power) for power in clean_power]
    assert clean_peaks[0] == (start_bin, v_bin)

    comm_rng, sensing_rng = rng(mvp, COMM_KEY), rng(mvp, SENSING_KEY)
    comm_std = np.sqrt(10**(-COMM_SNR_DB / 10))
    sensing_std = np.sqrt(abs(mvp["ALPHA"])**2 * 10**(-SENSING_SNR_DB / 10))
    bit_errors, symbol_errors = np.zeros((2, 2), dtype=np.int64)
    evm_sq = np.zeros(2)
    estimates = np.empty((trials, 2, 2), dtype=int)
    detected = np.empty((trials, 2, 2), dtype=bool)
    for trial in range(trials):
        comm_noise = mvp["ofdm_receive"](comm_std * mvp["complex_noise"](comm_rng, tx_frame.shape))
        sensing_noise = sensing_std * mvp["complex_noise"](sensing_rng, tx_grid.shape)
        for model_index, (comm_grid, sensing_grid) in enumerate(zip(comm, sensing)):
            rx_comm = comm_grid + comm_noise
            errors = mvp["qpsk_decide"](rx_comm) != tx_bits
            bit_errors[model_index] += errors.sum()
            symbol_errors[model_index] += errors.any(axis=-1).sum()
            evm_sq[model_index] += mean_power(rx_comm - tx_grid)
            power = rd_power(sensing_grid + sensing_noise, tx_grid)
            estimates[trial, model_index] = peak_index(power)
            cfar = mvp["cfar_detections"](power)
            detected[trial, model_index] = cfar[start_bin, v_bin], cfar[mid_bin, v_bin]

    common = dict(velocity_m_s=velocity, frames=trials, range_start_m=TARGET_RANGE_M, range_mid_m=mid_range,
                  range_last_m=TARGET_RANGE_M + drift, range_change_m=drift,
                  last_useful_sample_time_s=last_time, comm_delay_change_samples=drift / mvp["C_M_S"] * mvp["SAMPLE_RATE_HZ"],
                  sensing_delay_change_samples=2 * drift / mvp["C_M_S"] * mvp["SAMPLE_RATE_HZ"],
                  comm_snr_es_n0_db=COMM_SNR_DB, sensing_snr_in_db=SENSING_SNR_DB,
                  bit_count=trials * tx_bits.size, symbol_count=trials * tx_grid.size,
                  target_range_bin=start_bin, midpoint_range_bin=mid_bin, target_doppler_bin=v_bin - m // 2)
    rows = []
    for idx, name in enumerate(MODELS):
        r_hat = range_axis[estimates[:, idx, 0]]
        v_hat = velocity_axis[estimates[:, idx, 1]]
        start_detections, mid_detections = detected[:, idx].sum(axis=0)
        mid_ci = binomtest(int(mid_detections), trials).proportion_ci(method="wilson")
        peak_r, peak_v = clean_peaks[idx]
        rows.append(dict(**common, model=name, bit_errors=bit_errors[idx], ber=bit_errors[idx] / common["bit_count"],
                         symbol_errors=symbol_errors[idx], ser=symbol_errors[idx] / common["symbol_count"],
                         rms_evm=np.sqrt(evm_sq[idx] / trials), clean_rms_evm=np.sqrt(mean_power(comm[idx] - tx_grid)),
                         r_rmse_m=np.sqrt(mean_power(r_hat - TARGET_RANGE_M)),
                         r_mid_rmse_m=np.sqrt(mean_power(r_hat - mid_range)),
                         v_rmse_m_s=np.sqrt(mean_power(v_hat - velocity)),
                         cfar_detections=start_detections, cfar_pd=start_detections / trials,
                         cfar_mid_detections=mid_detections, cfar_mid_pd=mid_detections / trials,
                         cfar_mid_ci95_low=mid_ci.low, cfar_mid_ci95_high=mid_ci.high,
                         peak_hits=np.all(estimates[:, idx] == (start_bin, v_bin), axis=1).sum(),
                         midpoint_peak_hits=np.all(estimates[:, idx] == (mid_bin, v_bin), axis=1).sum(),
                         clean_peak_range_bin=peak_r, clean_peak_doppler_bin=peak_v - m // 2,
                         clean_range_mid_error_m=range_axis[peak_r] - mid_range,
                         clean_truth_bin_power=clean_power[idx][start_bin, v_bin],
                         clean_mid_bin_power=clean_power[idx][mid_bin, v_bin],
                         clean_max_power=clean_power[idx][peak_r, peak_v]))

    fixed, moving = rows
    delta_columns = ("ber", "ser", "rms_evm", "r_rmse_m", "r_mid_rmse_m", "v_rmse_m_s", "cfar_pd", "cfar_mid_pd")
    changes = dict(**common, **{f"delta_{key}": moving[key] - fixed[key] for key in delta_columns},
                   comm_evm_power_change_db=10 * np.log10(evm_sq[1] / evm_sq[0]),
                   clean_comm_relative_grid_rms=np.sqrt(mean_power(comm[1] - comm[0]) / mean_power(comm[0])),
                   clean_sensing_relative_grid_rms=np.sqrt(mean_power(sensing[1] - sensing[0]) / mean_power(sensing[0])),
                   clean_start_bin_change_db=10 * np.log10(moving["clean_truth_bin_power"] / fixed["clean_truth_bin_power"]),
                   clean_mid_bin_change_db=10 * np.log10(moving["clean_mid_bin_power"] / fixed["clean_mid_bin_power"]),
                   clean_max_change_db=10 * np.log10(moving["clean_max_power"] / fixed["clean_max_power"]),
                   start_fixed_only=np.count_nonzero(detected[:, 0, 0] & ~detected[:, 1, 0]),
                   start_moving_only=np.count_nonzero(detected[:, 1, 0] & ~detected[:, 0, 0]),
                   mid_fixed_only=np.count_nonzero(detected[:, 0, 1] & ~detected[:, 1, 1]),
                   mid_moving_only=np.count_nonzero(detected[:, 1, 1] & ~detected[:, 0, 1]))
    if velocity == 0:
        np.testing.assert_array_equal(estimates[:, 0], estimates[:, 1])
        np.testing.assert_array_equal(detected[:, 0], detected[:, 1])
        assert fixed["bit_errors"] == moving["bit_errors"] and fixed["symbol_errors"] == moving["symbol_errors"]
    return rows, changes


def verify_fixed_result(row, reference):
    counts = ("frames", "bit_count", "symbol_count", "bit_errors", "symbol_errors", "cfar_detections",
              "peak_hits", "target_range_bin", "target_doppler_bin")
    values = ("ber", "ser", "rms_evm", "clean_rms_evm", "r_rmse_m", "v_rmse_m_s", "clean_truth_bin_power")
    for column in counts:
        assert row[column] == int(reference[column]), column
    for column in values:
        np.testing.assert_allclose(row[column], float(reference[column]), atol=1e-12, rtol=1e-12, err_msg=column)


def plot_comparison(metrics, changes):
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.8), sharex=True, layout="constrained")
    fig.suptitle("Shared-frame OFDM ISAC · frame-internal range walk")
    panels = (("ber", "Communication BER"), ("rms_evm", "Communication RMS EVM (%)"),
              ("clean_start_bin_change_db", "Clean RD power change (dB)"),
              ("cfar_mid_pd", "Midpoint-bin CFAR detection"), ("r_mid_rmse_m", "Midpoint range RMSE (m)"),
              ("v_rmse_m_s", "Velocity RMSE (m/s)"))
    for ax, (key, label) in zip(axes.flat, panels):
        if key == "clean_start_bin_change_db":
            series = ((changes, key, "Start bin"), (changes, "clean_max_change_db", "Global peak"))
        else:
            series = (([row for row in metrics if row["model"] == name], key, name.replace("_", " ").capitalize())
                      for name in MODELS)
        scale = 100 if key == "rms_evm" else 1
        for (rows, metric, name), style in zip(series, ("s--", "o-")):
            positive = [row for row in rows if row["velocity_m_s"] >= 0]
            line, = ax.plot([row["velocity_m_s"] for row in positive], [scale * row[metric] for row in positive],
                            style, label=name, markersize=4)
            remote, = (row for row in rows if row["velocity_m_s"] < 0)
            ax.plot(remote["velocity_m_s"], scale * remote[metric], marker=line.get_marker(),
                    color=line.get_color(), markersize=5)
        ax.set_ylabel(label)
        ax.grid(alpha=0.25)
    axes[0, 0].set_yscale("log")
    axes[0, 0].legend(fontsize=8)
    axes[0, 2].legend(fontsize=8)
    for ax in axes[-1]:
        ax.set_xlabel("Signed radial speed (m/s)")
    fig.savefig(OUTPUT_DIR / "isac_range_walk_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    n, m = mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"]
    tx_bits = rng(mvp, DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
    tx_grid = mvp["qpsk_map"](tx_bits)
    tx_frame = mvp["ofdm_transmit"](tx_grid)
    delay_s = 2 * TARGET_RANGE_M / mvp["C_M_S"]
    delay_phase = np.exp(-2j * np.pi * np.arange(n) * mvp["DELTA_F_HZ"] * delay_s)
    delayed_frame = mvp["ofdm_transmit"](tx_grid * delay_phase[:, None])
    verify_delay_model(mvp, tx_grid, delayed_frame, delay_s)
    velocities = sorted([25.0] + [index * mvp["DELTA_V_M_S"] for index in SPEED_BINS])
    with (OUTPUT_DIR / "isac_velocity_metrics.csv").open(encoding="utf-8", newline="") as source:
        references = {float(row["velocity_m_s"]): row for row in csv.DictReader(source) if row["model"] == ICI_MODELS[1]}
    assert velocities == sorted(references)
    metrics, changes = [], []
    for velocity in velocities:
        rows, paired = compare_speed(mvp, tx_bits, tx_grid, tx_frame, delayed_frame, delay_s, velocity)
        verify_fixed_result(rows[0], references[velocity])
        metrics.extend(rows)
        changes.append(paired)
        print(f"{velocity:+8.3f} m/s | drift {paired['range_change_m']:+.4f} m "
              f"| ΔEVM² {paired['comm_evm_power_change_db']:+.3f} dB "
              f"| ΔBER {paired['delta_ber']:+.4g} | peak {paired['clean_max_change_db']:+.3f} dB "
              f"| Pd(mid) {rows[0]['cfar_mid_detections']}→{rows[1]['cfar_mid_detections']}/{rows[0]['frames']}",
              flush=True)
    for name, rows in (("isac_range_walk_metrics.csv", metrics), ("isac_range_walk_deltas.csv", changes)):
        with (OUTPUT_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_comparison(metrics, changes)


if __name__ == "__main__":
    main()
