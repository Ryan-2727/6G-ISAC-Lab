"""Decompose range-walk echo vs truth-gate grid changes on the paired Phase 6 archive."""

from collections import defaultdict
from functools import partial
import gc
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import ofdm_isac_phase_boundary_replicates as shared
from ofdm_isac_clutter_coherence import registrations
from ofdm_isac_clutter_initial_phase_replicates import (
    COHERENCES, PHASE_OFFSETS, PREFIX as FIXED_PREFIX, checkpoint, group_pairs,
)
from ofdm_isac_clutter_range_separation import associated_main
from ofdm_isac_coherence_midpoint import OUTPUT_DIR, paired_design, read_rows, write_rows
from ofdm_isac_initial_phase import ALL_METHODS, NEW, OLD, angle_rows, plt
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, gate_scores
from ofdm_isac_interframe_range_walk import PREFIX as WALK_PREFIX
from ofdm_isac_motion_scoring import SparseCFAR, gate_history, walk_truth, write_walk_target
from ofdm_isac_online_background import PHASES, peaks_for_score
from ofdm_isac_phase_cycle_replicates import GRID, REPLICATES
from ofdm_isac_phase_slope_guard import fit_histories


PREFIX = "isac_gate_decomposition"
CELLS = (
    ("fixed_static", "fixed", "static"),
    ("fixed_dynamic", "fixed", "dynamic"),
    ("walk_static", "walk", "static"),
    ("walk_dynamic", "walk", "dynamic"),
)


def prepare_targets(directory):
    """Build deterministic fixed-range and range-walk target echoes plus both truth histories."""
    mvp = {}
    exec(shared.load_mvp(), mvp)
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    tx = mvp["qpsk_map"](shared.rng(mvp, shared.DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    case = shared.accepted_case(mvp, tx, mvp["DELTA_V_M_S"])
    weak, scenes = shared.range_cases(mvp, tx, case)
    _, truth, full = next(s for s in scenes if s[0]["separation_label"] == "0")
    paths = shared.target_components(mvp, tx, truth, full - weak)
    phase, _ = shared.phase_history(mvp, FRAME_PERIOD_S, truth, mvp["N_TRIALS"])

    truths_walk = write_walk_target(mvp, tx, truth, paths, phase, directory / "walk_target.npy")
    truths_static = np.broadcast_to(truth, truths_walk.shape).copy()
    np.save(directory / "truth_walk.npy", truths_walk)
    np.save(directory / "truth_static.npy", truths_static)

    fixed_target = np.lib.format.open_memmap(
        directory / "fixed_target.npy", mode="w+", dtype=np.complex128, shape=(len(phase), *shape),
    )
    for t in range(len(phase)):
        fixed_target[t] = phase[t, 0] * paths[0] + phase[t, 1] * paths[1]
    fixed_target.flush()
    del fixed_target
    gc.collect()
    print(f"Prepared fixed & walk targets ({len(phase)} frames) and static/dynamic truth histories", flush=True)


def score_from_power(fit, power, base_fixed, index, buffer):
    """Bit-identical equivalent of fit.score(received, index, fixed_gain) using precomputed power."""
    np.copyto(buffer, base_fixed)
    if hasattr(fit, "gains"):
        buffer[:, fit.near] = power[:, fit.near] * fit.gains[index]
    elif not np.all(index == fit.center):
        buffer[:, fit.near] = power[:, fit.near] * fit.gain(index)
    return buffer


def _evaluate_one_pair(mvp, without, target, truths, rotations, fixed, detectors, regs, variance,
                       local, sparse, absent, static_no, check_angle):
    """Evaluate one (echo_target, scoring_truths) combination with unmodified history fitting."""
    single, reg = regs[0], regs[-1]
    r, b, power, gates = gate_history(mvp, truths, target, reg)
    weights = [gate_scores(fit, r, b, power, h) for fit, h in zip(regs, absent, strict=True)]
    reference = without[:, single.rows, single.zero_column]
    samples = without[:, reg.rows[:, None], reg.doppler_pair]
    target_ref = target[:, single.rows, single.zero_column]
    target_samples = target[:, reg.rows[:, None], reg.doppler_pair]
    tracks = []
    for _, rotation in rotations:
        fits, *_ = fit_histories(reg, samples + rotation * target_samples, variance)
        tracks.append((single.history(reference + rotation * target_ref, variance), *fits))
    penalty = np.array([[10 * np.log10(no / gate_scores(fit, r, b, power, on))
                         for no, fit, on in zip(weights, regs, h, strict=True)] for h in tracks])

    raw = np.zeros((len(rotations), len(ALL_METHODS), len(without)), dtype=bool)
    removed = np.zeros_like(raw)
    local_removed = np.zeros(raw.shape, dtype=int)
    buf = np.empty_like(fixed)

    def measure(score, gate, projected, t, probe, count_local):
        found = sparse.main_detected(score, gate, projected)
        count = sparse.flags(score, *local, projected).sum() if count_local else 0
        if probe:
            flags = detectors[1 if projected else 0](score)
            assert found == associated_main(mvp, peaks_for_score(score, flags), truths[t])
            if count_local:
                assert count == flags[local].sum()
        return found, count

    for w in PHASES.values():
        for t in range(*w.indices(len(without))):
            gate = gates[t]
            probe = check_angle is not None and t in (0, 23, 64, 119)
            no_power, no_proj, no_fixed = static_no[t]
            for j, score in enumerate((no_power, no_proj, no_fixed)):
                found, count = measure(score, gate, j == 1, t, probe, True)
                removed[:, j, t], local_removed[:, j, t] = found, count
            no_cache_single = {}
            no_cache_path = {}
            for i, (_, rotation) in enumerate(rotations):
                full = without[t] + rotation * target[t]
                yes_power = abs(full) ** 2
                yes_proj = yes_power.copy()
                yes_proj[:, sparse.zero] = 0
                yes_fixed = yes_power * fixed
                check = probe and (i == 0 or rotations[i][0] == check_angle)
                for j, score in enumerate((yes_power, yes_proj, yes_fixed)):
                    raw[i, j, t] = measure(score, gate, j == 1, t, check, False)[0]
                yes_cache_path = {}
                for j, (fit, h) in enumerate(zip(regs, tracks[i], strict=True), start=3):
                    idx = h[t]
                    if j == 3:
                        yes = score_from_power(fit, yes_power, yes_fixed, idx, buf)
                        if check:
                            np.testing.assert_array_equal(yes, fit.score(full, idx, fixed))
                        raw[i, j, t] = measure(yes, gate, False, t, check, False)[0]
                        key = int(idx)
                        if key not in no_cache_single or check:
                            no = score_from_power(fit, no_power, no_fixed, idx, buf)
                            if check:
                                np.testing.assert_array_equal(no, fit.score(without[t], idx, fixed))
                            no_cache_single[key] = measure(no, gate, False, t, check, True)
                        removed[i, j, t], local_removed[i, j, t] = no_cache_single[key]
                    else:
                        key = (int(idx[0]), int(idx[1]), int(idx[2]))
                        if key not in yes_cache_path or check:
                            yes = score_from_power(fit, yes_power, yes_fixed, idx, buf)
                            if check:
                                np.testing.assert_array_equal(yes, fit.score(full, idx, fixed))
                            yes_cache_path[key] = measure(yes, gate, False, t, check, False)[0]
                        raw[i, j, t] = yes_cache_path[key]
                        if key not in no_cache_path or check:
                            no = score_from_power(fit, no_power, no_fixed, idx, buf)
                            if check:
                                np.testing.assert_array_equal(no, fit.score(without[t], idx, fixed))
                            no_cache_path[key] = measure(no, gate, False, t, check, True)
                        removed[i, j, t], local_removed[i, j, t] = no_cache_path[key]
    return list(angle_rows(rotations, raw, removed, penalty, local_removed, len(local[0])))


def measure_cross_angles(mvp, without, truth, paths, phase, rotations, fixed, detectors, regs, variance,
                         local, check_angle=None, *, fixed_target, walk_target, truths_static, truths_walk):
    """Evaluate both cross-conditions on the same noise/clutter stream."""
    single, reg = regs[0], regs[-1]
    np.testing.assert_allclose(fixed_target[0], phase[0, 0] * paths[0] + phase[0, 1] * paths[1], atol=1e-10, rtol=1e-12)
    np.testing.assert_allclose(walk_target[0], fixed_target[0], atol=1e-10, rtol=1e-12)
    np.testing.assert_array_equal(truths_static[0], truth)
    np.testing.assert_array_equal(truths_walk[0], truth)
    sparse = SparseCFAR(mvp, fixed.shape)
    absent, _, _ = registrations(without, None, reg, single, variance)
    static_no = {}
    for w in PHASES.values():
        for t in range(*w.indices(len(without))):
            p = abs(without[t]) ** 2
            proj = p.copy()
            proj[:, sparse.zero] = 0
            static_no[t] = (p, proj, p * fixed)

    for label, target, truths in (
        ("fixed_dynamic", fixed_target, truths_walk),
        ("walk_static", walk_target, truths_static),
    ):
        for row in _evaluate_one_pair(
            mvp, without, target, truths, rotations, fixed, detectors, regs, variance,
            local, sparse, absent, static_no, check_angle,
        ):
            yield dict(condition=label, **row)


def close_memmap(arr):
    mm = getattr(arr, "_mmap", None)
    if mm is not None:
        mm.close()


def measure_cross_gates(offset, rho, groups, directory):
    """Run both cross-conditions for the requested (offset, rho, groups) slice."""
    fixed_target = np.load(directory / "fixed_target.npy", mmap_mode="r")
    walk_target = np.load(directory / "walk_target.npy", mmap_mode="r")
    truths_static = np.load(directory / "truth_static.npy")
    truths_walk = np.load(directory / "truth_walk.npy")
    evaluator = partial(
        measure_cross_angles,
        fixed_target=fixed_target,
        walk_target=walk_target,
        truths_static=truths_static,
        truths_walk=truths_walk,
    )

    def keep_group(rep, metrics, false_alarms):
        assert not false_alarms  # Target-free inputs do not depend on echo or truth gate.
        for label in ("fixed_dynamic", "walk_static"):
            rows = [{k: v for k, v in r.items() if k != "condition"} for r in metrics if r["condition"] == label]
            write_rows(checkpoint(directory, label, offset, rho, rep), rows)
        print(f"Cross-gates | offset {offset} deg | coherence {rho} | group {rep} saved", flush=True)

    try:
        shared.measure_replicates(
            GRID, groups, keep_group, coherence=rho, clutter_initial_phase_deg=offset,
            include_false_alarms=False, angle_evaluator=evaluator,
        )
    finally:
        close_memmap(fixed_target)
        close_memmap(walk_target)
        del fixed_target, walk_target
        gc.collect()


def _load_archived_metrics(prefix):
    rows = read_rows(OUTPUT_DIR / f"{prefix}_metrics.csv", "metrics")
    for row in rows:
        row["clutter_initial_phase_deg"] = int(row["clutter_initial_phase_deg"])
    return rows


def _load_archived_false_alarms():
    rows = read_rows(OUTPUT_DIR / f"{FIXED_PREFIX}_false_alarms.csv", "false_alarms")
    for row in rows:
        row["clutter_initial_phase_deg"] = int(row["clutter_initial_phase_deg"])
    return rows


def _row_key(row):
    return (
        int(row["clutter_initial_phase_deg"]),
        row["coherence"],
        row["replicate"],
        row["scenario"],
        row["relative_phase_deg"],
        row["phase"],
        row["method"],
    )


def plot_decomposition(groups):
    """Plot 2x2 factorial gate-vs-echo decomposition across clutter offsets and coherences."""
    figure, axes = plt.subplots(2, 2, figsize=(12.2, 7.6), layout="constrained")
    offset_pos = np.arange(len(PHASE_OFFSETS))

    def cell_advantage(metric, cell_col, offset):
        by_rep = defaultdict(dict)
        for r in groups:
            if (r["clutter_initial_phase_deg"] == offset and r["metric"] == metric
                    and r["phase"] == "late" and r["method"] in (OLD, NEW)):
                by_rep[r["replicate"]][r["method"]] = r[cell_col]
        vals = []
        for rep in REPLICATES:
            # Positive means phase-slope guard improves over original history guard.
            diff = by_rep[rep][NEW] - by_rep[rep][OLD]
            vals.append(-diff if metric == "target_attenuation" else diff)
        return np.array(vals, dtype=float)

    configs = (
        (axes[0, 0], "confirmed_detection", "0925", "Confirmed detection adv. (ρ = 0.925)", "Frames gained vs history guard / 2,688"),
        (axes[0, 1], "confirmed_detection", "100", "Confirmed detection adv. (ρ = 1.00)", "Frames gained vs history guard / 2,688"),
        (axes[1, 0], "target_attenuation", "0925", "Mis-absorption reduction (ρ = 0.925)", "Frames reduced vs history guard / 2,688"),
        (axes[1, 1], "target_attenuation", "100", "Mis-absorption reduction (ρ = 1.00)", "Frames reduced vs history guard / 2,688"),
    )
    series = (
        ("fixed_static", "Fixed echo + Static gate", "C0", "o-"),
        ("fixed_dynamic", "Fixed echo + Dynamic gate", "C1", "s--"),
        ("walk_static", "Walk echo + Static gate", "C2", "^--"),
        ("walk_dynamic", "Walk echo + Dynamic gate", "C3", "D-"),
    )
    for ax, metric, rho_tag, title, ylabel in configs:
        for cell, label, color, style in series:
            col = f"{cell}_{rho_tag}"
            samples = np.array([cell_advantage(metric, col, offset) for offset in PHASE_OFFSETS])
            ax.fill_between(offset_pos, samples.min(axis=1), samples.max(axis=1), color=color, alpha=0.10)
            ax.plot(offset_pos, np.median(samples, axis=1), style, color=color, label=label, linewidth=1.6)
        ax.axhline(0, color="0.35", linewidth=0.9)
        ax.set(title=title, xlabel="Clutter initial phase offset (degrees)", ylabel=ylabel,
               xticks=offset_pos, xticklabels=[f"{o}°" for o in PHASE_OFFSETS])
        ax.grid(axis="y", alpha=0.25)
    axes[0, 0].legend(fontsize=8, loc="best")
    figure.suptitle("Phase-slope guard minus history guard · 2×2 Echo × Gate decomposition · median and min–max (8 paired groups)")
    figure.savefig(OUTPUT_DIR / f"{PREFIX}_comparison.png", dpi=170)
    plt.close(figure)


def collect_decomposition(directory):
    """Merge cross-conditions with fixed/walk archives, verify invariants, and save summaries."""
    false_alarms = _load_archived_false_alarms()
    cells_metrics = {
        "fixed_static": _load_archived_metrics(FIXED_PREFIX),
        "walk_dynamic": _load_archived_metrics(WALK_PREFIX),
        "fixed_dynamic": [],
        "walk_static": [],
    }
    for label in ("fixed_dynamic", "walk_static"):
        ref_archive = cells_metrics["fixed_static" if label == "fixed_dynamic" else "walk_dynamic"]
        for offset in PHASE_OFFSETS:
            for rho in COHERENCES:
                ref_rows = [r for r in ref_archive if r["coherence"] == rho and r["clutter_initial_phase_deg"] == offset]
                new_rows = [r for rep in REPLICATES for r in read_rows(checkpoint(directory, label, offset, rho, rep), "metrics")]
                reference = paired_design(ref_rows, "metrics", rho)
                design = paired_design(new_rows, "metrics", rho)
                assert reference == design, (label, offset, rho)
                anchor = {key: float(row["rotation_deg"]) for key, row in zip(reference, ref_rows, strict=True)}
                for key, row in zip(design, new_rows, strict=True):
                    assert abs(float(row["rotation_deg"]) - anchor[key]) <= 1e-10
                cells_metrics[label].extend(dict(clutter_initial_phase_deg=offset, **r) for r in new_rows)

    # Gate change must leave current-target-removed local flags strictly invariant on the same echo.
    for echo_ref, echo_cross in (("fixed_static", "fixed_dynamic"), ("walk_dynamic", "walk_static")):
        ref_map = {_row_key(r): r for r in cells_metrics[echo_ref]}
        cross_map = {_row_key(r): r for r in cells_metrics[echo_cross]}
        assert ref_map.keys() == cross_map.keys()
        for k, r0 in ref_map.items():
            r1 = cross_map[k]
            assert r0["removed_local_flags"] == r1["removed_local_flags"], (echo_ref, echo_cross, k)
            assert r0["removed_local_cuts"] == r1["removed_local_cuts"], (echo_ref, echo_cross, k)
            assert r0["confirmed_detected_frames"] == int(r0["raw_detected_frames"]) - int(r0["ambiguous_frames"])
            assert r1["confirmed_detected_frames"] == int(r1["raw_detected_frames"]) - int(r1["ambiguous_frames"])
            assert 0 <= int(r1["ambiguous_frames"]) <= min(int(r1["raw_detected_frames"]), int(r1["removed_gate_frames"]))

    keys = ("clutter_initial_phase_deg", "metric", "phase", "method", "replicate", "exposure")
    grouped = {
        label: {tuple(r[k] for k in keys): r for r in group_pairs(dict(metrics=rows, false_alarms=false_alarms))}
        for label, rows in cells_metrics.items()
    }
    base_keys = grouped["fixed_static"].keys()
    for label in grouped:
        assert grouped[label].keys() == base_keys

    groups = []
    for key in sorted(base_keys):
        fs = grouped["fixed_static"][key]
        fd = grouped["fixed_dynamic"][key]
        ws = grouped["walk_static"][key]
        wd = grouped["walk_dynamic"][key]
        row = dict(zip(keys, key, strict=True))
        for tag, field in (("0925", "count_0925"), ("100", "count_100")):
            v_fs, v_fd, v_ws, v_wd = fs[field], fd[field], ws[field], wd[field]
            total = v_wd - v_fs
            gate_on_fixed = v_fd - v_fs
            gate_on_walk = v_wd - v_ws
            echo_on_static = v_ws - v_fs
            echo_on_dynamic = v_wd - v_fd
            interaction = gate_on_walk - gate_on_fixed
            assert interaction == echo_on_dynamic - echo_on_static
            assert 2 * total == (gate_on_fixed + gate_on_walk) + (echo_on_static + echo_on_dynamic)
            row.update({
                f"fixed_static_{tag}": v_fs,
                f"fixed_dynamic_{tag}": v_fd,
                f"walk_static_{tag}": v_ws,
                f"walk_dynamic_{tag}": v_wd,
                f"total_shift_{tag}": total,
                f"gate_on_fixed_{tag}": gate_on_fixed,
                f"gate_on_walk_{tag}": gate_on_walk,
                f"echo_on_static_{tag}": echo_on_static,
                f"echo_on_dynamic_{tag}": echo_on_dynamic,
                f"interaction_{tag}": interaction,
            })
        groups.append(row)

    # Build aggregate 2x2 summary across offsets (and pooled over all 4 offsets) for late phase.
    summary = []
    metrics_agg = ("confirmed_detection", "target_attenuation", "held_out_local_flags", "target_free_local_false_alarms")
    for metric in metrics_agg:
        methods = sorted({r["method"] for r in groups if r["metric"] == metric and r["phase"] == "late"})
        for scope_label, offsets in (*[(f"{o}", (o,)) for o in PHASE_OFFSETS], ("all_four", PHASE_OFFSETS)):
            for rho, tag in ((0.925, "0925"), (1.0, "100")):
                for method in methods:
                    sub = [r for r in groups if r["metric"] == metric and r["phase"] == "late"
                           and r["method"] == method and r["clutter_initial_phase_deg"] in offsets]
                    exp = sum(r["exposure"] for r in sub)
                    v_fs = sum(r[f"fixed_static_{tag}"] for r in sub)
                    v_fd = sum(r[f"fixed_dynamic_{tag}"] for r in sub)
                    v_ws = sum(r[f"walk_static_{tag}"] for r in sub)
                    v_wd = sum(r[f"walk_dynamic_{tag}"] for r in sub)
                    g_fix, g_walk = v_fd - v_fs, v_wd - v_ws
                    e_stat, e_dyn = v_ws - v_fs, v_wd - v_fd
                    tot = v_wd - v_fs
                    summary.append(dict(
                        scope=scope_label, coherence=rho, metric=metric, method=method, exposure=exp,
                        fixed_static=v_fs, fixed_dynamic=v_fd, walk_static=v_ws, walk_dynamic=v_wd,
                        total_shift=tot, gate_on_fixed=g_fix, gate_on_walk=g_walk,
                        echo_on_static=e_stat, echo_on_dynamic=e_dyn,
                        shapley_gate=0.5 * (g_fix + g_walk), shapley_echo=0.5 * (e_stat + e_dyn),
                        interaction=g_walk - g_fix,
                    ))

    write_rows(OUTPUT_DIR / f"{PREFIX}_fixed_dynamic_metrics.csv", cells_metrics["fixed_dynamic"])
    write_rows(OUTPUT_DIR / f"{PREFIX}_walk_static_metrics.csv", cells_metrics["walk_static"])
    write_rows(OUTPUT_DIR / f"{PREFIX}_groups.csv", groups)
    write_rows(OUTPUT_DIR / f"{PREFIX}_summary.csv", summary)
    plot_decomposition(groups)
    print(f"Saved {len(cells_metrics['fixed_dynamic'])} fixed_dynamic, {len(cells_metrics['walk_static'])} walk_static, "
          f"{len(groups)} group rows, {len(summary)} summary rows", flush=True)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        prepare_targets(directory)
        for offset in PHASE_OFFSETS:
            for rho in COHERENCES:
                measure_cross_gates(offset, rho, REPLICATES, directory)
        collect_decomposition(directory)


if __name__ == "__main__":
    main()
