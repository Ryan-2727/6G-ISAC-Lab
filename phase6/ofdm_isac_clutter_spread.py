"""Sweep Gaussian Doppler spread at fixed clutter power on the Phase 6 shared frame."""

import csv
from pathlib import Path

import numpy as np
from scipy.special import ndtr
from scipy.stats import binomtest

from ofdm_isac_average_removal import (
    CLUTTER_BINS, DATA_KEY, MAIN, METHODS, SENSING_KEY, SENSING_SNR_DB, WEAK,
    associate, build_scenarios, load_mvp, create_mvp_model, mean_power, plt, projected_detector,
    rd_spectrum, rng, static_clutter, strongest_peaks, verify_noise,
)


OUTPUT_DIR = Path(__file__).resolve().parent
SIGMA_BINS = (
    0, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60,
    0.75, 0.80, 0.85, 0.90, 0.95, 1, 1.5, 2, 3, 4,
)
TARGET_GROUPS = ("25_m_s", "half_bin", "one_bin")
CLUTTER_DB = 3
CLUTTER_PHASE_KEY = 61
MIN_PD_LOSS = 0.20


def spectral_weights(sigma_bins, doppler_bins):
    """Integrate a centered normal power spectrum over the native Doppler cells."""
    if sigma_bins == 0:
        return (doppler_bins == 0).astype(float)
    offsets = abs(doppler_bins)
    weights = ndtr((0.5 - offsets) / sigma_bins) - ndtr((-0.5 - offsets) / sigma_bins)
    return weights / weights.sum()


def clutter_spectrum(mvp, tx_grid, phases, sigma_bins, static_rows):
    zero = tx_grid.shape[1] // 2
    bins = np.arange(tx_grid.shape[1]) - zero
    weights = spectral_weights(sigma_bins, bins)
    rows = static_rows[None, :, None] * phases * np.sqrt(weights)
    np.testing.assert_allclose(np.sum(abs(rows)**2, axis=-1),
                               np.broadcast_to(abs(static_rows)**2, rows.shape[:2]),
                               atol=1e-10, rtol=1e-12)
    np.testing.assert_allclose(weights[1:zero], weights[zero+1:][::-1], atol=1e-15, rtol=0)
    rms_bins = np.sqrt(weights @ bins**2)
    retained = weights.sum() - weights[zero]
    if sigma_bins:
        expected = 2 * ndtr(-0.5 / sigma_bins)
        np.testing.assert_allclose(retained, expected, atol=1e-15, rtol=1e-9)
    else:
        assert np.count_nonzero(rows[:, :, bins != 0]) == 0

    # Independently round trip a clutter draw through the shared-frame sensing front end.
    rd = np.zeros(tx_grid.shape, dtype=complex)
    rd[list(CLUTTER_BINS)] = rows[0]
    delay_slow = np.fft.ifft(np.fft.ifftshift(rd, axes=1), axis=1, norm="ortho")
    received = np.fft.fft(delay_slow, axis=0, norm="ortho") * tx_grid
    projected = delay_slow - delay_slow.mean(axis=1, keepdims=True)
    np.testing.assert_allclose(rd_spectrum(received, tx_grid), rd, atol=1e-10, rtol=1e-12)
    np.testing.assert_allclose(mean_power(received), 1, atol=1e-12, rtol=0)
    np.testing.assert_allclose(mean_power(projected), retained, atol=1e-12, rtol=0)
    info = dict(sigma_bins=sigma_bins, sigma_m_s=sigma_bins * mvp["DELTA_V_M_S"],
                grid_rms_bins=rms_bins, grid_rms_m_s=rms_bins * mvp["DELTA_V_M_S"],
                clutter_retained_fraction=retained, clutter_db=CLUTTER_DB)
    return rows, info


def compare_width(mvp, cases, noises, detectors, clutter):
    zero, trim = noises[0].shape[1] // 2, mvp["TRAIN_HALF_WIDTH"]
    widths = np.array((mvp["DELTA_R_M"], mvp["DELTA_V_M_S"]))
    range_axis, velocity_axis = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    clutter_ranges = list(CLUTTER_BINS)
    common = np.zeros(noises[0].shape, dtype=bool)
    common[trim:-trim, trim:-trim] = True
    common[:, zero] = False
    near = common & (abs(np.arange(common.shape[1]) - zero) <= trim)
    local = near[clutter_ranges]
    cuts = len(noises) * np.array([common.sum(), near.sum(), local.sum()])
    false_alarms = np.zeros((len(METHODS), len(cuts)), dtype=int)
    # Paired histories are retained long enough to compute discordant detections.
    hits = np.zeros((len(cases), len(METHODS), len(noises), 5), dtype=bool)
    scales = [np.sqrt(mean_power(case[3]) * 10**(CLUTTER_DB / 10)) for case in cases]

    for t, (noise, clutter_rows) in enumerate(zip(noises, clutter)):
        received = noise.copy()
        received[clutter_ranges] += scales[0] * clutter_rows
        power = abs(received)**2
        for j, detector in enumerate(detectors):
            if j:
                power[:, zero] = 0
            flags = detector(power)
            false_alarms[j] += (np.count_nonzero(flags & common), np.count_nonzero(flags & near),
                                np.count_nonzero(flags[clutter_ranges] & local))
        for i, ((_, truth, cells, clean, _), scale) in enumerate(zip(cases, scales)):
            received = clean + noise
            received[clutter_ranges] = clean[clutter_ranges] + scale * clutter_rows + noise[clutter_ranges]
            power = abs(received)**2
            for j, detector in enumerate(detectors):
                if j:
                    power[:, zero] = 0
                flags = detector(power)
                peaks = strongest_peaks(power, flags)
                labels = [associate((range_axis[r], velocity_axis[v]), truth, widths) for r, v in peaks]
                main_nearest, weak_nearest = flags[tuple(cells[:2].T)]
                hits[i, j, t] = (MAIN in labels, WEAK in labels, main_nearest, weak_nearest,
                                  any(r in clutter_ranges for r, _ in peaks))
    return hits, false_alarms, cuts


def paired_result(current, reference):
    gained = np.count_nonzero(current & ~reference)
    lost = np.count_nonzero(reference & ~current)
    p = binomtest(lost, gained + lost, p=0.5, alternative="greater").pvalue if gained + lost else 1.0
    return gained, lost, p


def plot_results(metrics, noise):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    labels = ("CA-CFAR", "Average Removal + CA-CFAR")
    for i, method in enumerate(METHODS):
        for j, group in enumerate(TARGET_GROUPS):
            points = [row for row in metrics if row["method"] == method and row["target_group"] == group]
            ax = axes.flat[0 if j == 0 else 1]
            label = labels[i] if j == 0 else f"{labels[i]}, {points[0]['main_speed_m_s']:.3f} m/s"
            ax.plot([row["sigma_m_s"] for row in points], [100 * row["main_pd"] for row in points],
                    marker="o" if j < 2 else "^", markersize=3, linestyle="--" if j == 2 else "-",
                    color=f"C{i}", label=label)
        for k, cells in enumerate(("common_nonzero", "at_clutter_ranges_near_zero")):
            points = [row for row in noise if row["background"] == "clutter_and_noise"
                      and row["method"] == method and row["cells"] == cells]
            axes.flat[2+k].plot([row["sigma_m_s"] for row in points], [100 * row["pfa"] for row in points],
                               marker="o", markersize=3, color=f"C{i}", label=labels[i])
    for ax, title in zip(axes.flat, ("Main target at 25 m/s", "Fixed slow targets",
                                    "False alarms across common cells", "False alarms at clutter ranges near DC")):
        ax.set(title=title, xlabel="Clutter Doppler spread (velocity sigma, m/s)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
    for ax in axes[0]:
        ax.set(ylabel="Main target detection (%)", ylim=(0, 105))
    for ax in axes[1]:
        ax.set(ylabel="False alarm rate per cell (%)")
    axes[1, 0].set_yscale("log")
    axes[1, 0].axhline(0.01, color="0.4", linestyle=":", linewidth=1)
    fig.savefig(OUTPUT_DIR / "isac_clutter_spread_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    trials = mvp["N_TRIALS"]
    tx_grid = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    detectors = (mvp["cfar_detections"], projected_detector(mvp, shape))
    noise_rows = [dict(background="noise_only", sigma_bins="", sigma_m_s="", grid_rms_bins="",
                       grid_rms_m_s="", clutter_retained_fraction="", clutter_db="", **row)
                  for row in verify_noise(mvp, tx_grid, detectors)]
    with (OUTPUT_DIR / "isac_average_removal_noise.csv").open(encoding="utf-8", newline="") as source:
        for row, old in zip(noise_rows, csv.DictReader(source), strict=True):
            assert row["method"] == old["method"] and row["cells"] == old["cells"]
            assert row["cuts"] == int(old["cuts"]) and row["false_alarms"] == int(old["false_alarms"])
    static = static_clutter(mvp, tx_grid, mvp["ofdm_transmit"](tx_grid))
    static_rows = static[list(CLUTTER_BINS), shape[1] // 2]
    phases = np.exp(1j * rng(mvp, CLUTTER_PHASE_KEY).uniform(-np.pi, np.pi, (trials, len(CLUTTER_BINS), shape[1])))
    phases[:, :, shape[1] // 2] = 1
    gen = rng(mvp, SENSING_KEY)
    noise_std = abs(mvp["ALPHA"]) * np.sqrt(10**(-SENSING_SNR_DB / 10))
    noises = [rd_spectrum(noise_std * mvp["complex_noise"](gen, shape), tx_grid) for _ in range(trials)]
    cases = []
    for velocity in (25.0, 0.5 * mvp["DELTA_V_M_S"], mvp["DELTA_V_M_S"]):
        case, = (case for case in build_scenarios(mvp, tx_grid, velocity)
                 if case[0]["delta_velocity_bins"] == 6)
        cases.append(case)
    with (OUTPUT_DIR / "isac_average_removal_metrics.csv").open(encoding="utf-8", newline="") as source:
        archived = {(float(row["primary_speed_m_s"]), row["method"]): row for row in csv.DictReader(source)
                    if row["clutter_db"] == "3" and row["delta_velocity_bins"] == "6"}

    metrics = []
    for sigma in SIGMA_BINS:
        clutter, info = clutter_spectrum(mvp, tx_grid, phases, sigma, static_rows)
        hits, false_alarms, cuts = compare_width(mvp, cases, noises, detectors, clutter)
        if sigma == 0:
            baseline = hits.copy()
        for j, method in enumerate(METHODS):
            for k, cells in enumerate(("common_nonzero", "nonzero_within_five_bins", "at_clutter_ranges_near_zero")):
                count = false_alarms[j, k]
                noise_rows.append(dict(background="clutter_and_noise", **info, method=method, cells=cells,
                                       frames=trials, cuts=cuts[k], false_alarms=count, pfa=count / cuts[k],
                                       design_pfa=mvp["P_FA_DESIGN"]))
            for i, (group, (meta, *_)) in enumerate(zip(TARGET_GROUPS, cases)):
                main, weak, main_nearest, weak_nearest, clutter_range = hits[i, j].T
                main_frames, weak_frames = main.sum(), weak.sum()
                if sigma == 0:
                    old = archived[meta["velocity_m_s"], method]
                    for value, key in ((main_frames, "main_detected_frames"), (weak_frames, "weak_detected_frames"),
                                       (main_nearest.sum(), "main_nearest_frames"),
                                       (weak_nearest.sum(), "weak_nearest_frames")):
                        assert value == int(old[key]), (group, method, key, value, old[key])
                gained, lost, p = paired_result(main, baseline[i, j, :, 0])
                loss = (lost - gained) / trials
                metrics.append(dict(
                    **info, target_group=group, method=method, main_speed_m_s=meta["velocity_m_s"],
                    weak_speed_m_s=meta["weak_velocity_m_s"], frames=trials, main_detected_frames=main_frames,
                    weak_detected_frames=weak_frames, main_pd=main_frames / trials, weak_pd=weak_frames / trials,
                    main_nearest_frames=main_nearest.sum(), weak_nearest_frames=weak_nearest.sum(),
                    main_gained_vs_zero_frames=gained, main_lost_vs_zero_frames=lost, main_pd_loss_vs_zero=loss,
                    paired_loss_p=p, exceeds_loss_rule=loss >= MIN_PD_LOSS and p < 0.05,
                    main_this_method_only_frames=(main & ~hits[i, 1-j, :, 0]).sum(),
                    weak_this_method_only_frames=(weak & ~hits[i, 1-j, :, 1]).sum(),
                    clutter_range_candidate_frames=clutter_range.sum(),
                ))
        print(f"sigma {sigma:g} bins, retained {info['clutter_retained_fraction']:.2%} | "
              f"25 m/s detections {hits[0, :, :, 0].sum(axis=1).tolist()}", flush=True)
    for name, rows in (("metrics", metrics), ("false_alarms", noise_rows)):
        with (OUTPUT_DIR / f"isac_clutter_spread_{name}.csv").open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, noise_rows)


if __name__ == "__main__":
    main()
