"""Compare Gray QPSK and 16QAM with paired reciprocal and matched sensing filters."""

import csv

import numpy as np
from scipy.special import ndtr
from scipy.stats import binomtest

from ofdm_isac_sweeps import (
    PHASE4_DIR,
    SNR_POINTS_DB,
    TARGET_RANGE_M,
    TARGET_VELOCITY_M_S,
    load_mvp, create_mvp_model,
    plt,
    verify_mvp_reference,
)


PAM_LABELS = np.array([[0, 0], [0, 1], [1, 1], [1, 0]], dtype=np.int8)
PAM_LEVELS = np.array([-3, -1, 1, 3]) / np.sqrt(10)
PAM_THRESHOLDS = np.array([-2, 0, 2]) / np.sqrt(10)
METHODS = ("division", "matched")


def balanced_qam_frame(rng, shape):
    """Use the Phase 1 Gray labeling with unit mean symbol energy and exact occupancy."""
    count = int(np.prod(shape))
    assert count % 16 == 0
    point_ids = rng.permutation(np.repeat(np.arange(16), count // 16)).reshape(shape)
    i_index, q_index = divmod(point_ids, 4)
    return (PAM_LEVELS[i_index] + 1j * PAM_LEVELS[q_index],
            np.concatenate((PAM_LABELS[i_index], PAM_LABELS[q_index]), axis=-1))


def decide_qam(rx_grid):
    i_index = np.searchsorted(PAM_THRESHOLDS, rx_grid.real)
    q_index = np.searchsorted(PAM_THRESHOLDS, rx_grid.imag)
    return np.concatenate((PAM_LABELS[i_index], PAM_LABELS[q_index]), axis=-1)


def communication_theory(modulation, noise_var):
    """Return BER/SER and conditional per-symbol variances of error counts."""
    if modulation == "QPSK":
        ber = ndtr(-1 / np.sqrt(noise_var))
        ser = ber * (2 - ber)
        return ber, ser, 2 * ber * (1 - ber), ser * (1 - ser)

    edges = np.r_[-np.inf, PAM_THRESHOLDS, np.inf]
    transitions = np.diff(ndtr((edges[None, :] - PAM_LEVELS[:, None]) / np.sqrt(noise_var / 2)), axis=1)
    hamming = np.count_nonzero(PAM_LABELS[:, None, :] != PAM_LABELS[None, :, :], axis=-1)
    axis_mean = np.sum(transitions * hamming, axis=1)
    axis_var = np.sum(transitions * hamming**2, axis=1) - axis_mean**2
    correct = transitions.diagonal()
    symbol_error = 1 - correct[:, None] * correct[None, :]
    return axis_mean.mean() / 2, symbol_error.mean(), 2 * axis_var.mean(), np.mean(symbol_error * (1 - symbol_error))


def sensing_inputs(rx_grid, tx_grid, matched_weights):
    return rx_grid / tx_grid, rx_grid * matched_weights


def noise_checks(model, modulation, tx_grid, matched_weights, echoed_targets, rng):
    n_frames = model["N_TRIALS"]
    rd_power = model["range_doppler_power"]
    cfar = model["cfar_detections"]
    energy = np.abs(tx_grid)**2
    levels = np.array([1.0] if modulation == "QPSK" else [0.2, 1.0, 1.8])
    masks = [np.isclose(energy, level, atol=1e-12, rtol=0) for level in levels]
    counts = np.array([mask.sum() for mask in masks])
    np.testing.assert_array_equal(counts, tx_grid.size * (np.array([1.0]) if len(levels) == 1 else np.array([0.25, 0.5, 0.25])))
    expected = np.stack((1 / levels, levels))
    class_power = np.zeros_like(expected)
    map_power = np.zeros(len(METHODS))
    false_counts = np.zeros((len(METHODS), n_frames), dtype=int)
    variance = abs(model["ALPHA"])**2 * 10 ** (-SNR_POINTS_DB[0][1] / 10)
    trim = 2 * model["TRAIN_HALF_WIDTH"]
    cuts_per_frame = (tx_grid.shape[0] - trim) * (tx_grid.shape[1] - trim)
    for trial in range(n_frames):
        white = np.sqrt(variance) * model["complex_noise"](rng, tx_grid.shape)
        for i, processed in enumerate(sensing_inputs(white, tx_grid, matched_weights)):
            noise_power = np.abs(processed)**2
            for j, mask in enumerate(masks):
                class_power[i, j] += noise_power[mask].sum()
            power = rd_power(processed, 1.0)
            map_power[i] += power.mean()
            false_counts[i, trial] = cfar(power).sum()

    measured = class_power / (variance * n_frames * counts)
    class_se = expected / np.sqrt(n_frames * counts)
    assert np.all(np.abs(measured - expected) <= 5 * class_se)
    expected_map = (expected * counts).sum(axis=1) / tx_grid.size
    map_se = np.sqrt((expected**2 * counts).sum(axis=1) / n_frames) / tx_grid.size
    measured_map = map_power / (variance * n_frames)
    assert np.all(np.abs(measured_map - expected_map) <= 5 * map_se)
    np.testing.assert_allclose(measured_map, (measured * counts).sum(axis=1) / tx_grid.size, rtol=1e-12)

    class_rows, checks = [], []
    for i, method in enumerate(METHODS):
        for j, level in enumerate(levels):
            class_rows.append(dict(modulation=modulation, method=method, symbol_energy=level,
                                   bins_per_frame=counts[j], frames=n_frames, input_noise_var=variance,
                                   noise_factor_measured=measured[i, j], noise_factor_theory=expected[i, j],
                                   noise_factor_se=class_se[i, j]))
        pfa = false_counts[i].mean() / cuts_per_frame
        pfa_se = false_counts[i].std(ddof=1) / (cuts_per_frame * np.sqrt(n_frames))
        clean = echoed_targets[method]
        checks.append(dict(modulation=modulation, method=method, **clean, frames=n_frames,
                           rd_noise_factor_measured=measured_map[i], rd_noise_factor_theory=expected_map[i],
                           rd_noise_factor_se=map_se[i], inner_cuts=n_frames * cuts_per_frame,
                           false_alarms=int(false_counts[i].sum()), cfar_pfa=pfa, cfar_pfa_frame_se=pfa_se,
                           cfar_pfa_design=model["P_FA_DESIGN"],
                           cfar_pfa_within_5se=bool(abs(pfa - model["P_FA_DESIGN"]) <= 5 * pfa_se),
                           sensing_noise_var=variance, sensing_spawn_key=31))
    return class_rows, checks


def simulate(model, modulation):
    shape = (model["N_SUBCARRIERS"], model["N_SYMBOLS"])
    n_frames = model["N_TRIALS"]

    def rng(key):
        return np.random.default_rng(np.random.SeedSequence(model["ROOT_SEED"], spawn_key=(key,)))

    if modulation == "QPSK":
        data_key = 24
        bits = rng(data_key).integers(0, 2, size=(*shape, 2), dtype=np.int8)
        tx_grid, decide = model["qpsk_map"](bits), model["qpsk_decide"]
    else:
        data_key = 64
        tx_grid, bits = balanced_qam_frame(rng(data_key), shape)
        decide = decide_qam
    mean_es = np.mean(np.abs(tx_grid)**2)
    np.testing.assert_allclose(mean_es, 1, rtol=0, atol=1e-12)
    matched_weights = tx_grid.conj() / mean_es
    tx_frame = model["ofdm_transmit"](tx_grid)
    receive = model["ofdm_receive"]
    clean_grid = receive(tx_frame)
    np.testing.assert_array_equal(decide(clean_grid), bits)
    clean_evm = float(np.sqrt(np.mean(np.abs(clean_grid - tx_grid)**2) / mean_es))
    assert clean_evm <= model["ATOL"]
    bits_per_symbol = bits.shape[-1]
    cp_fraction = model["CP_SAMPLES"] / shape[0]
    efficiency = bits_per_symbol / (1 + cp_fraction)
    frame_eb = np.sum(np.abs(tx_frame)**2) / bits.size
    range_axis, velocity_axis = model["RANGE_M"], model["VELOCITY_M_S"]
    peak_index, rd_power = model["peak_index"], model["range_doppler_power"]
    expected_cell = (int(np.argmin(abs(range_axis - TARGET_RANGE_M))),
                     int(np.argmin(abs(velocity_axis - TARGET_VELOCITY_M_S))))
    on_grid_cell = (25, shape[1] // 2 + 12)
    on_grid_echo = tx_grid * model["echo_response"](range_axis[on_grid_cell[0]], velocity_axis[on_grid_cell[1]])
    off_grid_echo = tx_grid * model["echo_response"](TARGET_RANGE_M, TARGET_VELOCITY_M_S)
    reference_peak = tx_grid.size * abs(model["ALPHA"])**2
    clean_checks = {}
    for method, on_grid, off_grid in zip(METHODS, sensing_inputs(on_grid_echo, tx_grid, matched_weights),
                                       sensing_inputs(off_grid_echo, tx_grid, matched_weights), strict=True):
        on_power, off_power = rd_power(on_grid, 1.0), rd_power(off_grid, 1.0)
        assert peak_index(on_power) == on_grid_cell
        np.testing.assert_allclose(on_power[on_grid_cell], reference_peak, rtol=1e-12)
        on_power[on_grid_cell] = 0
        i_r, i_v = peak_index(off_power)
        assert (i_r, i_v) == expected_cell
        err_r, err_v = abs(range_axis[i_r] - TARGET_RANGE_M), abs(velocity_axis[i_v] - TARGET_VELOCITY_M_S)
        assert err_r <= model["DELTA_R_M"] / 2 + model["ATOL"]
        assert err_v <= model["DELTA_V_M_S"] / 2 + model["ATOL"]
        clean_checks[method] = dict(noiseless_bit_errors=0, noiseless_rms_evm=clean_evm,
                                    on_grid_peak_power=reference_peak, on_grid_psl_dbc=10 * np.log10(on_power.max() / reference_peak),
                                    on_grid_sidelobe_energy_ratio=on_power.sum() / reference_peak,
                                    off_grid_peak_loss_db=10 * np.log10(reference_peak / off_power[i_r, i_v]),
                                    off_grid_r_abs_error_m=err_r, off_grid_v_abs_error_m_s=err_v)
    np.testing.assert_allclose(clean_checks["division"]["on_grid_sidelobe_energy_ratio"], 0, atol=1e-22)
    np.testing.assert_allclose(clean_checks["matched"]["on_grid_sidelobe_energy_ratio"],
                               np.var(np.abs(tx_grid)**2 / mean_es), atol=1e-12, rtol=0)

    comm_rows, sensing_rows = [], []
    for point, (comm_snr, sensing_snr) in enumerate(SNR_POINTS_DB):
        comm_key, sensing_key = 25 + 2 * point, 26 + 2 * point
        comm_rng, sensing_rng = rng(comm_key), rng(sensing_key)
        comm_var = 10 ** (-comm_snr / 10)
        sensing_var = abs(model["ALPHA"])**2 * 10 ** (-sensing_snr / 10)
        bit_errors = symbol_errors = 0
        evm_sum = 0.0
        squared_errors = np.zeros((len(METHODS), 2))
        detected = np.zeros((len(METHODS), n_frames), dtype=bool)
        for trial in range(n_frames):
            comm_grid = receive(tx_frame + np.sqrt(comm_var) * model["complex_noise"](comm_rng, tx_frame.shape))
            errors = decide(comm_grid) != bits
            bit_errors += int(errors.sum())
            symbol_errors += int(errors.any(axis=-1).sum())
            evm_sum += np.sum(np.abs(comm_grid - tx_grid)**2)
            y_sensing = off_grid_echo + np.sqrt(sensing_var) * model["complex_noise"](sensing_rng, shape)
            for i, processed in enumerate(sensing_inputs(y_sensing, tx_grid, matched_weights)):
                power = rd_power(processed, 1.0)
                i_r, i_v = peak_index(power)
                squared_errors[i, 0] += (range_axis[i_r] - TARGET_RANGE_M)**2
                squared_errors[i, 1] += (velocity_axis[i_v] - TARGET_VELOCITY_M_S)**2
                detected[i, trial] = model["cfar_detections"](power)[expected_cell]

        ber_th, ser_th, bit_var, ser_var = communication_theory(modulation, comm_var)
        n_symbols = n_frames * tx_grid.size
        n_bits = n_frames * bits.size
        evm_sq = evm_sum / n_symbols
        assert abs(bit_errors - n_bits * ber_th) <= 5 * np.sqrt(n_symbols * bit_var)
        assert abs(symbol_errors - n_symbols * ser_th) <= 5 * np.sqrt(n_symbols * ser_var)
        assert abs(evm_sq - comm_var) <= 5 * comm_var / np.sqrt(n_symbols)
        comm_rows.append(dict(modulation=modulation, comm_snr_es_n0_db=comm_snr, frames=n_frames,
                              data_spawn_key=data_key, actual_frame_mean_es=mean_es, measured_frame_eb_tx_with_cp=frame_eb,
                              comm_eb_n0_db=comm_snr - 10 * np.log10(bits_per_symbol),
                              comm_eb_tx_with_cp_n0_nominal_db=comm_snr + 10 * np.log10((1 + cp_fraction) / bits_per_symbol),
                              bit_count=n_bits, bit_errors=bit_errors, ber=bit_errors / n_bits, ber_theory=ber_th,
                              symbol_count=n_symbols, symbol_errors=symbol_errors, ser=symbol_errors / n_symbols, ser_theory=ser_th,
                              rms_evm=np.sqrt(evm_sq / mean_es), rms_evm_theory=np.sqrt(comm_var),
                              spectral_efficiency_bit_s_hz=efficiency, raw_data_rate_bps=efficiency * model["SAMPLE_RATE_HZ"],
                              comm_noise_var=comm_var, comm_spawn_key=comm_key))
        counts = detected.sum(axis=1)
        for i, method in enumerate(METHODS):
            interval = binomtest(int(counts[i]), n_frames).proportion_ci(method="wilson")
            sensing_rows.append(dict(modulation=modulation, method=method, sensing_snr_in_db=sensing_snr, frames=n_frames,
                                     r_true_m=TARGET_RANGE_M, v_true_m_s=TARGET_VELOCITY_M_S,
                                     r_rmse_m=np.sqrt(squared_errors[i, 0] / n_frames),
                                     v_rmse_m_s=np.sqrt(squared_errors[i, 1] / n_frames),
                                     cfar_pd=counts[i] / n_frames, cfar_detections=int(counts[i]),
                                     cfar_pd_ci95_low=interval.low, cfar_pd_ci95_high=interval.high,
                                     cfar_only_this_method=int((detected[i] & ~detected[1 - i]).sum()),
                                     sensing_noise_var=sensing_var, sensing_spawn_key=sensing_key))

    classes, checks = noise_checks(model, modulation, tx_grid, matched_weights, clean_checks, rng(31))
    if modulation == "QPSK":
        verify_mvp_reference([{**comm, **sense} for comm, sense in zip(comm_rows, sensing_rows[::2], strict=True)], checks[0])
        for division, matched in zip(sensing_rows[::2], sensing_rows[1::2], strict=True):
            assert division["cfar_only_this_method"] == matched["cfar_only_this_method"] == 0
            np.testing.assert_equal([division["r_rmse_m"], division["v_rmse_m_s"]],
                                    [matched["r_rmse_m"], matched["v_rmse_m_s"]])
        assert checks[0]["false_alarms"] == checks[1]["false_alarms"]
        print("QPSK division reproduces the MVP; matched filter gives the same QPSK decisions.", flush=True)
    return comm_rows, sensing_rows, classes, checks


def plot_results(classes, sensing):
    fig, (noise_ax, pd_ax) = plt.subplots(1, 2, figsize=(10.8, 4.3), layout="constrained")
    fig.suptitle("Shared-frame ISAC · Modulation and sensing filter", fontsize=14)
    for method, label, color in (("division", "Division", "#b24734"), ("matched", "Matched filter", "#157664")):
        qam_classes = [row for row in classes if row["modulation"] == "16QAM" and row["method"] == method]
        x = [row["symbol_energy"] for row in qam_classes]
        noise_ax.plot(x, [row["noise_factor_theory"] for row in qam_classes], "--", color=color, alpha=0.8)
        noise_ax.plot(x, [row["noise_factor_measured"] for row in qam_classes], "o", color=color, label=label)
        qam_pd = [row for row in sensing if row["modulation"] == "16QAM" and row["method"] == method]
        pd_ax.plot([row["sensing_snr_in_db"] for row in qam_pd], [row["cfar_pd"] for row in qam_pd],
                   "o-", color=color, label=f"16QAM · {label}")
    qpsk_pd = [row for row in sensing if row["modulation"] == "QPSK" and row["method"] == "division"]
    pd_ax.plot([row["sensing_snr_in_db"] for row in qpsk_pd], [row["cfar_pd"] for row in qpsk_pd],
               "s--", color="#465469", label="QPSK · Both filters")
    noise_ax.set(xlabel="16QAM symbol energy", ylabel="Noise power / input noise power", xticks=[0.2, 1.0, 1.8],
                 title="Dashed lines show theory")
    pd_ax.set(xlabel="Sensing input SNR (dB)", ylabel="Detection probability", xticks=[-40, -34, -20], ylim=(-0.04, 1.04))
    for ax in (noise_ax, pd_ax):
        ax.grid(axis="y", alpha=0.25)
        ax.legend(loc="best", fontsize=9)
    fig.savefig(PHASE4_DIR / "isac_modulation_comparison.png", dpi=180)
    plt.close(fig)


def main():
    model = create_mvp_model()
    tables = [[] for _ in range(4)]
    for modulation in ("QPSK", "16QAM"):
        result = simulate(model, modulation)
        for table, rows in zip(tables, result, strict=True):
            table.extend(rows)
        print(f"{modulation}: BER={[float(row['ber']) for row in result[0]]}, "
              f"Pd division/matched={[row['cfar_detections'] for row in result[1]]}, "
              f"RD noise factors={[float(row['rd_noise_factor_measured']) for row in result[3]]}", flush=True)
    suffixes = ("comm", "sensing", "noise", "checks")
    for suffix, rows in zip(suffixes, tables, strict=True):
        with (PHASE4_DIR / f"isac_modulation_{suffix}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(tables[2], tables[1])


if __name__ == "__main__":
    main()
