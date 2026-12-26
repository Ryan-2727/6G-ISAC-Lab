"""Phase 7B: replay registration tails, ablate storage stages, then validate mixed widths."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import sys
import time

import numpy as np

OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUTPUT.parent))
from ofdm_isac_fixed_point import (
    FixedTracker, RANGES, configs, prepare_replicate, spread_for_config, clutter_for_scenario,
    evaluation, read_csv, gen, compensated_samples, quantize, TAU_F99,
)
from summarize_fixed_point import is_primary, is_generalization, summary_rows


STAGES = tuple(RANGES)
PROMOTIONS = {f"{stage}20": (stage,) for stage in STAGES}
PROMOTIONS.update({
    "ema20": ("total_ema", "profile_ema"),
    "fit20": ("profile_ema", "template"),
    "ema_template20": ("total_ema", "profile_ema", "template"),
    "history16": tuple(stage for stage in STAGES if stage != "reference"),
    "template16": tuple(stage for stage in STAGES if stage != "template"),
    "profile16": tuple(stage for stage in STAGES if stage != "profile_ema"),
    "total16": tuple(stage for stage in STAGES if stage != "total_ema"),
})
PROFILES = {"16": dict.fromkeys(STAGES, 16), "20": dict.fromkeys(STAGES, 20)}
PROFILES.update({name: {stage: 20 if stage in promoted else 16 for stage in STAGES}
                 for name, promoted in PROMOTIONS.items()})


def storage(name):
    b = PROFILES[name]
    state_bits = 48*12*2*2*b["reference"] + 24*(b["total_ema"] + b["profile_ema"])
    coefficient_bits = 3*81*12*b["template"] + b["f_threshold"]
    # One 12-row, two-column I/Q buffer per intermediate, if stored simultaneously.
    intermediate_bits = 48*sum(b[s] for s in ("amplitude", "prediction", "residual"))
    return dict(state_bits=state_bits, coefficient_bits=coefficient_bits,
                persistent_bits=state_bits+coefficient_bits, intermediate_bits=intermediate_bits,
                packed_state_bytes=state_bits//8, packed_persistent_bytes=(state_bits+coefficient_bits+7)//8)


def sequence_key(r):
    return (int(r["replicate"]), float(r["coherence"]), float(r["speed_bins"]), r["interpath_phase"],
            int(r["clutter_phase"]), r["scenario"], r["echo"], int(r["angle_deg"]))


def group_match(row, group):
    if group["scope"] == "primary_offset" and not is_primary(row):
        return False
    if group["scope"] == "generalization" and not is_generalization(row):
        return False
    fields = ("coherence", "speed_bins", "interpath_phase", "clutter_phase", "echo", "window")
    return int(row["replicate"]) == int(group["replicate"]) and all(row[k] == group[k] for k in fields)


def diagnosis_plan(archive):
    """Select every row in each previously failing replicate/configuration, including non-jump controls."""
    failed = []
    for rep in gen.REPLICATES:
        for row in summary_rows([r for r in archive if int(r["replicate"]) == rep]):
            if row["bits"] in ("16", "20") and row["scope"] != "primary_pooled" and not row["passes"]:
                failed.append(dict(replicate=rep, **row))
    assert sum(r["bits"] == "16" for r in failed) == 17
    assert sum(r["bits"] == "20" for r in failed) == 1
    selected = defaultdict(dict)
    for row in archive:
        if row["bits"] in ("16", "20") and any(group_match(row, g) for g in failed):
            selected[sequence_key(row)].setdefault(row["window"], {})[row["bits"]] = row
    assert all(set(by_width) == {"16", "20"} for windows in selected.values() for by_width in windows.values())
    # Trace the strongest error in each of the two baseline widths per affected replicate.
    trace_keys = set()
    for rep in {key[0] for key in selected}:
        for bits in ("16", "20"):
            candidates = [(float(by_width[bits]["shift_sq"]), key) for key, windows in selected.items()
                          if key[0] == rep for by_width in windows.values()]
            best, key = max(candidates)
            if best:
                trace_keys.add(key)
    return failed, selected, trace_keys


def float_profiles(reg, samples, variance, applied):
    """Recreate the unquantized causal EMA states for diagnostic score margins."""
    norm = samples / np.sqrt(variance)
    residual, _, _ = compensated_samples(norm)
    gated = np.where(applied, residual, norm)
    profile = reg.profile.copy()
    post = np.empty_like(norm.real)
    for t, value in enumerate(gated):
        profile = post[t] = (1-gen.ALPHA)*profile + gen.ALPHA*(abs(value)**2-1)
    return post


def fit_steps(reg, observation, start, score_bits=None):
    """Expose the exact two-pass coordinate-search scores, with optional score-rounding probe."""
    indices = start.copy()
    selected = reg.templates[np.arange(3), indices]
    profile = selected.sum(axis=0)
    steps = []
    for _ in range(2):
        for q in range(3):
            other = profile - selected[q]
            candidates = other + reg.templates[q]
            similarity = (candidates @ observation) / np.linalg.norm(candidates, axis=1)
            if score_bits:
                similarity = quantize(similarity, score_bits, 128)
            indices[q] = np.argmax(similarity)
            steps.append((q, similarity, int(indices[q])))
            selected[q] = reg.templates[q, indices[q]]
            profile = other + selected[q]
    return indices, steps


def trace_error(reg, fixed, samples, variance, h0, a0, h, a, trace, context):
    delta = abs(gen.SHIFT_GRID[h] - gen.SHIFT_GRID[h0])
    if not np.any(delta):
        return None
    # Analyze the first diverging coordinate and the most divergent frame separately.
    fp = float_profiles(reg, samples, variance, a0)
    first = int(np.flatnonzero(np.any(h != h0, axis=1))[0])
    peak = int(np.unravel_index(np.argmax(delta), delta.shape)[0])
    obs0, obs = fp[first-1].min(axis=1), trace["profile"][first-1].min(axis=1)
    start = h0[first-1]
    f, fsteps = fit_steps(reg, obs0, start)
    q, qsteps = fit_steps(fixed.reg, obs, start)
    np.testing.assert_array_equal(f, h0[first])
    np.testing.assert_array_equal(q, h[first])
    for (path, scores, ix), (_, scores_q, jx) in zip(fsteps, qsteps):
        if ix != jx:
            margin = float(scores[ix]-scores[jx])
            relative = margin/max(abs(float(scores[ix])), 1e-12)
            reversal = float(scores_q[jx]-scores_q[ix])
            break
    else:
        raise AssertionError("Diverging fit has no diverging coordinate")
    peak_restarted = fixed.reg.fit(trace["profile"][peak-1].min(axis=1), h0[peak-1])
    score16, _ = fit_steps(reg, obs0, start, score_bits=16)
    score20, _ = fit_steps(reg, obs0, start, score_bits=20)
    return dict(**context, bits=fixed.bits, first_divergence_frame=first, worst_frame=peak,
                first_path=path, float_choice_bins=gen.SHIFT_GRID[ix], fixed_choice_bins=gen.SHIFT_GRID[jx],
                float_margin=margin, float_relative_margin=relative, fixed_reversal_margin=reversal,
                min_profile_rmse=float(np.sqrt(np.mean((obs-obs0)**2))),
                template_rmse=float(np.sqrt(np.mean((fixed.reg.templates-reg.templates)**2))),
                earlier_gate_flips=int(np.count_nonzero(a[:first]!=a0[:first])),
                max_shift_bins=float(delta.max()), peak_restart_matches_float=bool(np.array_equal(peak_restarted,h0[peak])),
                first_fit_score16_changed=bool(np.any(score16!=f)), first_fit_score20_changed=bool(np.any(score20!=f)))


def diagnose_rep(rep, directory, selected, trace_keys):
    base = gen._setup_base()
    reg, variance, scale = base["reg"], base["variance"], base["scale"]
    pair = reg.doppler_pair
    rr = reg.rows[:, None]
    noise, jitter, specs = prepare_replicate(base, rep, directory)
    noise_ref = noise[:, rr, pair]
    del noise
    trackers = {name: FixedTracker(reg, name, widths) for name, widths in PROFILES.items()}
    float_tracker = FixedTracker(reg, 0)
    result, traces = [], []
    remaining = set(selected)
    for rho, mult, phases, offset, _ in configs():
        prefix = (rep, rho, mult, "_".join(map(str, phases)), offset)
        needed = [key for key in selected if key[:5] == prefix]
        if not needed:
            continue
        weak, paths, phase, cycles, cell, target_scale, targets = specs[mult]
        target_pairs = {echo: target[:, rr, pair] for echo, target, _ in targets}
        spread = spread_for_config(base, jitter, rho, phases)
        for scenario, control in base["controls"].items():
            wanted = [key for key in needed if key[5] == scenario]
            if not wanted:
                continue
            clutter = clutter_for_scenario(base, spread, control, cycles, offset)
            start = clutter[0, cell[0], cell[1]]
            ref = clutter[:, rr, pair]
            del clutter
            without = target_scale*ref + noise_ref
            without += weak[rr, pair]
            for key in wanted:
                echo, angle = key[-2:]
                if echo == "empty":
                    samples = scale*ref + noise_ref
                else:
                    rotation = gen.rotation_for_angle(paths, phase, cell, start, angle)
                    samples = without + rotation*target_pairs[echo]
                h0, a0 = float_tracker.history(samples, variance)
                cache = {}
                context = dict(zip(("replicate", "coherence", "speed_bins", "interpath_phase", "clutter_phase",
                                    "scenario", "echo", "angle_deg"), key))
                for name, tracker in trackers.items():
                    diagnostic = {} if key in trace_keys and name in ("16", "20") else None
                    h, a = tracker.history(samples, variance, trace=diagnostic, fft_cache=cache)
                    if diagnostic is not None:
                        trace = trace_error(reg, tracker, samples, variance, h0, a0, h, a, diagnostic, context)
                        if trace is not None:
                            traces.append(trace)
                    for window, reference in selected[key].items():
                        w = gen.PHASES[window]
                        err = gen.SHIFT_GRID[h[w]] - gen.SHIFT_GRID[h0[w]]
                        row = dict(**context, window=window, configuration=name, shift_cells=err.size,
                                   shift_sq=float(np.sum(err**2)), shift_max=float(np.max(abs(err))),
                                   index_flips=int(np.count_nonzero(err)), gate_flips=int(np.count_nonzero(a[w]!=a0[w])),
                                   large_jump_cells=int(np.count_nonzero(abs(err)>=0.2)))
                        if name in reference:
                            old = reference[name]
                            for field in ("shift_cells", "index_flips", "gate_flips"):
                                assert row[field] == int(old[field]), (key, window, name, field, row[field], old[field])
                            for field in ("shift_sq", "shift_max"):
                                np.testing.assert_allclose(row[field], float(old[field]), atol=1e-12, rtol=0,
                                                           err_msg=str((key, window, name, field)))
                        result.append(row)
                remaining.remove(key)
        print(f"diagnosis rep {rep} rho={rho} speed={mult} offset={offset} phases={phases}: {len(needed)} sequences", flush=True)
    assert not remaining, remaining
    for spec in specs.values():
        for _, target, _ in spec[-1]:
            gen.close_memmap(target)
    gen.write_rows(directory / f"diagnosis_{rep}.csv", result)
    if traces:
        gen.write_rows(directory / f"trace_{rep}.csv", traces)
    return len(result)


def summarize_diagnosis(rows, failed):
    groups = []
    for group in failed:
        relevant = [r for r in rows if group_match(r, group)]
        for name in PROFILES:
            sub = [r for r in relevant if r["configuration"] == name]
            exposure = sum(int(r["shift_cells"]) for r in sub)
            rmse = np.sqrt(sum(float(r["shift_sq"]) for r in sub)/exposure)
            if name == group["bits"]:
                np.testing.assert_allclose(rmse, group["shift_rmse_bins"], rtol=0, atol=1e-12)
            fields = ("replicate", "scope", "coherence", "speed_bins", "interpath_phase", "clutter_phase", "echo", "window")
            groups.append(dict(**{k: group[k] for k in fields}, original_failed_width=group["bits"],
                               configuration=name, shift_cells=exposure, shift_rmse_bins=float(rmse),
                               max_shift_bins=max(float(r["shift_max"]) for r in sub),
                               large_jump_cells=sum(int(r["large_jump_cells"]) for r in sub), passes=bool(rmse<=0.025)))
    decisions = []
    for name in PROFILES:
        sub = [r for r in groups if r["configuration"] == name]
        unique = [r for r in rows if r["configuration"] == name]
        decisions.append(dict(configuration=name, **PROFILES[name], failed_known_groups=sum(not r["passes"] for r in sub),
                              max_group_rmse_bins=max(r["shift_rmse_bins"] for r in sub),
                              unique_window_rmse_bins=float(np.sqrt(sum(float(r["shift_sq"]) for r in unique)/sum(int(r["shift_cells"]) for r in unique))),
                              large_jump_cells=sum(int(r["large_jump_cells"]) for r in unique), **storage(name)))
    return groups, decisions


def prepare_targets(directory):
    directory.mkdir(parents=True, exist_ok=True)
    if not all((directory / f"v{v}_{t}.npy").exists() for v in (5,10,15) for t in ("fixed", "walk", "truth_walk", "truth_static")):
        gen.prepare_speed_targets(directory)


def diagnose(directory, workers):
    archive = read_csv(OUTPUT.parent / "isac_fixed_point_metrics.csv")
    failed, selected, trace_keys = diagnosis_plan(archive)
    reps = sorted({key[0] for key in selected})
    print(f"Selected {len(selected)} sequences, {sum(len(v) for v in selected.values())} windows, {len(failed)} failed groups", flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(diagnose_rep, rep, directory, {k:v for k,v in selected.items() if k[0]==rep}, trace_keys):rep for rep in reps}
        for job in as_completed(jobs):
            print(f"diagnosis rep {jobs[job]}: {job.result()} rows", flush=True)
    rows = [r for rep in reps for r in read_csv(directory/f"diagnosis_{rep}.csv")]
    traces = [r for rep in reps if (directory/f"trace_{rep}.csv").exists() for r in read_csv(directory/f"trace_{rep}.csv")]
    groups, ranking = summarize_diagnosis(rows, failed)
    gen.write_rows(OUTPUT / "mixed_precision_diagnosis_metrics.csv", rows)
    gen.write_rows(OUTPUT / "mixed_precision_diagnosis_groups.csv", groups)
    gen.write_rows(OUTPUT / "mixed_precision_diagnosis_ranking.csv", ranking)
    gen.write_rows(OUTPUT / "mixed_precision_fit_trace.csv", traces)
    for r in sorted(ranking, key=lambda r:(r["failed_known_groups"], r["max_group_rmse_bins"], r["persistent_bits"])):
        print(r["configuration"],r["failed_known_groups"],r["max_group_rmse_bins"],r["large_jump_cells"],r["packed_persistent_bytes"])


def gate_probe(directory, candidates):
    """Inspect the causal gate event preceding the largest uniform-20 registration tail."""
    archive = read_csv(OUTPUT.parent / "isac_fixed_point_metrics.csv")
    worst = max((r for r in archive if r["bits"]=="20"), key=lambda r:float(r["shift_sq"]))
    rep, rho, mult, label, offset, scenario, echo, angle = sequence_key(worst)
    base = gen._setup_base()
    reg, variance = base["reg"], base["variance"]
    rr, pair = reg.rows[:,None], reg.doppler_pair
    noise, jitter, specs = prepare_replicate(base, rep, directory)
    weak, paths, phase, cycles, cell, scale, targets = specs[mult]
    spread = spread_for_config(base, jitter, rho, tuple(map(int,label.split("_"))))
    clutter = clutter_for_scenario(base, spread, base["controls"][scenario], cycles, offset)
    rotation = gen.rotation_for_angle(paths, phase, cell, clutter[0,cell[0],cell[1]], angle)
    samples = scale*clutter[:,rr,pair] + noise[:,rr,pair]
    samples += weak[rr,pair]
    samples += rotation*next(target[:,rr,pair] for name,target,_ in targets if name==echo)
    del noise, clutter

    h0, a0 = FixedTracker(reg,0).history(samples,variance)
    norm = samples/np.sqrt(variance)
    _, coherence, slopes = compensated_samples(norm)
    total = reg.profile+1
    post = np.empty_like(norm.real)
    for t in range(len(norm)):
        total = post[t] = (1-gen.ALPHA)*total + gen.ALPHA*abs(norm[t])**2
    states = {"0":(h0,a0,post,coherence,slopes,TAU_F99)}
    for name in ("16","20",*candidates):
        tracker = FixedTracker(reg,name,PROFILES[name])
        trace = {}
        h,a = tracker.history(samples,variance,trace=trace)
        states[name] = (h,a,trace["total"],trace["applied"],trace["slopes"],tracker.tau)
    h20,a20,*_ = states["20"]
    first = int(np.flatnonzero(np.any(h20!=h0,axis=1))[0])
    prior = np.argwhere(a20[:first]!=a0[:first])
    assert len(prior), "Largest uniform-20 jump had no preceding effective-compensation difference"
    rows = []
    for t,r,b in prior:
        for name,(h,a,ema,applied,slope,tau) in states.items():
            power = np.maximum(ema[t-1,r],1e-6)
            ratio = float(power[b]/power[1-b])
            rows.append(dict(replicate=rep, coherence=rho, speed_bins=mult, interpath_phase=label,
                             clutter_phase=offset, scenario=scenario, echo=echo, angle_deg=angle, configuration=name,
                             frame=int(t), range_bin=int(reg.rows[r]), doppler_bin=int(pair[b]-base["center"]),
                             ema_selected=float(power[b]), ema_opposite=float(power[1-b]), ratio=ratio,
                             f_threshold=tau, f_margin=ratio-tau, symmetry_open=bool(ratio>tau),
                             coherence_applied=bool(applied[t,r,b]), fft_slope_cycles=float(slope[t,r,b]),
                             effective_compensation=bool(a[t,r,b]), following_registration_max_error_bins=float(np.max(abs(gen.SHIFT_GRID[h[t+1]]-gen.SHIFT_GRID[h0[t+1]])))))
    gen.write_rows(OUTPUT / "mixed_precision_gate_probe.csv", rows)
    for spec in specs.values():
        for _,target,_ in spec[-1]:
            gen.close_memmap(target)


def full_run(directory, workers, candidates):
    gate_probe(directory, candidates)
    names = (0, *candidates)
    widths = {name: PROFILES[name] for name in candidates}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(evaluation, rep, directory, "all", names, widths):rep for rep in gen.REPLICATES}
        for job in as_completed(jobs):
            print(f"full rep {jobs[job]}: {job.result()} rows", flush=True)
    rows = [r for rep in gen.REPLICATES for r in read_csv(directory/f"metrics_{rep}.csv")]
    numeric = [r for rep in gen.REPLICATES for r in read_csv(directory/f"numeric_{rep}.csv")]
    gen.write_rows(OUTPUT / "mixed_precision_replay_metrics.csv", rows)
    gen.write_rows(OUTPUT / "mixed_precision_replay_numeric.csv", numeric)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("diagnose", "full"))
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--candidates", nargs="+", choices=PROMOTIONS)
    args = parser.parse_args()
    directory = OUTPUT / "work"
    prepare_targets(directory)
    start = time.perf_counter()
    if args.stage == "diagnose":
        diagnose(directory, args.workers)
    else:
        if not args.candidates:
            parser.error("full requires --candidates chosen from diagnosis")
        full_run(directory, args.workers, args.candidates)
    print(f"{args.stage} elapsed seconds: {time.perf_counter()-start:.2f}", flush=True)


if __name__ == "__main__":
    main()
