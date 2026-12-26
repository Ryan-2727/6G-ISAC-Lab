"""Compare Phase 7B mixed widths with the verified Phase 7A uniform baselines."""

from collections import defaultdict
import math

import numpy as np

from ofdm_isac_mixed_precision import OUTPUT, PROFILES, STAGES, storage, sequence_key, gen, read_csv, RANGES
from summarize_fixed_point import summary_rows, verify_archives


def pair_key(row):
    return (*sequence_key(row), row["window"])


def paired_rows(archive, replay):
    float_archive = {pair_key(r): r for r in archive if r["bits"] == "0"}
    floats = {pair_key(r): r for r in replay if r["bits"] == "0"}
    assert len(float_archive) == len(floats) == 16832 and float_archive == floats
    candidates = sorted({r["bits"] for r in replay if r["bits"] != "0"})
    assert candidates
    for name in candidates:
        sub = [r for r in replay if r["bits"] == name]
        assert len(sub) == 16832 and {pair_key(r) for r in sub} == set(floats)
        for r in sub:
            base = floats[pair_key(r)]
            for field in ("frames", "cuts", "shift_cells", "gate_cells"):
                assert r[field] == base[field], (name, pair_key(r), field)
    rows = [r for r in archive if r["bits"] in ("0", "16", "20")]
    rows.extend(r for r in replay if r["bits"] != "0")
    assert verify_archives([r for r in rows if r["bits"] == "0"]) == (12800, 160)
    return rows, ("16", "20", *candidates)


def numeric_summary(rows):
    counts = defaultdict(lambda: np.zeros(5))
    for r in rows:
        a = counts[r["bits"], r["stage"]]
        a[0] += int(r["samples"])
        a[1] += float(r["squared_error"])
        a[2] = max(a[2], float(r["peak_error"]))
        a[3] += int(r["saturation"])
        a[4] += float(r["input_energy"])
    result = []
    for (name, stage), (n, se, peak, sat, energy) in sorted(counts.items()):
        bits = PROFILES[name][stage]
        limit = RANGES[stage]
        lsb = limit / (1 << (bits-1))
        if not sat:
            assert peak <= lsb/2+1e-12, (name, stage, peak, lsb)
        result.append(dict(configuration=name, stage=stage, bits=bits, lsb=lsb, samples=int(n),
                           rmse=math.sqrt(se/n), peak_error=peak, normalized_rmse=math.sqrt(se/energy), saturation=int(sat)))
    return result


def performance_pass(r):
    return (abs(r["confirmed_delta_pp"]) <= 1 and r["absorbed_delta_pp"] <= 1
            and r["local_flags_delta"] <= r["local_flags_allowance"])


def decide(pooled, individual, numeric, names):
    decisions = []
    for name in names:
        p = [r for r in pooled if r["bits"] == name and r["scope"]!="primary_pooled"]
        i = [r for r in individual if r["bits"] == name and r["scope"]!="primary_pooled"]
        assert len(p) == 96 and len(i) == 768
        sat = sum(r["saturation"] for r in numeric if r["configuration"] == name)
        p_fail = sum(not r["passes"] for r in p)
        i_fail = sum(not r["passes"] for r in i)
        decisions.append(dict(configuration=name, **PROFILES[name], saturation=sat,
                              pooled_failures=p_fail, individual_failures=i_fail,
                              individual_performance_failures=sum(not performance_pass(r) for r in i),
                              individual_rmse_failures=sum(r["shift_rmse_bins"]>0.025 for r in i),
                              worst_pooled_rmse_bins=max(r["shift_rmse_bins"] for r in p),
                              worst_individual_rmse_bins=max(r["shift_rmse_bins"] for r in i),
                              max_shift_bins=max(r["shift_max_bins"] for r in i),
                              max_pooled_gate_flip_pct=max(r["gate_flip_pct"] for r in p),
                              max_pooled_index_flip_pct=max(r["shift_index_flip_pct"] for r in p),
                              max_pooled_detection_delta_pp=max(abs(r["confirmed_delta_pp"]) for r in p),
                              max_pooled_absorption_increase_pp=max(r["absorbed_delta_pp"] for r in p),
                              max_individual_detection_delta_pp=max(abs(r["confirmed_delta_pp"]) for r in i),
                              max_individual_absorption_increase_pp=max(r["absorbed_delta_pp"] for r in i),
                              max_pooled_empty_flags_increase=max(r["local_flags_delta"] for r in p if r["echo"]=="empty"),
                              max_pooled_removed_flags_increase=max(r["local_flags_delta"] for r in p if r["echo"]!="empty"),
                              **storage(name), pooled_pass=not p_fail and not sat, strict_pass=not p_fail and not i_fail and not sat))
    passing = [r for r in decisions if r["strict_pass"]]
    if passing:
        winner = min(passing, key=lambda r:(r["persistent_bits"], r["intermediate_bits"], r["worst_individual_rmse_bins"]))
    else:
        passing = [r for r in decisions if r["pooled_pass"]]
        assert passing, "No candidate passes the original pooled criteria"
        winner = min(passing, key=lambda r:(r["individual_failures"], r["worst_individual_rmse_bins"], r["persistent_bits"], r["intermediate_bits"]))
    for row in decisions:
        row["recommended"] = row is winner
    return decisions


def named_summary(rows):
    return [{"configuration": r["bits"], **{k:v for k,v in r.items() if k!="bits"}} for r in rows]


def plot_diagnosis():
    rows = read_csv(OUTPUT / "mixed_precision_diagnosis_ranking.csv")
    names = [r["configuration"] for r in rows]
    y = np.arange(len(rows))
    colors = ["C2" if int(r["failed_known_groups"])==0 else "C0" for r in rows]
    fig, axes = gen.plt.subplots(1, 2, figsize=(11, 7), sharey=True, layout="constrained")
    axes[0].barh(y, [int(r["failed_known_groups"]) for r in rows], color=colors)
    axes[0].set(title="Failures in original 18 tail groups", xlabel="Group count", yticks=y, yticklabels=names)
    axes[1].barh(y, [float(r["max_group_rmse_bins"]) for r in rows], color=colors)
    axes[1].axvline(0.025, color="black", linestyle="--", label="RMSE limit")
    axes[1].set(title="Worst known-group registration RMSE", xlabel="Range bins")
    axes[1].legend(fontsize=8)
    axes[0].invert_yaxis()
    for ax in axes:
        ax.grid(axis="x", alpha=0.25)
    fig.savefig(OUTPUT / "mixed_precision_sensitivity.png", dpi=170)
    gen.plt.close(fig)


def plot(pooled, decisions):
    fig, axes = gen.plt.subplots(2, 3, figsize=(14, 8), layout="constrained")
    names = [r["configuration"] for r in decisions]
    labels = ["16-bit" if n=="16" else "20-bit" if n=="20" else n.replace("_", "\n") for n in names]
    x = np.arange(len(names))
    colors = ["C2" if r["recommended"] else "C0" for r in decisions]
    axes[0,0].bar(x, [r["individual_failures"] for r in decisions], color=colors)
    axes[0,0].set(title="Failed replicate/configuration pairs", ylabel="Count / 768")
    axes[0,1].bar(x, [r["worst_individual_rmse_bins"] for r in decisions], color=colors)
    axes[0,1].axhline(0.025, color="black", linestyle="--", label="Limit")
    axes[0,1].legend(fontsize=8)
    axes[0,1].set(title="Worst individual registration RMSE", ylabel="Range bins")
    axes[0,2].bar(x, [r["packed_state_bytes"] for r in decisions], color="C0", label="History + EMA")
    axes[0,2].bar(x, [r["packed_persistent_bytes"]-r["packed_state_bytes"] for r in decisions],
                  bottom=[r["packed_state_bytes"] for r in decisions], color="C1", label="Template + threshold")
    axes[0,2].legend(fontsize=8)
    axes[0,2].set(title="Packed persistent storage", ylabel="Bytes")
    for speed in (0.5, 1., 1.5):
        sub = [r for r in pooled if r["scope"]=="generalization" and float(r["coherence"])==1.
               and float(r["speed_bins"])==speed and r["echo"]=="walk" and r["interpath_phase"]=="0_0_0"]
        for ax, metric in ((axes[1,0], "confirmed_delta_pp"), (axes[1,1], "absorbed_delta_pp")):
            ax.plot(x, [next(r[metric] for r in sub if r["bits"]==n) for n in names], "o-", label=f"{speed:g} Δv")
    axes[1,0].set(title="Moving target detection change (ρ=1)", ylabel="Percentage points")
    axes[1,1].set(title="Moving target absorption change (ρ=1)", ylabel="Percentage points")
    for ax in (axes[1,0], axes[1,1]):
        ax.axhline(0, color="gray", linewidth=1)
        ax.legend(fontsize=8)
    for echo, label in (("empty", "Independent empty"), ("fixed", "Fixed target removed"), ("walk", "Moving target removed")):
        sub = [r for r in pooled if r["scope"]=="primary_pooled" and float(r["coherence"])==1.
               and r["window"]=="late" and r["echo"]==echo]
        axes[1,2].plot(x, [next(r["local_flags_delta"] for r in sub if r["bits"]==n) for n in names], "o-", label=label)
    axes[1,2].set(title="Local flag count change (ρ=1)", ylabel="Count")
    axes[1,2].axhline(0, color="gray", linewidth=1)
    axes[1,2].legend(fontsize=8)
    for ax in axes.flat:
        ax.set_xticks(x, labels, fontsize=8)
        ax.grid(alpha=0.2)
    fig.savefig(OUTPUT / "mixed_precision_comparison.png", dpi=170)
    gen.plt.close(fig)


def main():
    archive = read_csv(OUTPUT.parent / "isac_fixed_point_metrics.csv")
    replay = read_csv(OUTPUT / "mixed_precision_replay_metrics.csv")
    rows, names = paired_rows(archive, replay)
    print(f"Matched all 16832 Phase 7A float rows and 12800 + 160 Phase 6 archive rows; {len(names)} fixed configurations")
    numeric = [r for r in read_csv(OUTPUT.parent/"isac_fixed_point_numeric.csv") if r["bits"] in ("16", "20")]
    numeric.extend(read_csv(OUTPUT/"mixed_precision_replay_numeric.csv"))
    num = numeric_summary(numeric)
    assert len(num) == len(names)*len(STAGES)
    pooled = summary_rows(rows)
    individual = [dict(replicate=rep, **r) for rep in gen.REPLICATES
                  for r in summary_rows([r for r in rows if int(r["replicate"])==rep])]
    decisions = decide(pooled, individual, num, names)
    gen.write_rows(OUTPUT / "mixed_precision_summary.csv", named_summary(pooled))
    gen.write_rows(OUTPUT / "mixed_precision_replicate_summary.csv", named_summary(individual))
    gen.write_rows(OUTPUT / "mixed_precision_numeric_summary.csv", num)
    gen.write_rows(OUTPUT / "mixed_precision_decision.csv", decisions)
    plot_diagnosis()
    plot(pooled, decisions)
    for r in decisions:
        print(r)


if __name__ == "__main__":
    main()
