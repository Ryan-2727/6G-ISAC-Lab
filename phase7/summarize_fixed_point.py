"""Validate Phase 7A against archived Phase 6 metrics and summarize paired differences."""

from collections import defaultdict
import math

import numpy as np

from ofdm_isac_fixed_point import OUTPUT, ROOT, WIDTHS, RANGES, PROPOSED, read_csv, gen


COUNT_COLUMNS = ("frames", "cuts", "confirmed", "raw", "removed_gate", "absorbed", "local_flags",
                 "detection_lost", "detection_gained", "absorb_changed", "gate_flips", "gate_cells",
                 "index_flips", "shift_cells")
SUM_COLUMNS = ("shift_sq", "absorption_error_sq")
MAX_COLUMNS = ("shift_max", "absorption_error_max")


def main_key(r):
    return (int(r["replicate"]), float(r["coherence"]), int(r["clutter_phase"]), r["scenario"],
            r["echo"], int(r["angle_deg"]), r["window"])


def is_primary(r):
    return (float(r["coherence"]) in (0.925, 1.0) and float(r["speed_bins"]) == 1.0
            and r["interpath_phase"] == "0_0_0")


def is_generalization(r):
    return (int(r["clutter_phase"]) == 0 and r["window"] == "late"
            and int(r["angle_deg"]) in (-1, *gen.ANCHOR_ANGLES))


def verify_archives(rows):
    """Check every archived primary row and every replicate-level generalization count."""
    archive = ROOT / "phase6"
    float_rows = [r for r in rows if int(r["bits"]) == 0]
    actual = {main_key(r): r for r in float_rows if is_primary(r)}
    checked = 0
    for echo, suffix in (("fixed", "fixed_metrics"), ("walk", "walk_metrics"), ("empty", "false_alarms")):
        source = read_csv(archive / f"isac_symmetry_gated_guard_{suffix}.csv")
        for r in source:
            if r["method"] != PROPOSED:
                continue
            k = (int(r["replicate"]), float(r["coherence"]), int(r["clutter_initial_phase_deg"]), r["scenario"],
                 echo, int(r.get("relative_phase_deg", -1)), r["phase"])
            observed = actual.pop(k)
            fields = (("frames", "frames"), ("cuts", "cuts"), ("local_flags", "false_alarms")) if echo == "empty" else (
                ("frames", "frames"), ("cuts", "removed_local_cuts"), ("confirmed", "confirmed_detected_frames"),
                ("raw", "raw_detected_frames"), ("removed_gate", "removed_gate_frames"),
                ("absorbed", "absorption_gt_1db_frames"), ("local_flags", "removed_local_flags"))
            for x, y in fields:
                assert int(observed[x]) == int(r[y]), (k, x, observed[x], r[y])
            checked += 1
    assert not actual, len(actual)

    groups = defaultdict(lambda: defaultdict(int))
    for r in float_rows:
        if not is_generalization(r):
            continue
        k = (int(r["replicate"]), float(r["coherence"]), float(r["speed_bins"]), r["interpath_phase"])
        prefix = {"empty": "empty", "fixed": "fix", "walk": "wlk"}[r["echo"]]
        if prefix == "empty":
            fields = (("cuts", "empty_cuts"), ("local_flags", "empty_fa"))
        else:
            fields = tuple((x, f"{prefix}_{y}") for x, y in (("frames", "frames"), ("confirmed", "det"), ("absorbed", "abs"),
                                                               ("cuts", "loc_cuts"), ("local_flags", "loc")))
        for field, dest in fields:
            groups[k][dest] += int(r[field])
    gen_checked = 0
    for suffix in ("coherence", "speed", "interpath_phase"):
        for r in read_csv(archive / f"isac_phase6_generalization_{suffix}.csv"):
            if r["method"] != PROPOSED:
                continue
            k = (int(r["replicate"]), float(r["coherence"]), float(r.get("speed_bins", 1.0)), r.get("interpath_label", "0_0_0"))
            for field, value in groups[k].items():
                if field in r:
                    assert int(r[field]) == value, (k, field, r[field], value)
            gen_checked += 1
    return checked, gen_checked


def summary_rows(rows):
    keys = ("coherence", "speed_bins", "interpath_phase", "clutter_phase", "echo", "window", "bits")
    groups = defaultdict(lambda: defaultdict(float))
    for r in rows:
        scopes = []
        if is_primary(r):
            scopes.append(("primary_offset", tuple(r[k] for k in keys)))
            pooled = tuple(r[k] if k != "clutter_phase" else "all" for k in keys)
            scopes.append(("primary_pooled", pooled))
        if is_generalization(r):
            scopes.append(("generalization", tuple(r[k] for k in keys)))
        for scope, key in scopes:
            a = groups[(scope, *key)]
            for k in COUNT_COLUMNS:
                a[k] += int(r[k])
            for k in SUM_COLUMNS:
                a[k] += float(r[k])
            for k in MAX_COLUMNS:
                a[k] = max(a[k], float(r[k]))

    result = []
    for k, a in groups.items():
        f = groups[(*k[:-1], "0")]
        frames, cuts = a["frames"], a["cuts"]
        assert frames == f["frames"] and cuts == f["cuts"]
        row = dict(zip(("scope", *keys), k))
        row.update({c: int(a[c]) for c in COUNT_COLUMNS})
        row.update(confirmed_pct=100*a["confirmed"]/frames, absorbed_pct=100*a["absorbed"]/frames,
                   local_flags_pct=100*a["local_flags"]/cuts,
                   confirmed_delta_pp=100*(a["confirmed"]-f["confirmed"])/frames,
                   absorbed_delta_pp=100*(a["absorbed"]-f["absorbed"])/frames,
                   local_flags_delta=int(a["local_flags"]-f["local_flags"]),
                   local_flags_delta_pp=100*(a["local_flags"]-f["local_flags"])/cuts,
                   local_flags_allowance=max(5, math.ceil(0.1*f["local_flags"])),
                   gate_flip_pct=100*a["gate_flips"]/a["gate_cells"],
                   shift_index_flip_pct=100*a["index_flips"]/a["shift_cells"],
                   shift_rmse_bins=math.sqrt(a["shift_sq"]/a["shift_cells"]),
                   shift_max_bins=a["shift_max"], absorption_rmse_db=math.sqrt(a["absorption_error_sq"]/frames),
                   absorption_max_error_db=a["absorption_error_max"])
        row["passes"] = (abs(row["confirmed_delta_pp"]) <= 1.0 and row["absorbed_delta_pp"] <= 1.0
                         and row["local_flags_delta"] <= row["local_flags_allowance"] and row["shift_rmse_bins"] <= 0.025)
        result.append(row)
    return result


def numeric_summary(rows):
    grouped = defaultdict(lambda: [0, 0., 0., 0, 0.])
    for r in rows:
        a = grouped[(int(r["bits"]), r["stage"])]
        a[0] += int(r["samples"])
        a[1] += float(r["squared_error"])
        a[2] = max(a[2], float(r["peak_error"]))
        a[3] += int(r["saturation"])
        a[4] += float(r["input_energy"])
    result = []
    for (bits, stage), (n, se, peak, sat, energy) in sorted(grouped.items()):
        limit = RANGES[stage]
        step = limit / (1 << (bits-1))
        if not sat:
            assert peak <= step / 2 + 1e-12, (bits, stage, peak, step)
        result.append(dict(bits=bits, stage=stage, signed_min=-limit, signed_max=limit-step,
                           fractional_bits=round(math.log2(1/step)), lsb=step,
                           samples=n, rmse=math.sqrt(se/n), peak_error=peak,
                           normalized_rmse=math.sqrt(se/energy), saturation=sat))
    return result


def decisions(rows, numeric):
    results = []
    for bits in WIDTHS:
        sub = [r for r in rows if int(r["bits"]) == bits and r["scope"] != "primary_pooled"]
        saturation = sum(r["saturation"] for r in numeric if r["bits"] == bits)
        fails = sum(not r["passes"] for r in sub)
        # 48 frames x 12 rows x 2 Doppler x I/Q + two 12x2 EMA arrays.
        state_words = 48*12*2*2 + 2*12*2
        word_bits = bits or 64
        results.append(dict(bits=bits, configurations=len(sub), failing_configurations=fails,
                            saturation=saturation, worst_abs_detection_delta_pp=max(abs(r["confirmed_delta_pp"]) for r in sub),
                            worst_absorption_increase_pp=max(r["absorbed_delta_pp"] for r in sub),
                            max_local_flags_increase=max(r["local_flags_delta"] for r in sub),
                            max_empty_flags_increase=max(r["local_flags_delta"] for r in sub if r["echo"] == "empty"),
                            max_removed_flags_increase=max(r["local_flags_delta"] for r in sub if r["echo"] != "empty"),
                            max_gate_flip_pct=max(r["gate_flip_pct"] for r in sub),
                            max_shift_index_flip_pct=max(r["shift_index_flip_pct"] for r in sub),
                            max_shift_rmse_bins=max(r["shift_rmse_bins"] for r in sub),
                            max_absorption_rmse_db=max(r["absorption_rmse_db"] for r in sub),
                            persistent_state_words=state_words, packed_state_bytes=state_words*word_bits//8,
                            state_reduction_pct=100*(1-word_bits/64), passes=not fails and not saturation))
    return results


def plot(rows, numeric, decisions_table):
    fig, axes = gen.plt.subplots(3, 2, figsize=(12, 11), layout="constrained")
    bits = list(WIDTHS[1:])
    for stage in ("reference", "amplitude", "residual", "total_ema", "profile_ema"):
        data = [next(r for r in numeric if r["bits"] == b and r["stage"] == stage)["rmse"] for b in bits]
        axes[0,0].semilogy(bits, data, "o-", label=stage)
    axes[0,0].set(title="Quantization error at storage boundaries", xlabel="Word length (bits)", ylabel="RMSE (normalized units)", xticks=bits)
    axes[0,0].legend(fontsize=8)
    for speed in (0.5, 1.0, 1.5):
        sub = [r for r in rows if r["scope"]=="generalization" and float(r["coherence"])==1.0
               and float(r["speed_bins"])==speed and r["interpath_phase"]=="0_0_0" and r["echo"]=="walk"]
        axes[0,1].plot(range(4), [next(r["confirmed_pct"] for r in sub if int(r["bits"])==b) for b in WIDTHS], "o-", label=f"{speed:g} Δv")
        axes[1,0].plot(range(4), [next(r["absorbed_pct"] for r in sub if int(r["bits"])==b) for b in WIDTHS], "o-", label=f"{speed:g} Δv")
    axes[0,1].set(title="Moving target, coherence = 1", ylabel="Confirmed detection (%)", xticks=range(4), xticklabels=("Float", "12", "16", "20"))
    axes[0,1].legend()
    axes[1,0].set(title="Moving target absorption > 1 dB, coherence = 1", ylabel="Absorbed frames (%)", xticks=range(4), xticklabels=("Float", "12", "16", "20"))
    axes[1,0].legend()
    for echo, metric in (("empty", "Independent empty"), ("fixed", "Fixed target removed"), ("walk", "Moving target removed")):
        sub = [r for r in rows if r["scope"]=="primary_pooled" and float(r["coherence"])==1.0 and r["window"]=="late" and r["echo"]==echo]
        axes[1,1].plot(range(4), [next(r["local_flags_pct"] for r in sub if int(r["bits"])==b) for b in WIDTHS], "o-", label=metric)
    axes[1,1].set(title="Local false alarms / held-out flags", ylabel="Flagged CUTs (%)", xticks=range(4), xticklabels=("Float", "12", "16", "20"))
    axes[1,1].legend(fontsize=8)
    axes[2,0].bar(bits, [r["max_shift_rmse_bins"] for r in decisions_table[1:]], color=["C0", "C1", "C2"])
    axes[2,0].axhline(0.025, color="black", linestyle="--", label="Acceptance limit")
    axes[2,0].set(title="Worst configuration registration error", xlabel="Word length (bits)", ylabel="RMSE (range bins)", xticks=bits)
    axes[2,0].legend()
    axes[2,1].bar(range(4), [r["packed_state_bytes"] for r in decisions_table], color=["gray", "C0", "C1", "C2"])
    axes[2,1].set(title="Packed history and EMA state", ylabel="Bytes", xticks=range(4), xticklabels=("Float", "12", "16", "20"))
    for ax in axes.flat:
        ax.grid(alpha=.25)
    fig.savefig(OUTPUT / "isac_fixed_point_comparison.png", dpi=170)
    gen.plt.close(fig)


def main():
    rows = read_csv(OUTPUT / "isac_fixed_point_metrics.csv")
    numeric = numeric_summary(read_csv(OUTPUT / "isac_fixed_point_numeric.csv"))
    checked = verify_archives(rows)
    print(f"Phase 6 archive matched: {checked[0]} primary rows, {checked[1]} generalization rows")
    summary = summary_rows(rows)
    result = decisions(summary, numeric)
    gen.write_rows(OUTPUT / "isac_fixed_point_summary.csv", summary)
    gen.write_rows(OUTPUT / "isac_fixed_point_numeric_summary.csv", numeric)
    gen.write_rows(OUTPUT / "isac_fixed_point_decision.csv", result)
    plot(summary, numeric, result)
    for r in result:
        print(r)


if __name__ == "__main__":
    main()
