"""Reproduce slow-time Average Removal and compare it on the Phase 5 shared frame."""

import csv
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import uniform_filter


OUTPUT_DIR = Path(__file__).resolve().parent
PHASE5_DIR = OUTPUT_DIR.parent / "phase5"
sys.path.insert(0, str(PHASE5_DIR))

from ofdm_isac_blockage_clutter import CLUTTER_BINS, OFFSETS, SPEED_POINTS, static_clutter
from ofdm_isac_high_mobility import (
    DATA_KEY, NOISE_ONLY_KEY, PHASE4_DIR, SENSING_KEY, SENSING_SNR_DB,
    load_mvp, create_mvp_model, mean_power, plt, rng,
)
from ofdm_isac_multi_target import MAIN, N_CANDIDATES, WEAK, associate, conditional_errors, strongest_peaks
from ofdm_isac_relative_velocity import ECHO_LABELS, build_scenarios, rd_spectrum


METHODS = ("ca_cfar", "average_removal_ca_cfar")
CLUTTER_LEVELS_DB = (None, 3)
LOW_SPEED_BINS = (0, 0.25, 0.5, 1, 2)


def paper_reproduction(mvp):
    # Storrer et al., Table I and Sec. IV-B. Start at the range/slow-time map
    # after coherent averaging. The equivalent sample interval is 240 * 4 us.
    symbols, average, symbol_period_s, carrier_hz = 15360, 240, 4e-6, 2.3e9
    snapshots = symbols // average
    speed_bin = 3e8 / (2 * carrier_hz * symbols * symbol_period_s)
    np.testing.assert_allclose(speed_bin, 1.0615, atol=5e-5, rtol=0)
    window = np.blackman(snapshots)
    noise = 1e-3 * mvp["complex_noise"](rng(mvp, 60), (3, snapshots))
    delay_bins = (2, 6, 12)
    clutter = np.exp(1j * np.array([0.2, -0.8, 1.1]))[:, None]

    def spectrum(row):
        return np.fft.fftshift(np.fft.fft(window * row, axis=-1, norm="ortho"), axes=-1)

    clean_noise = spectrum(noise)
    projected_noise = spectrum(noise - noise.mean(axis=1, keepdims=True))
    mixed = noise + clutter
    raw = spectrum(mixed)
    projected = spectrum(mixed - mixed.mean(axis=1, keepdims=True))
    np.testing.assert_allclose(projected, projected_noise, atol=1e-12, rtol=0)
    # Independent check using a least-squares fit to a constant row.
    estimate, *_ = np.linalg.lstsq(np.ones((snapshots, 1)), mixed.T, rcond=None)
    np.testing.assert_allclose(projected, spectrum(mixed - estimate.T), atol=1e-12, rtol=0)
    central = slice(snapshots // 2 - 3, snapshots // 2 + 4)
    post_fft = (raw - clean_noise).copy()
    post_fft[:, snapshots // 2] = 0
    rows = [
        dict(check="static_clutter", range_bin=delay_bin, doppler_bins="",
             velocity_m_s="", raw_rmse=np.sqrt(mean_power((raw - clean_noise)[i, central])),
             post_fft_dc_rmse=np.sqrt(mean_power(post_fft[i, central])),
             projected_rmse=np.sqrt(mean_power((projected - projected_noise)[i, central])),
             target_energy_retained="")
        for i, delay_bin in enumerate(delay_bins)
    ]
    assert all(row["post_fft_dc_rmse"] > 0.1 for row in rows)
    for bins in (0, 0.25, 0.5, 1, 2):
        target = np.exp(2j * np.pi * bins * np.arange(snapshots) / snapshots)
        retained = mean_power(target - target.mean())
        expected = 1 - (np.sinc(bins) / np.sinc(bins / snapshots))**2
        np.testing.assert_allclose(retained, expected, atol=1e-12, rtol=0)
        rows.append(dict(check="target_pre_window", range_bin="", doppler_bins=bins,
                         velocity_m_s=bins * speed_bin, raw_rmse="", post_fft_dc_rmse="",
                         projected_rmse="", target_energy_retained=retained))
    return rows


def projected_detector(mvp, shape):
    """CA-CFAR on a rectangular-window RD map with its zero-Doppler column removed."""
    zero = shape[1] // 2
    outer, guard = mvp["TRAIN_HALF_WIDTH"], mvp["GUARD_HALF_WIDTH"]
    interior = np.s_[outer:-outer, outer:-outer]
    offsets = np.abs(np.arange(shape[1])[interior[1]] - zero)
    missing = (2 * outer + 1) * (offsets <= outer) - (2 * guard + 1) * (offsets <= guard)
    n_train = mvp["N_TRAIN"] - missing
    # Scale the training sum directly: alpha(n) / n = Pfa**(-1/n) - 1.
    scale = np.expm1(-np.log(mvp["P_FA_DESIGN"]) / n_train)

    def detect(power):
        outer_size, inner_size = 2 * outer + 1, 2 * guard + 1
        outer_sum = uniform_filter(power, size=outer_size, mode="constant") * outer_size**2
        inner_sum = uniform_filter(power, size=inner_size, mode="constant") * inner_size**2
        flags = np.zeros(shape, dtype=bool)
        flags[interior] = power[interior] > (outer_sum[interior] - inner_sum[interior]) * scale
        flags[:, zero] = False
        return flags

    # Independently count the retained training cells and test the threshold on either side.
    dr, dv = np.mgrid[-outer:outer+1, -outer:outer+1]
    training = (abs(dr) > guard) | (abs(dv) > guard)
    r = shape[0] // 2
    for offset in range(-outer-1, outer+2):
        v = zero + offset
        valid = training & (v + dv != zero)
        threshold = valid.sum() * (mvp["P_FA_DESIGN"]**(-1 / valid.sum()) - 1)
        power = np.ones(shape)
        power[:, zero] = 0
        for factor in (0.999, 1.001):
            power[r, v] = threshold * factor if offset else 0
            assert detect(power)[r, v] == (offset != 0 and factor > 1)
    return detect


def verify_noise(mvp, tx_grid, detectors):
    with (PHASE4_DIR / "isac_noise_only_cfar.csv").open(encoding="utf-8", newline="") as source:
        reference, = csv.DictReader(source)
    zero, outer = tx_grid.shape[1] // 2, mvp["TRAIN_HALF_WIDTH"]
    interior = np.zeros(tx_grid.shape, dtype=bool)
    interior[outer:-outer, outer:-outer] = True
    shared = interior & (np.arange(tx_grid.shape[1]) != zero)
    nearby = shared & (abs(np.arange(tx_grid.shape[1]) - zero) <= outer)
    kinds = ("all_valid", "common_nonzero", "nonzero_within_five_bins")
    masks = ((interior, shared, nearby), (shared, shared, nearby))
    gen = rng(mvp, NOISE_ONLY_KEY)
    counts = np.zeros((2, 3), dtype=int)
    trials = mvp["N_TRIALS"]
    for _ in range(trials):
        received = np.sqrt(float(reference["sensing_noise_var"])) * mvp["complex_noise"](gen, tx_grid.shape)
        power = abs(rd_spectrum(received, tx_grid))**2
        for i, (detector, method_masks) in enumerate(zip(detectors, masks)):
            if i:
                power[:, zero] = 0
            flags = detector(power)
            counts[i] += [np.count_nonzero(flags & mask) for mask in method_masks]
    assert counts[0, 0] == int(reference["false_alarms"])
    rows = []
    for i, method in enumerate(METHODS):
        for j, kind in enumerate(kinds):
            cuts = trials * masks[i][j].sum()
            pfa = counts[i, j] / cuts
            design = mvp["P_FA_DESIGN"]
            np.testing.assert_allclose(pfa, design, atol=0, rtol=0.35 if j == 2 else 0.20)
            rows.append(dict(method=method, cells=kind, frames=trials, cuts=cuts,
                             false_alarms=counts[i, j], pfa=pfa, design_pfa=design))
    return rows


def measure_case(mvp, case, clutter, noises, detectors, group):
    meta, truth, cells, clean, _ = case
    assert meta["weak_cell_in_cfar"] and meta["weak_secondary_cell_in_cfar"]
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    zero = clean.shape[1] // 2
    clutter_cells = {(r, zero) for r in CLUTTER_BINS}
    clutter = clutter * np.sqrt(mean_power(clean) * 10**(CLUTTER_LEVELS_DB[1] / 10))
    np.testing.assert_allclose(np.delete(clutter, zero, axis=1), 0, atol=1e-9, rtol=0)
    rows = []
    for db in CLUTTER_LEVELS_DB:
        shape = (len(METHODS), len(noises), N_CANDIDATES)
        labels = np.full(shape, -1, dtype=int)
        estimates = np.full((*shape, 2), np.nan)
        nearest = np.empty((len(METHODS), len(noises), 2), dtype=bool)
        locks = np.zeros((len(METHODS), len(noises)), dtype=bool)
        for trial, noise in enumerate(noises):
            # Keep the Phase 5 addition order to reproduce its archived baseline.
            power = abs(clean + (0 if db is None else clutter) + noise)**2
            for i, detector in enumerate(detectors):
                if i:
                    power[:, zero] = 0
                flags = detector(power)
                nearest[i, trial] = flags[tuple(cells[:2].T)]
                for rank, (r, v) in enumerate(strongest_peaks(power, flags)):
                    point = (mvp["RANGE_M"][r], mvp["VELOCITY_M_S"][v])
                    estimates[i, trial, rank] = point
                    labels[i, trial, rank] = associate(point, truth, widths)
                    locks[i, trial] |= (r, v) in clutter_cells
        main = (labels == MAIN).any(axis=-1)
        weak = (labels == WEAK).any(axis=-1)
        for i, method in enumerate(METHODS):
            main_r, main_v = conditional_errors(labels[i], estimates[i], MAIN, truth[MAIN])
            weak_r, weak_v = conditional_errors(labels[i], estimates[i], WEAK, truth[WEAK])
            rows.append(dict(
                group=group, clutter_db=db, method=method, frames=len(noises),
                primary_speed_m_s=meta["velocity_m_s"], delta_velocity_bins=meta["delta_velocity_bins"],
                weak_speed_m_s=meta["weak_velocity_m_s"],
                main_nearest_frames=nearest[i, :, MAIN].sum(), weak_nearest_frames=nearest[i, :, WEAK].sum(),
                main_detected_frames=main[i].sum(), weak_detected_frames=weak[i].sum(),
                both_detected_frames=(main[i] & weak[i]).sum(), clutter_lock_frames=locks[i].sum(),
                secondary_lock_frames=np.isin(labels[i], ECHO_LABELS).any(axis=-1).sum(),
                main_method_only_frames=(main[i] & ~main[1-i]).sum(),
                weak_method_only_frames=(weak[i] & ~weak[1-i]).sum(),
                main_range_rmse_m=main_r, main_velocity_rmse_m_s=main_v,
                weak_range_rmse_m=weak_r, weak_velocity_rmse_m_s=weak_v,
            ))
        if db is None:
            no_clutter_estimates = estimates[1].copy()
        else:
            np.testing.assert_array_equal(estimates[1], no_clutter_estimates)
    return rows


def summarize(rows):
    summary = []
    for db in CLUTTER_LEVELS_DB:
        for method in METHODS:
            group = [row for row in rows if row["group"] == "phase5" and row["clutter_db"] == db
                     and row["method"] == method]
            sums = {key: sum(row[key] for row in group) for key in group[0] if key.endswith("_frames")}
            frames = sum(row["frames"] for row in group)
            result = dict(clutter_db=db, method=method, frames=frames, **sums)
            for target in ("main", "weak"):
                hits = sums[f"{target}_detected_frames"]
                result[f"{target}_pd"] = hits / frames
                for axis in ("range_rmse_m", "velocity_rmse_m_s"):
                    key = f"{target}_{axis}"
                    count = f"{target}_detected_frames"
                    sse = sum(row[key]**2 * row[count] for row in group if row[count])
                    result[key] = np.sqrt(sse / hits) if hits else np.nan
            summary.append(result)
    return summary


def plot_results(summary, rows):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained")
    legends = ("CA-CFAR", "Average Removal + CA-CFAR")
    labels = ("Main detected", "Weak detected", "Clutter selected")
    for i, row in enumerate(summary[2:]):
        values = [row["main_pd"], row["weak_pd"], row["clutter_lock_frames"] / row["frames"]]
        axes[0].bar(np.arange(3) + (i - 0.5) * 0.36, 100 * np.array(values), 0.36, label=legends[i])
    axes[0].set(xticks=range(3), xticklabels=labels, title="+3 dB, Phase 5 speed combinations")
    for i, method in enumerate(METHODS):
        for db, line in ((None, "--"), (3, "-")):
            scan = sorted(
                (row for row in rows if row["group"] == "near_zero" and row["clutter_db"] == db
                 and row["method"] == method), key=lambda row: row["primary_speed_m_s"],
            )
            axes[1].plot([row["primary_speed_m_s"] for row in scan],
                         [100 * row["main_detected_frames"] / row["frames"] for row in scan],
                         marker="o", linestyle=line, color=f"C{i}",
                         label=f"{legends[i]} ({'no clutter' if db is None else '+3 dB'})")
    axes[1].set(title="Main target near zero Doppler", xlabel="Main radial speed (m/s)")
    for ax in axes:
        ax.set(ylabel="Frames (%)", ylim=(0, 105))
        ax.grid(axis="y", alpha=0.25)
        ax.legend(fontsize=8)
    fig.savefig(OUTPUT_DIR / "isac_average_removal_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    paper = paper_reproduction(mvp)
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    tx_grid = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    detectors = (mvp["cfar_detections"], projected_detector(mvp, shape))
    noise_checks = verify_noise(mvp, tx_grid, detectors)
    clutter = static_clutter(mvp, tx_grid, mvp["ofdm_transmit"](tx_grid))
    gen = rng(mvp, SENSING_KEY)
    noise_std = abs(mvp["ALPHA"]) * np.sqrt(10**(-SENSING_SNR_DB / 10))
    noises = [rd_spectrum(noise_std * mvp["complex_noise"](gen, shape), tx_grid)
              for _ in range(mvp["N_TRIALS"])]
    with (PHASE5_DIR / "isac_blockage_clutter_metrics.csv").open(encoding="utf-8", newline="") as source:
        archived = {(float(row["primary_speed_m_s"]), float(row["delta_velocity_bins"]), row["clutter_db"]): row
                    for row in csv.DictReader(source) if row["blockage"] == "clear"}
    rows = []
    for speed in (*SPEED_POINTS, *LOW_SPEED_BINS[1:]):
        velocity = 25.0 if speed == "off_grid" else speed * mvp["DELTA_V_M_S"]
        for case in build_scenarios(mvp, tx_grid, velocity):
            offset = case[0]["delta_velocity_bins"]
            if offset not in (OFFSETS if speed in SPEED_POINTS else (6,)):
                continue
            group = "phase5" if speed in SPEED_POINTS else "near_zero"
            measured = measure_case(mvp, case, clutter, noises, detectors, group)
            if group == "phase5":
                for row in measured[::2]:
                    db = row["clutter_db"]
                    old = archived[velocity, offset, "" if db is None else str(db)]
                    for key in row.keys() & old.keys() - {"method", "clutter_db"}:
                        np.testing.assert_allclose(row[key], float(old[key]), atol=1e-12, rtol=1e-12, err_msg=key)
            rows.extend(measured)
            if speed == 0 and offset == 6:
                rows.extend(dict(row, group="near_zero") for row in measured)
            print(f"{group}: {velocity:+.3f} m/s, offset {offset:+g} bins", flush=True)
    summary = summarize(rows)
    for name, records in (("paper", paper), ("noise", noise_checks), ("metrics", rows), ("summary", summary)):
        with (OUTPUT_DIR / f"isac_average_removal_{name}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    plot_results(summary, rows)


if __name__ == "__main__":
    main()
