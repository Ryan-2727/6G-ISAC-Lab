"""Add a paired 0.85 coherent-power level to the archived endpoint comparison."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from ofdm_isac_coherence_replicates import FULL, REFERENCE
from ofdm_isac_initial_phase import ALL_METHODS
from ofdm_isac_phase_boundary_replicates import SCENARIOS, measure_replicates
from ofdm_isac_phase_cycle_replicates import GRID, REPLICATES, summarize


OUTPUT_DIR = Path(__file__).resolve().parent
MIDPOINT = 0.85
FIELDS = {
    "metrics": ("relative_phase_deg", "confirmed_detected_frames", "absorption_gt_1db_frames",
                "removed_local_flags", "removed_local_cuts"),
    "false_alarms": ("false_alarms", "cuts"),
}


def write_rows(path, rows):
    temp = path.with_suffix(".csv.tmp")
    with temp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def measure_middle(groups, directory):
    def keep_group(rep, metrics, false_alarms):
        write_rows(directory/f"metrics_{rep}.csv", metrics)
        write_rows(directory/f"false_alarms_{rep}.csv", false_alarms)
        print(f"Midpoint group {rep} saved", flush=True)

    measure_replicates(GRID, groups, keep_group, coherence=MIDPOINT)


def read_rows(path, name):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["coherence"] = float(row["coherence"])
        for field in ("replicate", "frames", *FIELDS[name]):
            if row[field] != "":
                row[field] = int(row[field])
    return rows


def paired_design(rows, name, rho):
    shared = ("replicate", "scenario", "phase", "method")
    context = ("sigma_bins", "frame_period_s", "main_speed_m_s", "target_cycles_per_frame",
               "drift_36_bins", "drift_39_bins", "drift_43_bins", "anchor_range_bin", "anchor_doppler_bin", "frames")
    if name == "metrics":
        key = (*shared, "relative_phase_deg")
        context += ("removed_local_cuts",)
        grid = GRID
    else:
        key = shared
        context += ("cells", "cuts")
        grid = (None,)
    design = {}
    for row in rows:
        assert row["coherence"] == rho
        label = tuple(row[k] for k in key)
        assert label not in design, label
        design[label] = tuple(row[k] for k in context)
    expected = {
        (rep, scenario, phase, method, *((angle,) if angle is not None else ()))
        for rep in REPLICATES for scenario in SCENARIOS for phase in ("early", "late")
        for method in ALL_METHODS for angle in grid
    }
    assert design.keys() == expected, (name, rho)
    return design


def compare_midpoint(directory):
    data = {}
    for name in FIELDS:
        frozen = read_rows(OUTPUT_DIR/f"isac_coherence_replicates_{name}.csv", name)
        levels = {rho: [row for row in frozen if row["coherence"] == rho] for rho in (REFERENCE, FULL)}
        assert sum(map(len, levels.values())) == len(frozen)
        middle = [row for rep in REPLICATES for row in read_rows(directory/f"{name}_{rep}.csv", name)]
        reference = paired_design(levels[REFERENCE], name, REFERENCE)
        assert paired_design(middle, name, MIDPOINT) == reference
        assert paired_design(levels[FULL], name, FULL) == reference
        levels[MIDPOINT] = middle
        data[name] = levels

    summary = [
        dict(coherence=rho, **row)
        for rho in (REFERENCE, MIDPOINT, FULL)
        for row in summarize(data["metrics"][rho], data["false_alarms"][rho])
    ]
    for name, levels in data.items():
        write_rows(OUTPUT_DIR/f"isac_coherence_midpoint_{name}.csv", levels[MIDPOINT])
    write_rows(OUTPUT_DIR/"isac_coherence_midpoint_summary.csv", summary)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        measure_middle(REPLICATES, directory)
        compare_midpoint(directory)


if __name__ == "__main__":
    main()
