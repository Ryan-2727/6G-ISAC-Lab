"""Protect per-path clutter fitting from persistent coherent targets."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_range_drift import DRIFT_REGIONS, receive
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_online_background import ABSORPTION_DB, PHASES, SHIFT_GRID, WIDTHS, peaks_for_score
from ofdm_isac_per_path_registration import (
    ALL_METHODS as BASELINES, PathRegistration, gate_weights, verify_tracking,
)


OUTPUT_DIR = Path(__file__).resolve().parent
NEW_METHOD = "history_guarded_per_path_ca_cfar"
METHODS = (*BASELINES, NEW_METHOD)
MIN_HISTORY = 16
HISTORY_LENGTH = 48
COHERENCE_GATE = 4


def protected_samples(samples):
    """Remove a persistent coherent estimate only from the background fitting input."""
    end = np.arange(len(samples))
    start = np.maximum(end-HISTORY_LENGTH, 0)
    count = (end-start)[:, None, None]
    power = abs(samples)**2
    zero = np.zeros_like(samples[:1])
    sums = np.concatenate((zero, np.cumsum(samples, axis=0)))
    energies = np.concatenate((zero.real, np.cumsum(power, axis=0)))
    mean = (sums[end]-sums[start])/np.maximum(count, 1)
    mean_power = (energies[end]-energies[start])/np.maximum(count, 1)
    coherent_power = abs(mean)**2
    variance = np.maximum(mean_power-coherent_power, 0)*count/np.maximum(count-1, 1)
    protect = (count >= MIN_HISTORY) & (count*coherent_power > COHERENCE_GATE*variance)
    return samples-np.where(protect, mean, 0), protect


def protected_history(reg, sample, variance):
    residual, protect = protected_samples(sample/np.sqrt(variance))
    return reg.history(residual, 1), protect


def verify_guard(reg):
    phases = np.resize(np.array([1, 1j, -1, -1j]), 96)
    clean = np.broadcast_to(phases[:, None, None], (96, len(reg.rows), 2)).copy()
    injected = clean.copy()
    injected[:, 0, 1] += 2+3j
    residual, mask = protected_samples(injected)
    assert not mask[:MIN_HISTORY].any()
    assert mask[HISTORY_LENGTH:, 0, 1].all() and not mask[HISTORY_LENGTH:, 0, 0].any()
    np.testing.assert_allclose(residual[HISTORY_LENGTH:], clean[HISTORY_LENGTH:], atol=1e-12, rtol=0)
    altered = injected.copy()
    altered[30:] *= 0.2
    original, _ = protected_history(reg, injected, 1)
    changed, _ = protected_history(reg, altered, 1)
    np.testing.assert_array_equal(original[:31], changed[:31])


def measure_targets(mvp, background, weak, scenes, fixed, reg, ca, variance):
    cells = np.ix_(reg.rows, reg.doppler_pair)
    sample = background[:, reg.rows[:, None], reg.doppler_pair]
    absent, _ = protected_history(reg, sample + weak[cells], variance)
    active = sorted({t for window in PHASES.values() for t in range(*window.indices(len(background)))})
    for offset, truth, clean in scenes:
        incoming = sample + clean[cells]
        ordinary = reg.history(incoming, variance)
        guarded, protect = protected_history(reg, incoming, variance)
        isolated = clean-weak
        penalty = 10*np.log10(gate_weights(mvp, truth, isolated, reg, absent) /
                              gate_weights(mvp, truth, isolated, reg, guarded))
        raw = np.zeros((2, len(background)), dtype=bool)
        removed = np.zeros_like(raw)
        for t in active:
            for j, history in enumerate((ordinary, guarded)):
                for signal, dst in ((clean, raw), (weak, removed)):
                    # Same-frame scoring removes the target while keeping the historic map fixed.
                    score = reg.score(background[t]+signal, history[t], fixed)
                    dst[j, t] = associated_main(mvp, peaks_for_score(score, ca(score)), truth)
        confirmed = raw & ~removed
        for phase, w in PHASES.items():
            estimate = SHIFT_GRID[guarded[w]]
            counts = [dict(raw_detected_frames=raw[j,w].sum(), removed_gate_frames=removed[j,w].sum(),
                           ambiguous_frames=(raw[j,w] & removed[j,w]).sum(),
                           confirmed_detected_frames=confirmed[j,w].sum()) for j in range(2)]
            yield offset, phase, counts, dict(
                guard_only_frames=(confirmed[1,w] & ~confirmed[0,w]).sum(),
                unguarded_only_frames=(~confirmed[1,w] & confirmed[0,w]).sum(),
                estimate_36_bins=estimate[:,0].mean(), estimate_39_bins=estimate[:,1].mean(),
                estimate_43_bins=estimate[:,2].mean(),
                absorption_mean_db=penalty[w].mean(), absorption_max_db=penalty[w].max(),
                absorption_gt_1db_frames=(penalty[w] > ABSORPTION_DB).sum(),
                protected_cell_updates=protect[w].sum(),
            )


def measure_false(background, fixed, reg, ca, variance, masks):
    samples = background[:, reg.rows[:, None], reg.doppler_pair]
    histories = reg.history(samples, variance), protected_history(reg, samples, variance)[0]
    for phase, w in PHASES.items():
        counts = np.zeros((2, len(masks)), dtype=int)
        for t in range(*w.indices(len(background))):
            for j, history in enumerate(histories):
                flags = ca(reg.score(background[t], history[t], fixed))
                counts[j] += [np.count_nonzero(flags[mask]) for mask in masks]
        yield phase, counts


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    labels = ("CA-CFAR", "Average Removal", "Fixed map", "Single reference", "Per path", "History guard")
    names = {name for name, _ in LADDER}
    for method, label in zip(METHODS, labels, strict=True):
        for ax, group in zip(axes[0], TARGET_GROUPS, strict=True):
            rows = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                    and r["scenario"] in names and r["target_group"] == group
                    and r["target_offset_bins"] == "-1" and r["method"] == method]
            ax.plot([r["strongest_reference_gap_bins"] for r in rows],
                    [100*r["confirmed_pd"] for r in rows], "o-", label=label)
        rows = [r for r in false_alarms if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                and r["scenario"] in names and r["cells"] == "moving_clutter_range_bands" and r["method"] == method]
        axes[1, 0].plot([r["strongest_reference_gap_bins"] for r in rows], [100*r["pfa"] for r in rows], "o-", label=label)
    for method, label in zip(METHODS[-2:], labels[-2:], strict=True):
        for offset, line in (("-1", "-"), ("0", "--")):
            rows = [r for r in metrics if r["sigma_bins"] == 0.85 and r["phase"] == "late"
                    and r["scenario"] in names and r["target_group"] == "half_bin"
                    and r["target_offset_bins"] == offset and r["method"] == method]
            axes[1,1].plot([r["strongest_reference_gap_bins"] for r in rows],
                           [float(r["absorption_max_db"]) for r in rows], marker="o",
                           linestyle=line, label=f"{label}, {'adjacent' if offset == '-1' else 'co-located'}")
    axes[1,1].axhline(ABSORPTION_DB, color="0.4", linestyle=":")
    for ax, title, ylabel in zip(axes.flat, ("Initially adjacent, 1.004 m/s", "Initially adjacent, 2.008 m/s",
                                            "Local false alarms", "Target-induced map attenuation, 1.004 m/s"),
                                 ("Confirmed detection (%)", "Confirmed detection (%)", "False alarms per cell (%)",
                                  "Maximum within late window (dB)"), strict=True):
        ax.set(title=title, xlabel="Strongest-path to reference drift gap (range bins)", ylabel=ylabel)
        ax.grid(alpha=0.25)
    axes[1,0].legend(fontsize=8)
    axes[1,1].legend(fontsize=8)
    fig.suptitle("0.85 Doppler-bin spread · frames 65–120")
    fig.savefig(OUTPUT_DIR / "isac_history_target_guard_comparison.png", dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    trials = mvp["N_TRIALS"]
    tx = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape,2), dtype=np.int8))
    ca = mvp["cfar_detections"]
    static = static_clutter(mvp, tx, mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS), shape[1]//2]
    phases = random_phases(mvp, CLUTTER_PHASE_KEY, trials, shape[1])
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    gen = rng(mvp, SENSING_KEY)
    noises = [rd_spectrum(noise_std*mvp["complex_noise"](gen, shape), tx) for _ in range(trials)]
    targets = []
    for speed in (0.5, 1):
        case = accepted_case(mvp, tx, speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp, tx, case)
        targets.append((weak, np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10)),
                        [(r["separation_label"], truth, clean) for r, truth, clean in scenes
                         if r["separation_label"] in ("-1", "0")]))
    scale = np.sqrt(mean_power(accepted_case(mvp, tx, 25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp, tx, static, scale, noise_std)
    reg = PathRegistration(fixed)
    verify_tracking(reg, noise_std)
    verify_guard(reg)
    with (OUTPUT_DIR / "isac_per_path_registration_metrics.csv").open(encoding="utf-8", newline="") as src:
        prior_pd = {(float(r["sigma_bins"]), r["scenario"], r["target_group"], r["target_offset_bins"], r["phase"], r["method"]): r
                    for r in csv.DictReader(src)}
    with (OUTPUT_DIR / "isac_per_path_registration_false_alarms.csv").open(encoding="utf-8", newline="") as src:
        prior_fa = {(float(r["sigma_bins"]), r["scenario"], r["phase"], r["cells"], r["method"]): r
                    for r in csv.DictReader(src)}

    metrics, false_alarms = [], []
    for sigma in WIDTHS:
        lines, _ = clutter_spectrum(mvp, tx, phases, sigma, static)
        for name, drifts in ((*LADDER, *DIAGNOSTICS) if sigma == 0.85 else LADDER):
            clutter, _ = shift_paths(lines, shape[0], drifts)
            common = dict(sigma_bins=sigma, scenario=name, drift_36_bins=drifts[0], drift_39_bins=drifts[1],
                          drift_43_bins=drifts[2], strongest_reference_gap_bins=abs(drifts[0]-drifts[2]))
            masks = independent_masks(mvp, shape, drifts)
            background = np.array(list(receive(noises, clutter, scale)))
            for phase, counts in measure_false(background, fixed, reg, ca, noise_std**2, masks):
                for k, cells in enumerate(DRIFT_REGIONS):
                    key = (sigma, name, phase, cells)
                    original = [prior_fa[(*key, method)] for method in BASELINES]
                    assert counts[0,k] == int(original[-1]["false_alarms"]), key
                    for r in original:
                        false_alarms.append(dict(**common, phase=phase, cells=cells, method=r["method"],
                                                 frames=int(r["frames"]), cuts=int(r["cuts"]),
                                                 false_alarms=int(r["false_alarms"]), pfa=float(r["pfa"])))
                    cuts, n = int(original[-1]["cuts"]), counts[1,k]
                    false_alarms.append(dict(**common, phase=phase, cells=cells, method=NEW_METHOD,
                                             frames=int(original[-1]["frames"]), cuts=cuts, false_alarms=n, pfa=n/cuts))
            del background
            for group, (weak, target_scale, scenes) in zip(TARGET_GROUPS, targets, strict=True):
                background = np.array(list(receive(noises, clutter, target_scale)))
                for offset, phase, (old, new), diagnostics in measure_targets(
                    mvp, background, weak, scenes, fixed, reg, ca, noise_std**2
                ):
                    key = (sigma, name, group, offset, phase)
                    original = [prior_pd[(*key, method)] for method in BASELINES]
                    assert all(value == int(original[-1][col]) for col, value in old.items()), key
                    last = original[-1]
                    setup = dict(**common, target_group=group, target_offset_bins=offset, phase=phase,
                                 main_speed_m_s=float(last["main_speed_m_s"]), frames=int(last["frames"]))
                    blank = dict.fromkeys(diagnostics, "")
                    for r in original:
                        counts = {col: int(r[col]) for col in new}
                        prior_diag = {k: r.get(k, "") for k in blank}
                        metrics.append(dict(**setup, method=r["method"], **counts,
                                            confirmed_pd=float(r["confirmed_pd"]), **prior_diag))
                    metrics.append(dict(**setup, method=NEW_METHOD, **new,
                                        confirmed_pd=new["confirmed_detected_frames"]/setup["frames"], **diagnostics))
                del background
            print(f"Doppler sigma {sigma:.2f} | {name} complete", flush=True)
            del clutter
    for name, rows in (("metrics", metrics), ("false_alarms", false_alarms)):
        with (OUTPUT_DIR / f"isac_history_target_guard_{name}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics, false_alarms)


if __name__ == "__main__":
    main()
