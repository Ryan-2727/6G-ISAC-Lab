"""Stress the existing single-reference registration with path-dependent range shifts."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, projected_detector,
    random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_range_drift import local_masks, receive, shift_clutter
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, range_cases
from ofdm_isac_online_background import ClutterRegistration, METHODS, PHASES, WIDTHS, evaluate_false, evaluate_targets


OUTPUT_DIR = Path(__file__).resolve().parent
LADDER = (
    ("same_reference", (0.75, 0.50, 0.75)),
    ("gap_0125", (0.625, 0.50, 0.75)),
    ("gap_0250", (0.50, 0.50, 0.75)),
    ("gap_0375", (0.375, 0.50, 0.75)),
    ("gap_1125", (-0.375, 0.50, 0.75)),
    ("gap_1500", (-0.75, 0.50, 0.75)),
)
DIAGNOSTICS = (
    ("middle_reversed", (0.75, -0.75, 0.75)),
    ("negative_reference_matched", (-0.75, -0.50, -0.75)),
    ("negative_reference_opposed", (0.75, -0.50, -0.75)),
    ("common_positive", (0.75, 0.75, 0.75)),
    ("common_negative", (-0.75, -0.75, -0.75)),
    ("two_paths_opposed", (-0.75, -0.50, 0.75)),
    ("two_paths_opposed_mirror", (0.75, 0.50, -0.75)),
)


def shift_paths(lines, n_range, drifts):
    """Shift each complex path, then retain the shared applied total power per observation."""
    if len(set(drifts)) == 1:
        return shift_clutter(lines, n_range, drifts[0]), np.ones(len(lines))
    centers = np.asarray(CLUTTER_BINS) + drifts
    tones = np.exp(-2j*np.pi*np.outer(np.arange(n_range)/n_range, centers))
    basis = np.fft.ifft(tones, axis=0)
    np.testing.assert_allclose(np.sum(abs(basis)**2, axis=0), 1, atol=1e-12, rtol=0)
    shifted = np.einsum("rk,tkb->trb", basis, lines)
    before = np.sum(abs(lines)**2, axis=(1, 2))
    factors = np.sqrt(before / np.sum(abs(shifted)**2, axis=(1, 2)))
    shifted *= factors[:, None, None]
    np.testing.assert_allclose(np.sum(abs(shifted)**2, axis=(1, 2)), before, atol=1e-9, rtol=1e-12)
    # Independently rebuild one nonzero-Doppler column with individual circular fractional delays.
    b = lines.shape[2] // 2 + 1
    check = np.zeros(n_range, dtype=complex)
    k = np.arange(n_range) / n_range
    for row, drift, physical_line in zip(CLUTTER_BINS, drifts, lines[0, :, b], strict=True):
        direct = np.zeros(n_range, dtype=complex)
        direct[row] = physical_line
        check += np.fft.ifft(np.fft.fft(direct) * np.exp(-2j*np.pi*k*drift))
    np.testing.assert_allclose(shifted[0, :, b], check * factors[0], atol=1e-10, rtol=1e-12)
    return shifted, factors


def independent_masks(mvp, shape, drifts):
    fixed = local_masks(mvp, shape, 0)
    moved = np.floor(np.asarray(CLUTTER_BINS) + drifts + 0.5).astype(int)
    band = np.any(abs(np.arange(shape[0])[:, None] - moved) <= 1, axis=1)
    # A CUT shared by two moving range bands appears only once in their union.
    return (*fixed[:-1], fixed[1] & band[:, None])


def verify_common(sigma, drift, metrics, false_alarms):
    for name, rows, keys in (
        ("metrics", metrics, ("target_group", "target_offset_bins", "phase", "method")),
        ("false_alarms", false_alarms, ("phase", "method", "cells")),
    ):
        with (OUTPUT_DIR / f"isac_online_background_{name}.csv").open(encoding="utf-8", newline="") as source:
            reference = {tuple(row[k] for k in keys): row for row in csv.DictReader(source)
                         if float(row["sigma_bins"]) == sigma and float(row["drift_bins"]) == drift}
        for row in rows:
            old = reference[tuple(row[k] for k in keys)]
            numerical = (("confirmed_detected_frames", "raw_detected_frames", "removed_gate_frames")
                         if name == "metrics" else ("false_alarms", "cuts"))
            for key in numerical:
                assert row[key] == int(old[key]), (name, sigma, drift, key)
            if name == "metrics" and row["method"] == METHODS[-1]:
                np.testing.assert_allclose(row["absorption_max_db"], float(old["absorption_max_db"]), atol=1e-12, rtol=0)


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    labels = ("CA-CFAR", "Average Removal", "Fixed background", "Single-reference online")
    names = {name for name, _ in LADDER}
    for method, label in zip(METHODS, labels, strict=True):
        for ax, group in zip(axes[0], TARGET_GROUPS, strict=True):
            text = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                    and r["scenario"] in names and r["target_group"] == group
                    and r["target_offset_bins"] == "-1" and r["method"] == method]
            ax.plot([r["strongest_reference_gap_bins"] for r in text], [100*r["confirmed_pd"] for r in text],
                    "o-", label=label)
        rows = [r for r in false_alarms if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                and r["scenario"] in names and r["cells"] == "moving_clutter_range_bands" and r["method"] == method]
        axes[1, 0].plot([r["strongest_reference_gap_bins"] for r in rows], [100*r["pfa"] for r in rows], "o-", label=label)
    for group in TARGET_GROUPS:
        for offset in ("-1", "0"):
            rows = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late" and r["method"] == METHODS[-1]
                    and r["scenario"] in names and r["target_group"] == group and r["target_offset_bins"] == offset]
            if not rows:
                continue
            label = f"{rows[0]['main_speed_m_s']:.3f} m/s, {'adjacent' if offset == '-1' else 'co-located'}"
            axes[1, 1].plot([r["strongest_reference_gap_bins"] for r in rows], [r["absorption_max_db"] for r in rows],
                            "o-", label=label)
    axes[1, 1].axhline(1, color="0.4", linestyle=":")
    for ax, title, ylabel in zip(axes.flat, ("Initially adjacent, 1.004 m/s", "Initially adjacent, 2.008 m/s",
                                            "Local false alarms", "Target-induced map attenuation"),
                                 ("Confirmed detection (%)", "Confirmed detection (%)", "False alarms per cell (%)",
                                  "Maximum within late window (dB)"), strict=True):
        ax.set(title=title, xlabel="Strongest-path to reference drift gap (range bins)", ylabel=ylabel)
        ax.grid(alpha=0.25)
    axes[1, 0].legend(fontsize=8)
    axes[1, 1].legend(fontsize=8)
    fig.suptitle("0.85 Doppler-bin spread · frames 65–120")
    fig.savefig(OUTPUT_DIR / "isac_independent_clutter_drift_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    trials = mvp["N_TRIALS"]
    tx = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    ca = mvp["cfar_detections"]
    detectors = (ca, projected_detector(mvp, shape), ca)
    static = static_clutter(mvp, tx, mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS), shape[1]//2]
    phases = random_phases(mvp, CLUTTER_PHASE_KEY, trials, shape[1])
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    gen = rng(mvp, SENSING_KEY)
    noises = [rd_spectrum(noise_std*mvp["complex_noise"](gen, shape), tx) for _ in range(trials)]
    fixed_targets = []
    for speed in (0.5, 1):
        case = accepted_case(mvp, tx, speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp, tx, case)
        fixed_targets.append((weak, np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10)),
                              [(info["separation_label"], truth, clean) for info, truth, clean in scenes
                               if info["separation_label"] in ("-1", "0")]))
    scale = np.sqrt(mean_power(accepted_case(mvp, tx, 25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp, tx, static, scale, noise_std)
    reg = ClutterRegistration(fixed)
    assert reg.rows[2] == CLUTTER_BINS[-1]

    metrics, false_alarms = [], []
    for sigma in WIDTHS:
        lines, _ = clutter_spectrum(mvp, tx, phases, sigma, static)
        scenarios = (*LADDER, *DIAGNOSTICS) if sigma == 0.85 else LADDER
        for name, drifts in scenarios:
            clutter, factors = shift_paths(lines, shape[0], drifts)
            extra = dict(scenario=name, drift_36_bins=drifts[0], drift_39_bins=drifts[1],
                         drift_43_bins=drifts[2], strongest_reference_gap_bins=abs(drifts[0]-drifts[2]),
                         middle_reference_gap_bins=abs(drifts[1]-drifts[2]),
                         minimum_power_correction_db=20*np.log10(factors.min()),
                         maximum_power_correction_db=20*np.log10(factors.max()))
            background = np.array(list(receive(noises, clutter, scale)))
            false_rows = evaluate_false(background, fixed, detectors, reg, noise_std**2, PHASES,
                                        independent_masks(mvp, shape, drifts), sigma, drifts[2])
            del background
            target_rows = []
            for group, (weak, target_scale, scenes) in zip(TARGET_GROUPS, fixed_targets, strict=True):
                background = np.array(list(receive(noises, clutter, target_scale)))
                sample = background[:, reg.rows, reg.zero_column]
                target_rows.extend(evaluate_targets(mvp, background, weak, scenes, fixed, detectors, reg,
                                                     sample, noise_std**2, PHASES, sigma, drifts[2], group))
                del background
            if name.startswith("common_"):
                verify_common(sigma, drifts[2], target_rows, false_rows)
            metrics.extend(dict(row, **extra) for row in target_rows)
            false_alarms.extend(dict(row, **extra) for row in false_rows)
            print(f"Doppler sigma {sigma:.2f} | path drifts {drifts} | {name} complete", flush=True)
            del clutter
    for name, rows in (("metrics", metrics), ("false_alarms", false_alarms)):
        with (OUTPUT_DIR / f"isac_independent_clutter_drift_{name}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, false_alarms)


if __name__ == "__main__":
    main()
