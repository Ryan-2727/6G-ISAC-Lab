"""Summarize the archived Phase 6 walking-target comparison for the README."""

import csv
from math import isclose
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "phase6" / "isac_symmetry_gated_guard_summary.csv"
OUTPUT = ROOT / "docs" / "figures" / "phase6_archived_comparison.png"
METHODS = (
    ("online_registered_ca_cfar", "Single reference"),
    ("per_path_registered_ca_cfar", "Unprotected paths"),
    ("history_guarded_per_path_ca_cfar", "OLD"),
    ("phase_slope_guarded_per_path_ca_cfar", "NEW"),
    ("symmetry_gated_phase_slope_ca_cfar", "ASYM_F99"),
    ("symmetry_gated_phase_slope_f995_ca_cfar", "F995"),
    ("tri_doppler_median_per_path_ca_cfar", "TRI_MED"),
)
METRICS = (
    ("confirmed_detection", "Confirmed detection (%)", 2),
    ("target_attenuation", "Target mis-absorption > 1 dB (%)", 2),
    ("target_free_local_false_alarms", "Empty-scene local false alarms (%)", 4),
    ("held_out_local_flags", "Local flags after current-target removal (%)", 4),
)


def main():
    with SOURCE.open(encoding="utf-8", newline="") as stream:
        selected = [row for row in csv.DictReader(stream) if float(row["coherence"]) == 1.0]
    rows = {(row["method"], row["metric"]): row for row in selected}
    assert len(selected) == len(rows) == len(METHODS) * len(METRICS)

    colors = ["#66839e", "#99a8b5", "#99a8b5", "#c78b52", "#167968", "#99a8b5", "#99a8b5"]
    labels = [label for _, label in METHODS]
    fig, axes = plt.subplots(2, 2, figsize=(12.8, 7.4), facecolor="white")
    fig.subplots_adjust(left=0.175, right=0.965, top=0.83, bottom=0.125, hspace=0.55, wspace=0.7)
    fig.text(0.045, 0.96, "Phase 6 | Detection and clutter trade-offs", fontsize=21,
             fontweight="bold", color="#18334a")
    fig.text(0.045, 0.91, "Fully coherent clutter  ·  walking target  ·  late frames 65–120",
             fontsize=12, color="#40566a")

    for axis, (metric, title, decimals) in zip(axes.flat, METRICS, strict=True):
        values = []
        for method, _ in METHODS:
            row = rows[method, metric]
            value = 100 * int(row["walk_count"]) / int(row["exposure"])
            assert isclose(value, float(row["walk_pct"]), rel_tol=0.0, abs_tol=1e-12)
            values.append(value)
        axis.barh(range(len(METHODS)), values, color=colors, height=0.64, zorder=3)
        axis.set_yticks(range(len(labels)), labels=labels, fontsize=10)
        axis.invert_yaxis()
        for tick in axis.get_yticklabels():
            if tick.get_text() == "ASYM_F99":
                tick.set_fontweight("bold")
                tick.set_color("#167968")
        limit = max(values) * 1.23
        axis.set_xlim(0, limit)
        for index, value in enumerate(values):
            axis.text(value + limit * 0.015, index, f"{value:.{decimals}f}", va="center", fontsize=9,
                      color="#243e53", fontweight="bold" if labels[index] == "ASYM_F99" else "normal")
        axis.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#18334a", pad=10)
        axis.xaxis.set_major_locator(MaxNLocator(5))
        axis.grid(axis="x", color="#dce3e9", linewidth=0.8, zorder=0)
        axis.tick_params(axis="both", length=0, pad=6, colors="#40566a")
        for spine in axis.spines.values():
            spine.set_visible(False)

    fig.text(0.045, 0.055,
             "Archived pooled rates · 8 random groups × 4 initial phase offsets. Frames and CUTs are correlated.",
             fontsize=10, color="#40566a")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, dpi=170, facecolor="white")
    plt.close(fig)
    print(f"Plotted {len(rows)} archived values to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
