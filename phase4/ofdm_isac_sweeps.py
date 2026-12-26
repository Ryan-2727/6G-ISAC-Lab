"""Sweep occupied bandwidth and coherent observation time around the Phase 4 MVP."""

import csv
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import matplotlib
import numpy as np
from scipy.special import ndtr
from scipy.stats import binom, binomtest

matplotlib.use("Agg")
import matplotlib.pyplot as plt


PHASE4_DIR = Path(__file__).resolve().parent
MVP_NOTEBOOK = PHASE4_DIR / "ofdm_isac_mvp.ipynb"
MVP_MODEL = PHASE4_DIR / "isac_model.py"
SNR_POINTS_DB = ((0.0, -40.0), (6.0, -34.0), (12.0, -20.0))
TARGET_RANGE_M, TARGET_VELOCITY_M_S = 62.15, 25.0
BASELINE = (512, 256)
CONFIGURATIONS = (
    ("baseline", *BASELINE, 24),
    ("bandwidth", 256, 256, 32),
    ("bandwidth", 1024, 256, 40),
    ("observation_time", 512, 128, 48),
    ("observation_time", 512, 512, 56),
)
APERTURE_SWEEPS = (("bandwidth", "bandwidth_hz", 1e-6, "Bandwidth (MHz)", "Fixed M = 256"),
                   ("observation_time", "observation_time_s", 1e3, "Observation time (ms)", "Fixed B = 61.44 MHz"))


def load_mvp():
    """Compatibility entry for historical sweeps that accept compiled definitions."""
    return compile(MVP_MODEL.read_text(encoding="utf-8"), str(MVP_MODEL), "exec")


def create_mvp_model():
    """Return an isolated model namespace; functions share its adjustable parameters."""
    spec = spec_from_file_location("isac_model", MVP_MODEL)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return vars(module)


def simulate_configuration(mvp_definitions, sweep, subcarriers, symbols, first_key, *, delta_f_hz=None):
    # Use the shared model factory for current sweeps and retain compiled definitions
    # for callers reproducing the historical interface.
    if callable(mvp_definitions):
        model = mvp_definitions()
    else:
        model = {}
        exec(mvp_definitions, model)
    if delta_f_hz is None:
        delta_f_hz = model["DELTA_F_HZ"]
    cp_samples = subcarriers * model["CP_SAMPLES"] // model["N_SUBCARRIERS"]
    bandwidth_hz = subcarriers * delta_f_hz
    t_sym_s = (subcarriers + cp_samples) / bandwidth_hz
    model.update(N_SUBCARRIERS=subcarriers, N_SYMBOLS=symbols, CP_SAMPLES=cp_samples,
                 DELTA_F_HZ=delta_f_hz, T_SYM_S=t_sym_s)

    n_frames = model["N_TRIALS"]
    root_seed = model["ROOT_SEED"]
    r_step = model["C_M_S"] / (2 * bandwidth_hz)
    v_step = model["WAVELENGTH_M"] / (2 * symbols * t_sym_s)
    assert 2 * TARGET_RANGE_M / model["C_M_S"] < cp_samples / bandwidth_hz
    assert abs(2 * TARGET_VELOCITY_M_S / model["WAVELENGTH_M"]) / model["DELTA_F_HZ"] <= 0.05
    r_axis = r_step * np.arange(subcarriers)
    v_axis = v_step * (np.arange(symbols) - symbols // 2)
    target_cell = (int(np.argmin(abs(r_axis - TARGET_RANGE_M))),
                   int(np.argmin(abs(v_axis - TARGET_VELOCITY_M_S))))

    def rng(key):
        return np.random.default_rng(np.random.SeedSequence(root_seed, spawn_key=(key,)))

    tx_bits = rng(first_key).integers(0, 2, size=(subcarriers, symbols, 2), dtype=np.int8)
    tx_grid = model["qpsk_map"](tx_bits)
    tx_frame = model["ofdm_transmit"](tx_grid)
    receive = model["ofdm_receive"]
    decide = model["qpsk_decide"]
    rd_power = model["range_doppler_power"]
    peak_index = model["peak_index"]
    cfar = model["cfar_detections"]
    noise = model["complex_noise"]
    off_grid_echo = tx_grid * model["echo_response"](TARGET_RANGE_M, TARGET_VELOCITY_M_S)

    clean_grid = receive(tx_frame)
    np.testing.assert_array_equal(decide(clean_grid), tx_bits)
    clean_evm = float(np.sqrt(np.mean(np.abs(clean_grid - tx_grid)**2)))
    atol = model["ATOL"]
    assert clean_evm <= atol
    clean_i_r, clean_i_v = peak_index(rd_power(off_grid_echo, tx_grid))
    assert (clean_i_r, clean_i_v) == target_cell
    clean_r_error = abs(r_axis[clean_i_r] - TARGET_RANGE_M)
    clean_v_error = abs(v_axis[clean_i_v] - TARGET_VELOCITY_M_S)
    assert clean_r_error <= r_step / 2 + atol and clean_v_error <= v_step / 2 + atol

    configuration = dict(sweep=sweep, subcarriers=subcarriers, symbols=symbols,
                         bandwidth_hz=bandwidth_hz, observation_time_s=symbols * t_sym_s)
    efficiency = 2 * subcarriers / (subcarriers + cp_samples)
    symbol_count = n_frames * tx_grid.size
    bit_count = n_frames * tx_bits.size
    metrics = []
    for point, (comm_snr, sensing_snr) in enumerate(SNR_POINTS_DB):
        comm_key, sensing_key = first_key + 1 + 2 * point, first_key + 2 + 2 * point
        comm_rng, sensing_rng = rng(comm_key), rng(sensing_key)
        comm_var = 10 ** (-comm_snr / 10)
        sensing_var = abs(model["ALPHA"])**2 * 10 ** (-sensing_snr / 10)
        bit_errors = symbol_errors = detections = 0
        evm_sum = r_error_sq = v_error_sq = 0.0
        for _ in range(n_frames):
            comm_grid = receive(tx_frame + np.sqrt(comm_var) * noise(comm_rng, tx_frame.shape))
            error_mask = decide(comm_grid) != tx_bits
            bit_errors += int(error_mask.sum())
            symbol_errors += int(error_mask.any(axis=-1).sum())
            evm_sum += np.sum(np.abs(comm_grid - tx_grid)**2)

            y_sensing = off_grid_echo + np.sqrt(sensing_var) * noise(sensing_rng, tx_grid.shape)
            power = rd_power(y_sensing, tx_grid)
            i_r, i_v = peak_index(power)
            r_error_sq += (r_axis[i_r] - TARGET_RANGE_M)**2
            v_error_sq += (v_axis[i_v] - TARGET_VELOCITY_M_S)**2
            detections += int(cfar(power)[target_cell])

        ber_theory = float(ndtr(-1 / np.sqrt(comm_var)))
        ser_theory = 2 * ber_theory - ber_theory**2
        # Preserve the 30-comparison correction used for the prior aperture sweeps.
        coverage = 1 - 0.01 / (2 * len(CONFIGURATIONS) * len(SNR_POINTS_DB))
        ber_low, ber_high = binom.interval(coverage, bit_count, ber_theory)
        ser_low, ser_high = binom.interval(coverage, symbol_count, ser_theory)
        assert ber_low <= bit_errors <= ber_high
        assert ser_low <= symbol_errors <= ser_high
        evm_sq = evm_sum / symbol_count
        assert abs(evm_sq - comm_var) <= 5 * comm_var / np.sqrt(symbol_count)
        pd_interval = binomtest(detections, n_frames).proportion_ci(method="wilson")
        metrics.append(dict(
            **configuration, comm_snr_es_n0_db=comm_snr, sensing_snr_in_db=sensing_snr,
            frames=n_frames, bit_count=bit_count, bit_errors=bit_errors, ber=bit_errors / bit_count,
            ber_theory=ber_theory, symbol_count=symbol_count, symbol_errors=symbol_errors,
            ser=symbol_errors / symbol_count, ser_theory=ser_theory,
            rms_evm=np.sqrt(evm_sq), rms_evm_theory=np.sqrt(comm_var),
            spectral_efficiency_bit_s_hz=efficiency, raw_data_rate_bps=efficiency * bandwidth_hz,
            raw_data_bits_per_frame=tx_bits.size, r_true_m=TARGET_RANGE_M, v_true_m_s=TARGET_VELOCITY_M_S,
            r_rmse_m=np.sqrt(r_error_sq / n_frames), v_rmse_m_s=np.sqrt(v_error_sq / n_frames),
            cfar_pd=detections / n_frames, cfar_detections=detections,
            cfar_pd_ci95_low=pd_interval.low, cfar_pd_ci95_high=pd_interval.high,
            comm_noise_var=comm_var, sensing_noise_var=sensing_var,
            comm_spawn_key=comm_key, sensing_spawn_key=sensing_key,
        ))

    noise_only_key = first_key + 7
    noise_only_rng = rng(noise_only_key)
    noise_only_var = metrics[0]["sensing_noise_var"]
    false_counts = np.empty(n_frames, dtype=int)
    for trial in range(n_frames):
        noise_only = np.sqrt(noise_only_var) * noise(noise_only_rng, tx_grid.shape)
        false_counts[trial] = cfar(rd_power(noise_only, tx_grid)).sum()
    trim = 2 * model["TRAIN_HALF_WIDTH"]
    cuts_per_frame = (subcarriers - trim) * (symbols - trim)
    p_fa = false_counts.mean() / cuts_per_frame
    p_fa_se = false_counts.std(ddof=1) / (cuts_per_frame * np.sqrt(n_frames))
    assert abs(p_fa - model["P_FA_DESIGN"]) <= 5 * p_fa_se

    check = dict(**configuration, cp_samples=cp_samples, range_step_m=r_step, velocity_step_m_s=v_step,
                 on_grid_processing_gain_db=10 * np.log10(subcarriers * symbols),
                 noiseless_bit_errors=0, noiseless_rms_evm=clean_evm, noiseless_r_abs_error_m=clean_r_error,
                 noiseless_v_abs_error_m_s=clean_v_error, target_range_bin=clean_i_r,
                 target_doppler_bin=clean_i_v - symbols // 2, frames=n_frames, inner_cuts=n_frames * cuts_per_frame,
                 false_alarms=int(false_counts.sum()), cfar_pfa=p_fa, cfar_pfa_frame_se=p_fa_se,
                 cfar_pfa_design=model["P_FA_DESIGN"], sensing_noise_var=noise_only_var,
                 sensing_spawn_key=noise_only_key, data_spawn_key=first_key)
    return metrics, check


def verify_mvp_reference(metrics, check):
    for filename, rows in (("isac_joint_metrics.csv", metrics), ("isac_noise_only_cfar.csv", [check])):
        with (PHASE4_DIR / filename).open(encoding="utf-8", newline="") as source:
            for row, reference in zip(rows, csv.DictReader(source), strict=True):
                for column, expected in reference.items():
                    value = row[column]
                    if isinstance(value, int):
                        assert value == int(expected), column
                    else:
                        np.testing.assert_allclose(value, float(expected), rtol=1e-13, atol=1e-12,
                                                   err_msg=column)


def plot_sensing_metrics(rows, sweeps=APERTURE_SWEEPS, filename="isac_sweep_sensing.png", *,
                         title="Shared-frame ISAC · Single-variable sensing sweeps"):
    fig, axes = plt.subplots(3, len(sweeps), figsize=(5.25 * len(sweeps), 7.8), sharex="col", sharey="row",
                             layout="constrained", squeeze=False)
    fig.suptitle(title, fontsize=15)
    metrics = (("r_rmse_m", "Range RMSE (m)"), ("v_rmse_m_s", "Velocity RMSE (m/s)"),
               ("cfar_pd", "Detection probability"))
    for col, (sweep, x_key, scale, xlabel, subtitle) in enumerate(sweeps):
        axes[0, col].set_title(subtitle)
        for _, sensing_snr in SNR_POINTS_DB:
            points = sorted((row for row in rows if row["sweep"] in (sweep, "baseline")
                             and row["sensing_snr_in_db"] == sensing_snr), key=lambda row: row[x_key])
            x = np.array([row[x_key] * scale for row in points])
            for ax, (metric, ylabel) in zip(axes[:, col], metrics):
                line, = ax.plot(x, [row[metric] for row in points], "o-", label=f"{sensing_snr:g} dB")
                if metric == "cfar_pd":
                    ax.fill_between(x, [row["cfar_pd_ci95_low"] for row in points],
                                    [row["cfar_pd_ci95_high"] for row in points], color=line.get_color(), alpha=0.14)
                    ax.set_ylim(-0.03, 1.04)
                else:
                    ax.set_yscale("log")
                ax.set_xscale("log", base=2)
                ax.grid(axis="y", alpha=0.25)
                if col == 0:
                    ax.set_ylabel(ylabel)
        axes[-1, col].set(xticks=x, xticklabels=[f"{value:.2f}" for value in x], xlabel=xlabel)
    axes[0, 0].legend(title="Sensing input SNR", loc="center left", fontsize=8, title_fontsize=8)
    fig.savefig(PHASE4_DIR / filename, dpi=180)
    plt.close(fig)


def main():
    metrics, checks = [], []
    for configuration in CONFIGURATIONS:
        rows, check = simulate_configuration(create_mvp_model, *configuration)
        if configuration[0] == "baseline":
            verify_mvp_reference(rows, check)
            print("MVP reference matched at all three SNR pairs and in the noise-only control.", flush=True)
        metrics.extend(rows)
        checks.append(check)
        print(f"{check['sweep']}: N={check['subcarriers']}, M={check['symbols']}, "
              f"grid={check['range_step_m']:.4f} m / {check['velocity_step_m_s']:.4f} m/s, "
              f"Pd={[row['cfar_detections'] for row in rows]}/{check['frames']}, "
              f"Pfa={check['cfar_pfa']:.6g}", flush=True)

    for name, rows in (("isac_sweep_metrics.csv", metrics), ("isac_sweep_checks.csv", checks)):
        with (PHASE4_DIR / name).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_sensing_metrics(metrics)


if __name__ == "__main__":
    main()
