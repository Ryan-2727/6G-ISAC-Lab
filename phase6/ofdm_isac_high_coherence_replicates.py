"""Measure 0.925 coherent power and compare each group with 0.85 and 1.00."""

from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from ofdm_isac_coherence_midpoint import FIELDS, MIDPOINT, OUTPUT_DIR, paired_design, read_rows, write_rows
from ofdm_isac_coherence_replicates import FULL
from ofdm_isac_phase_boundary_replicates import measure_replicates
from ofdm_isac_phase_cycle_replicates import GRID, MEASURES, REPLICATES


HIGH = 0.925
PREFIX = "isac_high_coherence_replicates"


def measure_high(groups, directory):
    def keep_group(rep, metrics, false_alarms):
        write_rows(directory/f"metrics_{rep}.csv", metrics)
        write_rows(directory/f"false_alarms_{rep}.csv", false_alarms)
        print(f"0.925 coherence group {rep} saved", flush=True)

    measure_replicates(GRID, groups, keep_group, coherence=HIGH)


def group_comparison(data):
    counts = defaultdict(lambda: [0, 0])
    for name, measures in (
        ("metrics", MEASURES),
        ("false_alarms", (("target_free_local_false_alarms", "false_alarms", "cuts", -1),)),
    ):
        for rho, rows in data[name].items():
            for row in rows:
                for metric, field, exposure, _ in measures:
                    if row[field] != "":
                        key = (metric, row["phase"], row["method"], row["replicate"], rho)
                        counts[key][0] += row[field]
                        counts[key][1] += row[exposure]
    for key in sorted({key[:-1] for key in counts}):
        metric, phase, method, rep = key
        (low, n0), (high, n1), (full, n2) = (counts[(*key, rho)] for rho in (MIDPOINT, HIGH, FULL))
        assert n0 == n1 == n2 and 0 <= min(low, high, full) <= max(low, high, full) <= n0 and n0 > 0
        yield dict(metric=metric, phase=phase, method=method, replicate=rep, exposure=n0,
                   count_085=low, count_0925=high, count_100=full,
                   change_085_to_0925=high-low, change_0925_to_100=full-high)


def compare_high(directory):
    data = {}
    for name in FIELDS:
        low = read_rows(OUTPUT_DIR/f"isac_coherence_midpoint_{name}.csv", name)
        frozen = read_rows(OUTPUT_DIR/f"isac_coherence_replicates_{name}.csv", name)
        full = [row for row in frozen if row["coherence"] == FULL]
        high = [row for rep in REPLICATES for row in read_rows(directory/f"{name}_{rep}.csv", name)]
        reference = paired_design(low, name, MIDPOINT)
        design = paired_design(high, name, HIGH)
        assert design == paired_design(full, name, FULL) == reference
        data[name] = {MIDPOINT: low, HIGH: high, FULL: full}
        if name == "metrics":
            anchor = {key: float(row["rotation_deg"]) for key, row in zip(reference, low, strict=True)}
            for key, row in zip(design, high, strict=True):
                delta = float(row["rotation_deg"])-anchor[key]
                assert abs(delta-360*round(delta/360)) <= 1e-10

    groups = list(group_comparison(data))
    for name in FIELDS:
        write_rows(OUTPUT_DIR/f"{PREFIX}_{name}.csv", data[name][HIGH])
    write_rows(OUTPUT_DIR/f"{PREFIX}_groups.csv", groups)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        measure_high(REPLICATES, directory)
        compare_high(directory)


if __name__ == "__main__":
    main()
