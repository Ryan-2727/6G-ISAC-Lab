"""Compare pilot density and punctured subcarriers at fixed useful OFDM energy."""

import csv

import numpy as np
from scipy.special import ndtr
from scipy.stats import binomtest

from ofdm_isac_sweeps import PHASE4_DIR, SNR_POINTS_DB, TARGET_RANGE_M, TARGET_VELOCITY_M_S, load_mvp, create_mvp_model, plt


CONFIGURATIONS = (("full_p16", "full", 16), ("full_p8", "full", 8), ("full_p4", "full", 4),
                  ("notch_p8", "notch", 8), ("periodic_p8", "periodic", 8), ("random_p8", "random", 8))
LABELS = {"full_p16": "Full · 1/16", "full_p8": "Full · 1/8", "full_p4": "Full · 1/4",
          "notch_p8": "Notch", "periodic_p8": "Periodic holes", "random_p8": "Random holes"}
TAPS = np.array([1.0, 0.0, 0.0, 0.35 + 0.20j])
TAPS /= np.linalg.norm(TAPS)
PSF_OVERSAMPLING = 16


def make_allocation(layout, stride, n_subcarriers, rng):
    active = np.ones(n_subcarriers, dtype=bool)
    if layout == "notch":
        active[3 * n_subcarriers // 8:5 * n_subcarriers // 8] = False
    elif layout == "periodic":
        active[2::4] = False
    elif layout == "random":
        holes = rng.choice(np.arange(1, n_subcarriers - 1), size=n_subcarriers // 4, replace=False)
        active[holes] = False
    active_bins = np.flatnonzero(active)
    pilots = active_bins[::stride]
    data = np.setdiff1d(active_bins, pilots, assume_unique=True)
    return active, pilots, data


def simulate(model, tx_bits, original_grid, configuration):
    name, layout, stride = configuration
    n_subcarriers, n_symbols = original_grid.shape
    n_frames = model["N_TRIALS"]

    def rng(key):
        return np.random.default_rng(np.random.SeedSequence(model["ROOT_SEED"], spawn_key=(key,)))

    active, pilots, data = make_allocation(layout, stride, n_subcarriers, rng(65))
    n_active = int(active.sum())
    energy_active = n_subcarriers / n_active
    tx_grid = original_grid * np.sqrt(energy_active) * active[:, None]
    np.testing.assert_allclose(np.sum(np.abs(tx_grid)**2, axis=0), n_subcarriers, rtol=1e-12)
    tx_frame = model["ofdm_transmit"](tx_grid)
    serial = tx_frame.flatten(order="F")
    rx_time = TAPS[0] * serial
    rx_time[3:] += TAPS[3] * serial[:-3]
    clean_grid = model["ofdm_receive"](rx_time.reshape(tx_frame.shape, order="F"))

    # Phase 2 uses pilot LS followed by interpolation in the finite-delay DFT basis.
    basis = np.exp(-2j * np.pi * np.arange(n_subcarriers)[:, None] * np.arange(TAPS.size) / n_subcarriers)
    h_true = basis @ TAPS
    np.testing.assert_allclose(clean_grid, tx_grid * h_true[:, None], atol=1e-12, rtol=0)
    pilot_basis, data_basis = basis[pilots], basis[data]
    assert np.linalg.matrix_rank(pilot_basis) == TAPS.size
    pilot_inverse = np.linalg.pinv(pilot_basis)
    tx_pilots, tx_data = tx_grid[pilots], tx_grid[data]

    def estimate_channel(grid):
        taps = np.einsum("lp,pm->lm", pilot_inverse, grid[pilots] / tx_pilots)
        return np.einsum("kl,lm->km", data_basis, taps)

    h_data = h_true[data, None]
    data_bits = tx_bits[data]
    h_clean = estimate_channel(clean_grid)
    np.testing.assert_allclose(h_clean, np.broadcast_to(h_data, h_clean.shape), atol=1e-12, rtol=0)
    decide = model["qpsk_decide"]
    np.testing.assert_array_equal(decide(clean_grid[data] / h_clean), data_bits)

    # Matching uses every nonzero transmitted symbol, including pilots. Zeros remain zero.
    # Unit average energy over the nominal FFT grid gives the same on-grid peak across masks.
    matched_weights = tx_grid.conj()
    rd_power, peak_index, cfar = model["range_doppler_power"], model["peak_index"], model["cfar_detections"]
    r_axis, v_axis = model["RANGE_M"], model["VELOCITY_M_S"]
    on_cell = (25, n_symbols // 2 + 12)
    echo_on = tx_grid * model["echo_response"](r_axis[on_cell[0]], v_axis[on_cell[1]])
    echo_off = tx_grid * model["echo_response"](TARGET_RANGE_M, TARGET_VELOCITY_M_S)
    off_cell = (int(np.argmin(abs(r_axis - TARGET_RANGE_M))), int(np.argmin(abs(v_axis - TARGET_VELOCITY_M_S))))
    on_power = rd_power(echo_on * matched_weights, 1.0)
    assert peak_index(on_power) == on_cell
    expected_peak = abs(model["ALPHA"])**2 * n_subcarriers * n_symbols
    np.testing.assert_allclose(on_power[on_cell], expected_peak, rtol=1e-12)
    psf_native = np.abs(np.fft.ifft(active))**2 / (n_active / n_subcarriers)**2
    np.testing.assert_allclose(np.roll(on_power[:, on_cell[1]], -on_cell[0]) / expected_peak,
                               psf_native, rtol=1e-12, atol=1e-12)
    on_power[on_cell] = 0
    native_psl = max(float(on_power.max() / expected_peak), 1e-30)
    if layout == "periodic":
        # A single missing residue class modulo four produces quarter-grid replicas.
        np.testing.assert_allclose(psf_native[n_subcarriers // 4::n_subcarriers // 4], 1 / 9, rtol=1e-12)
    psf_size = n_subcarriers * PSF_OVERSAMPLING
    psf = np.fft.fftshift(np.abs(np.fft.ifft(active, n=psf_size))**2 / (n_active / psf_size)**2)
    offsets = (np.arange(psf_size) - psf_size // 2) / PSF_OVERSAMPLING
    outer = abs(offsets) >= 1
    outer_peak = int(np.argmax(np.where(outer, psf, -1)))
    clean_off_power = rd_power(echo_off * matched_weights, 1.0)
    i_r, i_v = peak_index(clean_off_power)
    assert (i_r, i_v) == off_cell
    err_r, err_v = abs(r_axis[i_r] - TARGET_RANGE_M), abs(v_axis[i_v] - TARGET_VELOCITY_M_S)
    assert err_r <= model["DELTA_R_M"] / 2 + model["ATOL"]
    assert err_v <= model["DELTA_V_M_S"] / 2 + model["ATOL"]

    metrics = []
    n_data = len(data)
    h_power = np.abs(h_data[:, 0])**2
    h_energy = h_power.sum()
    # Covariance of the LS error over data tones, via the four-tap Gram matrices.
    unit_cov_product = (data_basis.conj().T @ data_basis) @ (pilot_inverse @ pilot_inverse.conj().T)
    unit_nmse = np.trace(unit_cov_product).real / h_energy
    unit_nmse_se = np.sqrt(np.trace(unit_cov_product @ unit_cov_product).real / (n_symbols * n_frames)) / h_energy
    symbol_count = n_frames * tx_data.size
    bit_count = n_frames * data_bits.size
    shared = dict(configuration=name, layout=layout, active_tones=n_active, pilot_tones=len(pilots),
                  data_tones=n_data, hole_tones=n_subcarriers - n_active, pilot_fraction_active=len(pilots) / n_active,
                  energy_per_active_tone=energy_active, useful_energy_per_symbol=float(np.sum(np.abs(tx_grid)**2) / n_symbols),
                  measured_eb_tx_with_cp=float(np.sum(np.abs(tx_frame)**2) / data_bits.size),
                  spectral_efficiency_bit_s_hz=2 * n_data / (n_subcarriers + model["CP_SAMPLES"]),
                  raw_data_rate_bps=2 * n_data / model["T_SYM_S"])
    noise = model["complex_noise"]
    for point, (comm_snr, sensing_snr) in enumerate(SNR_POINTS_DB):
        comm_rng, sensing_rng = rng(25 + 2 * point), rng(26 + 2 * point)
        comm_var = 10 ** (-comm_snr / 10)
        sensing_var = abs(model["ALPHA"])**2 * 10 ** (-sensing_snr / 10)
        ls_bits = ls_symbols = known_bits = known_symbols = detections = 0
        nmse_sum = ls_evm_sum = known_evm_sum = r_se = v_se = 0.0
        for _ in range(n_frames):
            # CP removed and the FFT is unitary, so white time-domain AWGN has this grid covariance.
            received = clean_grid + np.sqrt(comm_var) * noise(comm_rng, tx_grid.shape)
            h_est = estimate_channel(received)
            nmse_sum += np.sum(np.abs(h_est - h_data)**2)
            ls_out, known_out = received[data] / h_est, received[data] / h_data
            ls_errors, known_errors = decide(ls_out) != data_bits, decide(known_out) != data_bits
            ls_bits += int(ls_errors.sum())
            known_bits += int(known_errors.sum())
            ls_symbols += int(ls_errors.any(axis=-1).sum())
            known_symbols += int(known_errors.any(axis=-1).sum())
            ls_evm_sum += np.sum(np.abs(ls_out - tx_data)**2)
            known_evm_sum += np.sum(np.abs(known_out - tx_data)**2)

            y_sensing = echo_off + np.sqrt(sensing_var) * noise(sensing_rng, tx_grid.shape)
            power = rd_power(y_sensing * matched_weights, 1.0)
            i_r, i_v = peak_index(power)
            r_se += (r_axis[i_r] - TARGET_RANGE_M)**2
            v_se += (v_axis[i_v] - TARGET_VELOCITY_M_S)**2
            detections += int(cfar(power)[off_cell])

        pilot_noise_var = comm_var / energy_active
        nmse = nmse_sum / (n_frames * n_symbols * h_energy)
        nmse_theory, nmse_se = pilot_noise_var * unit_nmse, pilot_noise_var * unit_nmse_se
        assert abs(nmse - nmse_theory) <= 5 * nmse_se, (name, comm_snr, nmse, nmse_theory)
        p_bit = ndtr(-np.sqrt(h_power / pilot_noise_var))
        p_symbol = p_bit * (2 - p_bit)
        assert abs(known_bits - bit_count * p_bit.mean()) <= 5 * np.sqrt(2 * n_frames * n_symbols * np.sum(p_bit * (1 - p_bit)))
        assert abs(known_symbols - symbol_count * p_symbol.mean()) <= 5 * np.sqrt(n_frames * n_symbols * np.sum(p_symbol * (1 - p_symbol)))
        pd_ci = binomtest(detections, n_frames).proportion_ci(method="wilson")
        metrics.append(dict(**shared, comm_snr_ref_db=comm_snr, sensing_snr_ref_db=sensing_snr,
                            comm_snr_active_tx_db=comm_snr + 10 * np.log10(energy_active),
                            sensing_snr_active_db=sensing_snr + 10 * np.log10(energy_active),
                            frames=n_frames, symbol_count=symbol_count, bit_count=bit_count,
                            pilot_nmse=nmse, pilot_nmse_theory=nmse_theory, pilot_nmse_se=nmse_se,
                            ls_bit_errors=ls_bits, ls_ber=ls_bits / bit_count, ls_ser=ls_symbols / symbol_count,
                            ls_rms_evm=np.sqrt(ls_evm_sum / (symbol_count * energy_active)),
                            known_bit_errors=known_bits, known_ber=known_bits / bit_count, known_ber_theory=p_bit.mean(),
                            known_ser=known_symbols / symbol_count, known_ser_theory=p_symbol.mean(),
                            known_rms_evm=np.sqrt(known_evm_sum / (symbol_count * energy_active)),
                            r_rmse_m=np.sqrt(r_se / n_frames), v_rmse_m_s=np.sqrt(v_se / n_frames),
                            cfar_pd=detections / n_frames, cfar_detections=detections,
                            cfar_pd_ci95_low=pd_ci.low, cfar_pd_ci95_high=pd_ci.high))

    trim = 2 * model["TRAIN_HALF_WIDTH"]
    cuts = (n_subcarriers - trim) * (n_symbols - trim)
    noise_rng = rng(31)
    pure_noise_var = abs(model["ALPHA"])**2 * 10 ** (-SNR_POINTS_DB[0][1] / 10)
    false_counts = np.empty(n_frames, dtype=int)
    for trial in range(n_frames):
        noise_grid = np.sqrt(pure_noise_var) * noise(noise_rng, tx_grid.shape)
        false_counts[trial] = cfar(rd_power(noise_grid * matched_weights, 1.0)).sum()
    pfa, pfa_se = false_counts.mean() / cuts, false_counts.std(ddof=1) / (cuts * np.sqrt(n_frames))
    check = dict(**shared, pilot_matrix_condition=np.linalg.cond(pilot_basis), pilot_matrix_rank=TAPS.size,
                 noiseless_max_h_error=float(np.max(np.abs(h_clean - h_data))), noiseless_bit_errors=0,
                 on_grid_peak_power=float(expected_peak), native_psl_dbc=10 * np.log10(native_psl),
                 oversampled_psl_outside_one_bin_dbc=10 * np.log10(psf[outer_peak]),
                 abs_peak_sidelobe_offset_bins=abs(offsets[outer_peak]),
                 off_grid_peak_loss_db=10 * np.log10(expected_peak / clean_off_power[i_r, i_v]),
                 off_grid_r_abs_error_m=err_r, off_grid_v_abs_error_m_s=err_v,
                 noise_only_frames=n_frames, inner_cuts=n_frames * cuts, false_alarms=int(false_counts.sum()),
                 cfar_pfa=pfa, cfar_pfa_frame_se=pfa_se, cfar_pfa_design=model["P_FA_DESIGN"])
    layout_row = dict(configuration=name, layout=layout,
                      pilot_indices=" ".join(map(str, pilots)), hole_indices=" ".join(map(str, np.flatnonzero(~active))))
    return metrics, check, layout_row, offsets, psf


def verify_mvp_sensing(rows, check):
    with (PHASE4_DIR / "isac_joint_metrics.csv").open(encoding="utf-8", newline="") as source:
        for row, reference in zip(rows, csv.DictReader(source), strict=True):
            assert int(reference["cfar_detections"]) == row["cfar_detections"]
            for key in ("r_rmse_m", "v_rmse_m_s"):
                np.testing.assert_allclose(row[key], float(reference[key]), rtol=1e-13, atol=1e-12)
    with (PHASE4_DIR / "isac_noise_only_cfar.csv").open(encoding="utf-8", newline="") as source:
        reference, = csv.DictReader(source)
    assert check["inner_cuts"] == int(reference["inner_cuts"])
    assert check["false_alarms"] == int(reference["false_alarms"])


def plot_results(rows, profiles):
    fig, ((near, far), (comm, sensing)) = plt.subplots(2, 2, figsize=(11, 7.2), layout="constrained")
    fig.suptitle("Shared-frame ISAC · Pilot allocation and spectral holes", fontsize=14)
    colors = {"full_p8": "#465469", "notch_p8": "#a94031", "periodic_p8": "#284d9b", "random_p8": "#157665"}
    for name, color in colors.items():
        offsets, power = profiles[name]
        db = 10 * np.log10(np.maximum(power, 1e-6))
        for axis in (near, far):
            axis.plot(offsets, db, color=color, linewidth=1, label=LABELS[name])
        points = [row for row in rows if row["configuration"] == name]
        sensing.plot([row["sensing_snr_ref_db"] for row in points], [row["cfar_pd"] for row in points],
                     "o-", color=color, label=LABELS[name])
    near.set(xlim=(-6, 6), ylim=(-44, 1), ylabel="Relative power (dB)", xlabel="Range offset (FFT bins)", title="Near the target")
    far.set(xlim=(0, 256), ylim=(-60, 1), ylabel="Relative power (dB)", xlabel="Range offset (FFT bins)", title="Full positive half of the range response")
    near.legend(fontsize=8, loc="lower right")
    sample = [row for row in rows if row["comm_snr_ref_db"] == 6]
    comm.barh([LABELS[row["configuration"]] for row in sample], [10 * np.log10(row["pilot_nmse"]) for row in sample],
              color=[colors.get(row["configuration"], "#8798b4") for row in sample])
    comm.invert_yaxis()
    comm.set(xlabel="Data-tone channel NMSE (dB)", title="Pilot LS at 6 dB reference SNR")
    sensing.set(xticks=[-40, -34, -20], ylim=(-0.03, 1.04), xlabel="Sensing reference SNR (dB)", ylabel="Detection probability")
    sensing.legend(fontsize=8, loc="upper left")
    for axis in (near, far, comm, sensing):
        axis.grid(alpha=0.18)
    fig.savefig(PHASE4_DIR / "isac_resource_comparison.png", dpi=180)
    plt.close(fig)


def main():
    model = create_mvp_model()
    rng = np.random.default_rng(np.random.SeedSequence(model["ROOT_SEED"], spawn_key=(24,)))
    tx_bits = rng.integers(0, 2, size=(model["N_SUBCARRIERS"], model["N_SYMBOLS"], 2), dtype=np.int8)
    original_grid = model["qpsk_map"](tx_bits)
    metrics, checks, layouts, profiles = [], [], [], {}
    for configuration in CONFIGURATIONS:
        rows, check, layout, offsets, psf = simulate(model, tx_bits, original_grid, configuration)
        if configuration[1] == "full":
            verify_mvp_sensing(rows, check)
        metrics.extend(rows)
        checks.append(check)
        layouts.append(layout)
        profiles[configuration[0]] = (offsets, psf)
        print(f"{configuration[0]}: 6 dB NMSE={rows[1]['pilot_nmse']:.6g}, BER={rows[1]['ls_ber']:.6g}, "
              f"Pd={[row['cfar_detections'] for row in rows]}, Pfa={check['cfar_pfa']:.6g}, "
              f"PSL outside one bin={check['oversampled_psl_outside_one_bin_dbc']:.3f} dBc", flush=True)
    for suffix, rows in (("metrics", metrics), ("checks", checks), ("layouts", layouts)):
        with (PHASE4_DIR / f"isac_resource_{suffix}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, profiles)


if __name__ == "__main__":
    main()
