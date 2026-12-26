"""Move the test clutter in range while the targets and empty-scene calibration stay fixed."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    ALL_METHODS, CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, REGIONS, SENSING_KEY,
    SENSING_SNR_DB, background_gain, clutter_spectrum, evaluation_masks, load_mvp, create_mvp_model,
    mean_power, plt, projected_detector, random_phases, rd_spectrum, rng, scored_maps, static_clutter,
)
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases, select_peaks


OUTPUT_DIR = Path(__file__).resolve().parent
WIDTHS = (0.75, 0.85, 1.0)
DRIFTS = (-1, -0.75, -0.5, -0.375, -0.25, -0.125, 0, 0.125, 0.25, 0.375, 0.5, 0.75, 1)
FIXED_OFFSETS = ("-1", "0")
DRIFT_REGIONS = (*REGIONS, "fixed_clutter_range_bands", "moving_clutter_range_bands")


def shift_clutter(rows, n_range, drift):
    """Change only the delay via a unitary phase ramp on the original tone grid."""
    centers = np.asarray(CLUTTER_BINS) + drift
    tones = np.exp(-2j * np.pi * np.outer(np.arange(n_range) / n_range, centers))
    basis = np.fft.ifft(tones, axis=0)
    np.testing.assert_allclose(basis.conj().T @ basis, np.eye(len(centers)), atol=1e-12, rtol=0)
    if float(drift).is_integer():
        # Use exact integer shifts to match the archived zero-drift control.
        shifted = np.zeros((len(rows), n_range, rows.shape[2]), dtype=complex)
        shifted[:, centers.astype(int)] = rows
    else:
        shifted = np.einsum("rk,tkb->trb", basis, rows)
    np.testing.assert_allclose(np.sum(abs(shifted)**2, axis=(1, 2)), np.sum(abs(rows)**2, axis=(1, 2)),
                               atol=1e-9, rtol=1e-12)
    # Check a complex column against a direct fractional circular shift of the original profile.
    original = np.zeros(n_range, dtype=complex)
    b = rows.shape[2] // 2
    original[list(CLUTTER_BINS)] = rows[0, :, b]
    check = np.fft.ifft(np.fft.fft(original) * np.exp(-2j * np.pi * np.arange(n_range) * drift / n_range))
    np.testing.assert_allclose(shifted[0, :, b], check, atol=1e-10, rtol=1e-12)
    return shifted


def receive(noises, clutter, scale):
    return (noise + scale * echo for noise, echo in zip(noises, clutter, strict=True))


def local_masks(mvp, shape, drift):
    common, near, old_rows, old_dc = evaluation_masks(mvp, shape)
    nominal = np.asarray(CLUTTER_BINS)
    grid = np.arange(shape[0])[:, None]
    # Use a fixed three-row width per clutter path in both windows. A half-bin tie goes upward.
    moved = np.floor(nominal + drift + 0.5).astype(int)
    fixed_band = np.any(abs(grid - nominal) <= 1, axis=1)
    moving_band = np.any(abs(grid - moved) <= 1, axis=1)
    return common, near, old_rows, old_dc, near & fixed_band[:, None], near & moving_band[:, None]


def false_alarms_for_drift(noises, clutter, scale, gain, detectors, masks, sigma, drift, trials):
    counts = np.zeros((len(ALL_METHODS), len(masks)), dtype=int)
    for received in receive(noises, clutter, scale):
        for j, (_, flags) in enumerate(scored_maps(received, gain, detectors)):
            counts[j] += [np.count_nonzero(flags[mask]) for mask in masks]
    rows = []
    cuts = np.array([mask.sum() * trials for mask in masks])
    for j, method in enumerate(ALL_METHODS):
        for k, region in enumerate(DRIFT_REGIONS):
            valid = 0 if j == 1 and region == "zero_at_clutter_ranges" else cuts[k]
            count = counts[j, k]
            assert valid or not count
            rows.append(dict(sigma_bins=sigma, drift_bins=drift, method=method, cells=region,
                             frames=trials, cuts=valid, false_alarms=count, pfa=count / valid if valid else np.nan))
    return rows


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    labels = ("CA-CFAR", "Average Removal", "Background normalization")
    for j, (method, label) in enumerate(zip(ALL_METHODS, labels, strict=True)):
        for ax, group in zip(axes[0], TARGET_GROUPS, strict=True):
            points = [row for row in metrics if row["method"] == method and row["target_group"] == group
                      and row["sigma_bins"] == 0.85]
            for offset, line in (("-1", "-"), ("0", "--")):
                rows = [row for row in points if row["target_offset_bins"] == offset]
                ax.plot([row["drift_bins"] for row in rows], [100*row["confirmed_pd"] for row in rows],
                        marker=".", color=f"C{j}", linestyle=line, label=label if offset == "-1" else None)
        for ax, region in zip(axes[1], DRIFT_REGIONS[-2:], strict=True):
            points = [row for row in false_alarms if row["method"] == method and row["cells"] == region
                      and row["sigma_bins"] == 0.85]
            ax.plot([row["drift_bins"] for row in points], [100*row["pfa"] for row in points],
                    marker=".", color=f"C{j}", label=label)
    for ax, title in zip(axes.flat, ("Main target at 1.004 m/s", "Main target at 2.008 m/s",
                                    "Fixed calibration range windows", "Windows following clutter"), strict=True):
        ax.set(title=title, xlabel="Signed clutter range drift (bins)")
        ax.grid(alpha=0.25)
    for ax in axes[0]:
        ax.set(ylabel="Confirmed detection (%)", ylim=(0, 105))
    for ax in axes[1]:
        ax.set_ylabel("Local false alarms per cell (%)")
    axes[1, 0].legend(fontsize=8)
    fig.suptitle("0.85 Doppler-bin spread · solid: initially adjacent · dashed: initially co-located")
    fig.savefig(OUTPUT_DIR / "isac_clutter_range_drift_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    trials = mvp["N_TRIALS"]
    tx_grid = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    ca = mvp["cfar_detections"]
    detectors = (ca, projected_detector(mvp, shape), ca)
    static = static_clutter(mvp, tx_grid, mvp["ofdm_transmit"](tx_grid))
    static_rows = static[list(CLUTTER_BINS), shape[1] // 2]
    phases = random_phases(mvp, CLUTTER_PHASE_KEY, trials, shape[1])
    noise_std = abs(mvp["ALPHA"]) * np.sqrt(10**(-SENSING_SNR_DB / 10))
    gen = rng(mvp, SENSING_KEY)
    noises = [rd_spectrum(noise_std * mvp["complex_noise"](gen, shape), tx_grid) for _ in range(trials)]
    fixed_targets = []
    for speed in (0.5, 1):
        case = accepted_case(mvp, tx_grid, speed * mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp, tx_grid, case)
        fixed_targets.append((weak, np.sqrt(mean_power(case[3]) * 10**(CLUTTER_DB / 10)),
                              [scene for scene in scenes if scene[0]["separation_label"] in FIXED_OFFSETS]))
    fast = accepted_case(mvp, tx_grid, 25.0)
    calibration_scale = np.sqrt(mean_power(fast[3]) * 10**(CLUTTER_DB / 10))
    gain = background_gain(mvp, tx_grid, static_rows, calibration_scale, noise_std)
    with (OUTPUT_DIR / "isac_clutter_range_separation_metrics.csv").open(encoding="utf-8", newline="") as source:
        archived = {(float(r["sigma_bins"]), r["target_group"], r["separation_label"], r["method"]): r
                    for r in csv.DictReader(source)}
    with (OUTPUT_DIR / "isac_clutter_range_separation_false_alarms.csv").open(encoding="utf-8", newline="") as source:
        prior_false = {(float(r["sigma_bins"]), r["method"], r["cells"]): r for r in csv.DictReader(source)}

    metrics, false_alarms = [], []
    for sigma in WIDTHS:
        lines, _ = clutter_spectrum(mvp, tx_grid, phases, sigma, static_rows)
        for drift in DRIFTS:
            clutter = shift_clutter(lines, shape[0], drift)
            masks = local_masks(mvp, shape, drift)
            false_rows = false_alarms_for_drift(noises, clutter, calibration_scale, gain, detectors,
                                                masks, sigma, drift, trials)
            if not drift:
                for row in false_rows:
                    if row["cells"] in REGIONS:
                        old = prior_false[sigma, row["method"], row["cells"]]
                        assert row["cuts"] == int(old["cuts"]) and row["false_alarms"] == int(old["false_alarms"])
            false_alarms.extend(false_rows)
            for group, (weak, scale, scenes) in zip(TARGET_GROUPS, fixed_targets, strict=True):
                removed = select_peaks(receive(noises, clutter, scale), weak, gain, detectors, trials)
                for info, truth, clean in scenes:
                    peaks = select_peaks(receive(noises, clutter, scale), clean, gain, detectors, trials)
                    raw = associated_main(mvp, peaks, truth)
                    false_in_gate = associated_main(mvp, removed, truth)
                    confirmed = raw & ~false_in_gate
                    for j, method in enumerate(ALL_METHODS):
                        count = confirmed[j].sum()
                        row = dict(
                            sigma_bins=sigma, drift_bins=drift, drift_m=drift*mvp["DELTA_R_M"],
                            current_gap_m=info["separation_m"]-drift*mvp["DELTA_R_M"],
                            target_group=group, main_speed_m_s=truth[0, 1],
                            target_offset_bins=info["separation_label"], method=method, frames=trials,
                            raw_detected_frames=raw[j].sum(), target_removed_gate_frames=false_in_gate[j].sum(),
                            ambiguous_gate_frames=(raw[j] & false_in_gate[j]).sum(),
                            confirmed_detected_frames=count, confirmed_pd=count/trials,
                            excess_vs_best_baseline_frames=count-max(confirmed[0].sum(), confirmed[1].sum()),
                            only_vs_ca_frames=(confirmed[j] & ~confirmed[0]).sum(),
                            ca_only_frames=(~confirmed[j] & confirmed[0]).sum(),
                            only_vs_mean_frames=(confirmed[j] & ~confirmed[1]).sum(),
                            mean_only_frames=(~confirmed[j] & confirmed[1]).sum(),
                        )
                        if not drift:
                            old = archived[sigma, group, info["separation_label"], method]
                            for key in ("raw_detected_frames", "target_removed_gate_frames", "confirmed_detected_frames"):
                                assert row[key] == int(old[key]), (sigma, group, method, key)
                        metrics.append(row)
            print(f"Doppler sigma {sigma:.2f} | range drift {drift:+g} bins complete", flush=True)
            del clutter
    for name, rows in (("metrics", metrics), ("false_alarms", false_alarms)):
        with (OUTPUT_DIR / f"isac_clutter_range_drift_{name}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, false_alarms)


if __name__ == "__main__":
    main()
