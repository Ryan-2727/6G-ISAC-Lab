"""Compare symbol-wise and sample-wise Doppler on the accepted shared frame."""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.stats import binomtest


OUTPUT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(OUTPUT_DIR.parent / "phase4"))
from ofdm_isac_sweeps import PHASE4_DIR, TARGET_RANGE_M, load_mvp, create_mvp_model, plt


COMM_SNR_DB, SENSING_SNR_DB = 12.0, -34.0
DATA_KEY, COMM_KEY, SENSING_KEY, NOISE_ONLY_KEY = 24, 29, 28, 31
MODELS = ("frequency_approximation", "time_domain_ici")
SPEED_BINS = (-120, 0, 5, 17, 18, 21, 22, 23, 24, 35, 36, 50, 59, 60, 75, 100, 120)
ICI_LIMIT, EVM_PENALTY_DB, PEAK_LOSS_DB = 0.01, 1.0, 0.5


def rng(mvp, key):
    return np.random.default_rng(np.random.SeedSequence(mvp["ROOT_SEED"], spawn_key=(key,)))


def diagonal_coefficient(epsilon, n):
    # Mean of exp(j*2*pi*epsilon*q/N), q = 0, ..., N-1.
    return np.exp(1j * np.pi * epsilon * (n - 1) / n) * np.sinc(epsilon) / np.sinc(epsilon / n)


def mean_power(values):
    return float(np.mean(abs(values)**2))


def time_domain_grid(mvp, frame, doppler_hz):
    # Time zero is the first useful sample. The phase is continuous across CPs.
    sample_time = (np.arange(frame.shape[0]) - mvp["CP_SAMPLES"]) / mvp["SAMPLE_RATE_HZ"]
    symbol_time = np.arange(frame.shape[1]) * mvp["T_SYM_S"]
    sample_phase = np.exp(2j * np.pi * doppler_hz * (sample_time[:, None] + symbol_time))
    return mvp["ofdm_receive"](frame * sample_phase)


def clean_grids(mvp, tx_grid, tx_frame, delayed_frame, velocity):
    comm_doppler = velocity / mvp["WAVELENGTH_M"]
    sensing_doppler = 2 * comm_doppler
    comm_slow_phase = np.exp(2j * np.pi * comm_doppler * mvp["T_SYM_S"] * np.arange(tx_grid.shape[1]))
    # Give both receivers the symbol-start phase, leaving sample-wise ICI in the FFT output.
    comm_time = time_domain_grid(mvp, tx_frame, comm_doppler) * comm_slow_phase.conj()
    sensing_frequency = tx_grid * mvp["echo_response"](TARGET_RANGE_M, velocity)
    sensing_time = mvp["ALPHA"] * time_domain_grid(mvp, delayed_frame, sensing_doppler)
    return (tx_grid, comm_time), (sensing_frequency, sensing_time)


def validate_time_model(mvp, tx_grid, tx_frame):
    n = tx_grid.shape[0]
    transmit, receive = mvp["ofdm_transmit"], mvp["ofdm_receive"]
    atol = mvp["ATOL"]
    # With +1 subcarrier spacing, one tone moves exactly one bin up.
    tone = np.zeros((n, 1), dtype=complex)
    tone[3, 0] = 1
    np.testing.assert_allclose(time_domain_grid(mvp, transmit(tone), mvp["DELTA_F_HZ"]),
                               np.roll(tone, 1, axis=0), atol=atol, rtol=0)
    # A serialized delay of 3 samples stays within the actual CP for every useful segment.
    delay = 3
    serial = tx_frame.ravel(order="F")
    shifted = np.concatenate((np.zeros(delay), serial[:-delay])).reshape(tx_frame.shape, order="F")
    delay_phase = np.exp(-2j * np.pi * np.arange(n) * delay / n)
    np.testing.assert_allclose(receive(shifted), tx_grid * delay_phase[:, None], atol=atol, rtol=0)
    assert mvp["CP_SAMPLES"] >= delay


def compare_at_speed(mvp, tx_bits, tx_grid, tx_frame, delayed_frame, velocity):
    trials, n = mvp["N_TRIALS"], tx_grid.shape[0]
    comm_var, sensing_var = 10**(-COMM_SNR_DB / 10), abs(mvp["ALPHA"])**2 * 10**(-SENSING_SNR_DB / 10)
    r_axis, v_axis = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    truth = (np.argmin(abs(r_axis - TARGET_RANGE_M)), np.argmin(abs(v_axis - velocity)))
    trim = mvp["TRAIN_HALF_WIDTH"]
    assert all(trim <= idx < length - trim for idx, length in zip(truth, tx_grid.shape))
    comm, sensing = clean_grids(mvp, tx_grid, tx_frame, delayed_frame, velocity)
    rd_power, peak_index = mvp["range_doppler_power"], mvp["peak_index"]
    clean_power = [rd_power(grid, tx_grid) for grid in sensing]
    assert all(peak_index(power) == truth for power in clean_power)
    if velocity == 0:
        for pair in (comm, sensing):
            np.testing.assert_allclose(*pair, atol=mvp["ATOL"], rtol=0)
        np.testing.assert_array_equal(mvp["qpsk_decide"](comm[1]), tx_bits)

    eps_c = velocity / (mvp["WAVELENGTH_M"] * mvp["DELTA_F_HZ"])
    eps_s = 2 * eps_c
    c0_c, c0_s = (diagonal_coefficient(eps, n) for eps in (eps_c, eps_s))
    ici_c, ici_s = (mean_power(pair[1] - c0 * pair[0]) / mean_power(pair[0])
                    for pair, c0 in ((comm, c0_c), (sensing, c0_s)))
    for pair in (comm, sensing):
        np.testing.assert_allclose(mean_power(pair[0]), mean_power(pair[1]), atol=mvp["ATOL"], rtol=0)
    theory_c, theory_s = (max(0.0, 1 - abs(c0)**2) for c0 in (c0_c, c0_s))
    np.testing.assert_allclose([ici_c, ici_s], [theory_c, theory_s], rtol=0.015, atol=mvp["ATOL"])

    comm_rng, sensing_rng = rng(mvp, COMM_KEY), rng(mvp, SENSING_KEY)
    bit_errors, symbol_errors, peak_hits = np.zeros((3, 2), dtype=np.int64)
    evm_sq, r_error_sq, v_error_sq = np.zeros((3, 2))
    detected = np.zeros((trials, 2), dtype=bool)
    for trial in range(trials):
        # Same circular noise at the receiver for both models and every speed.
        comm_noise = mvp["ofdm_receive"](np.sqrt(comm_var) * mvp["complex_noise"](comm_rng, tx_frame.shape))
        sensing_noise = np.sqrt(sensing_var) * mvp["complex_noise"](sensing_rng, tx_grid.shape)
        for idx, (comm_grid, sensing_grid) in enumerate(zip(comm, sensing)):
            rx_comm = comm_grid + comm_noise
            errors = mvp["qpsk_decide"](rx_comm) != tx_bits
            bit_errors[idx] += errors.sum()
            symbol_errors[idx] += errors.any(axis=-1).sum()
            evm_sq[idx] += mean_power(rx_comm - tx_grid)
            power = rd_power(sensing_grid + sensing_noise, tx_grid)
            r_idx, v_idx = peak_index(power)
            peak_hits[idx] += (r_idx, v_idx) == truth
            r_error_sq[idx] += (r_axis[r_idx] - TARGET_RANGE_M)**2
            v_error_sq[idx] += (v_axis[v_idx] - velocity)**2
            detected[trial, idx] = mvp["cfar_detections"](power)[truth]

    evm_sq /= trials
    n_bits, n_symbols = trials * tx_bits.size, trials * tx_grid.size
    common = dict(velocity_m_s=velocity, range_m=TARGET_RANGE_M, frames=trials,
                  comm_doppler_hz=eps_c * mvp["DELTA_F_HZ"], sensing_doppler_hz=eps_s * mvp["DELTA_F_HZ"],
                  comm_eps=eps_c, sensing_eps=eps_s, comm_snr_es_n0_db=COMM_SNR_DB,
                  sensing_snr_in_db=SENSING_SNR_DB, bit_count=n_bits, symbol_count=n_symbols)
    metrics = []
    for idx, name in enumerate(MODELS):
        count = int(detected[:, idx].sum())
        ci = binomtest(count, trials).proportion_ci(method="wilson")
        metrics.append(dict(**common, model=name, bit_errors=bit_errors[idx], ber=bit_errors[idx] / n_bits,
                            symbol_errors=symbol_errors[idx], ser=symbol_errors[idx] / n_symbols,
                            rms_evm=np.sqrt(evm_sq[idx]), clean_rms_evm=np.sqrt(mean_power(comm[idx] - tx_grid)),
                            r_rmse_m=np.sqrt(r_error_sq[idx] / trials), v_rmse_m_s=np.sqrt(v_error_sq[idx] / trials),
                            cfar_detections=count, cfar_pd=count / trials, cfar_pd_ci95_low=ci.low,
                            cfar_pd_ci95_high=ci.high, peak_hits=peak_hits[idx], target_range_bin=truth[0],
                            target_doppler_bin=truth[1] - tx_grid.shape[1] // 2,
                            clean_truth_bin_power=clean_power[idx][truth]))
    velocity_metrics = dict(**common, comm_ici_fraction=ici_c, sensing_ici_fraction=ici_s,
                            comm_ici_theory=theory_c, sensing_ici_theory=theory_s,
                            comm_evm_power_penalty_db=10 * np.log10(evm_sq[1] / evm_sq[0]),
                            clean_rd_peak_loss_db=10 * np.log10(clean_power[0][truth] / clean_power[1][truth]),
                            cfar_frequency_only=int(np.sum(detected[:, 0] & ~detected[:, 1])),
                            cfar_time_only=int(np.sum(detected[:, 1] & ~detected[:, 0])))
    return metrics, velocity_metrics


def verify_mvp_references(mvp, reference, tx_grid):
    with (PHASE4_DIR / "isac_joint_metrics.csv").open(encoding="utf-8", newline="") as source:
        by_snr = {float(row["comm_snr_es_n0_db"]): row for row in csv.DictReader(source)}
    for column in ("bit_errors", "symbol_errors", "ber", "ser", "rms_evm"):
        np.testing.assert_allclose(reference[column], float(by_snr[COMM_SNR_DB][column]), atol=1e-12, rtol=0)
    sensing_ref, = (row for row in by_snr.values() if float(row["sensing_snr_in_db"]) == SENSING_SNR_DB)
    for column in ("r_rmse_m", "v_rmse_m_s", "cfar_detections"):
        np.testing.assert_allclose(reference[column], float(sensing_ref[column]), atol=1e-12, rtol=0)

    with (PHASE4_DIR / "isac_noise_only_cfar.csv").open(encoding="utf-8", newline="") as source:
        noise_ref, = list(csv.DictReader(source))
    generator = rng(mvp, NOISE_ONLY_KEY)
    false_counts = []
    for _ in range(mvp["N_TRIALS"]):
        noise = np.sqrt(float(noise_ref["sensing_noise_var"])) * mvp["complex_noise"](generator, tx_grid.shape)
        false_counts.append(mvp["cfar_detections"](mvp["range_doppler_power"](noise, tx_grid)).sum())
    trim = 2 * mvp["TRAIN_HALF_WIDTH"]
    cuts = (tx_grid.shape[0] - trim) * (tx_grid.shape[1] - trim)
    pfa = np.mean(false_counts) / cuts
    assert sum(false_counts) == int(noise_ref["false_alarms"])
    assert cuts * mvp["N_TRIALS"] == int(noise_ref["inner_cuts"])
    np.testing.assert_allclose(pfa, float(noise_ref["cfar_pfa"]), atol=1e-15, rtol=0)
    print(f"MVP metrics reproduced at 25 m/s; noise-only Pfa={pfa:.8g}.", flush=True)


def plot_comparison(metrics, checks):
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.8), sharex=True, layout="constrained")
    fig.suptitle("Shared-frame OFDM ISAC · radial velocity sweep")
    positive = [row for row in checks if row["velocity_m_s"] >= 0]
    speed = [row["velocity_m_s"] for row in positive]
    ax_ici, ax_ber, ax_evm, ax_pd, ax_rd, ax_range = axes.flat
    for branch, label in (("comm", "Communication"), ("sensing", "Sensing")):
        ax_ici.plot(speed, [100 * row[f"{branch}_ici_fraction"] for row in positive], "o-", label=label)
    for name, label, marker in zip(MODELS, ("Frequency approximation", "Time-domain ICI"), ("s--", "o-")):
        points = [row for row in metrics if row["model"] == name and row["velocity_m_s"] >= 0]
        for ax, key in ((ax_ber, "ber"), (ax_pd, "cfar_pd"), (ax_range, "r_rmse_m")):
            ax.plot(speed, [row[key] for row in points], marker, label=label, markersize=4)
    ax_evm.plot(speed, [row["comm_evm_power_penalty_db"] for row in positive], "o-", markersize=4)
    ax_rd.plot(speed, [row["clean_rd_peak_loss_db"] for row in positive], "o-", markersize=4)
    for ax, threshold in ((ax_ici, 100 * ICI_LIMIT), (ax_evm, EVM_PENALTY_DB), (ax_rd, PEAK_LOSS_DB)):
        ax.axhline(threshold, color="0.35", linestyle=":", linewidth=1)
    ax_ber.set_yscale("log")
    mvp_pd = next(row["cfar_pd"] for row in metrics
                  if row["velocity_m_s"] == 25 and row["model"] == MODELS[0])
    ax_pd.annotate("25 m/s off-grid", xy=(25, mvp_pd), xytext=(55, mvp_pd + 0.05),
                   arrowprops={"arrowstyle": "->", "color": "0.35"}, fontsize=8)
    for ax, ylabel in zip(axes.flat, ("ICI power fraction (%)", "Communication BER", "EVM² increase (dB)",
                                      "Nearest-bin CFAR detection", "Clean RD peak loss (dB)", "Range RMSE (m)")):
        ax.set_ylabel(ylabel)
        ax.grid(alpha=0.25)
    for ax in axes[-1]:
        ax.set_xlabel("Approaching radial speed (m/s)")
    ax_ici.legend(fontsize=8)
    ax_ber.legend(fontsize=8)
    fig.savefig(OUTPUT_DIR / "isac_velocity_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    n, m = mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"]
    tx_bits = rng(mvp, DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
    tx_grid = mvp["qpsk_map"](tx_bits)
    tx_frame = mvp["ofdm_transmit"](tx_grid)
    delay_s = 2 * TARGET_RANGE_M / mvp["C_M_S"]
    assert 0 <= delay_s < mvp["CP_SAMPLES"] / mvp["SAMPLE_RATE_HZ"]
    # Fractional circular delay on the CP-protected useful interval under the MVP's tone convention.
    delay_phase = np.exp(-2j * np.pi * np.arange(n) * mvp["DELTA_F_HZ"] * delay_s)
    delayed_frame = mvp["ofdm_transmit"](tx_grid * delay_phase[:, None])
    validate_time_model(mvp, tx_grid, tx_frame)
    eps_1pct = brentq(lambda eps: 1 - abs(diagonal_coefficient(eps, n))**2 - ICI_LIMIT, 0, 0.5)
    scale = mvp["WAVELENGTH_M"] * mvp["DELTA_F_HZ"]
    print(f"Analytic 1% ICI thresholds: epsilon={eps_1pct:.8f}, "
          f"communication={scale * eps_1pct:.4f} m/s, sensing={scale * eps_1pct / 2:.4f} m/s.", flush=True)
    velocities = sorted([25.0] + [bin_index * mvp["DELTA_V_M_S"] for bin_index in SPEED_BINS])
    assert max(map(abs, velocities)) < mvp["WAVELENGTH_M"] / (4 * mvp["T_SYM_S"])
    metrics, checks = [], []
    for velocity in velocities:
        rows, check = compare_at_speed(mvp, tx_bits, tx_grid, tx_frame, delayed_frame, velocity)
        metrics.extend(rows)
        checks.append(check)
        print(f"{velocity:8.3f} m/s | ICI={check['comm_ici_fraction']:.5f}/{check['sensing_ici_fraction']:.5f} "
              f"| EVM² +{check['comm_evm_power_penalty_db']:.3f} dB | RD loss {check['clean_rd_peak_loss_db']:.3f} dB "
              f"| BER={rows[0]['ber']:.5g}/{rows[1]['ber']:.5g} "
              f"| Pd={rows[0]['cfar_detections']}/{rows[1]['cfar_detections']}/{rows[0]['frames']}", flush=True)
    verify_mvp_references(mvp, next(row for row in metrics if row["velocity_m_s"] == 25.0), tx_grid)
    for name, rows in (("isac_velocity_metrics.csv", metrics), ("isac_velocity_checks.csv", checks)):
        with (OUTPUT_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_comparison(metrics, checks)


if __name__ == "__main__":
    main()
