"""Sweep the common nonzero-Doppler clutter phase with paired target phases."""

from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from ofdm_isac_coherence_midpoint import FIELDS, OUTPUT_DIR, paired_design, read_rows, write_rows
from ofdm_isac_coherence_replicates import FULL
from ofdm_isac_high_coherence_replicates import HIGH, PREFIX as HIGH_PREFIX
from ofdm_isac_initial_phase import NEW, plt
from ofdm_isac_phase_boundary_replicates import measure_replicates
from ofdm_isac_phase_cycle_replicates import GRID, MEASURES, REPLICATES


PHASE_OFFSETS = (0, 90, 180, 270)
COHERENCES = (HIGH, FULL)
PREFIX = "isac_clutter_initial_phase_replicates"


def checkpoint(directory, name, offset, rho, rep):
    return directory/f"{name}_{offset}_{round(1000*rho)}_{rep}.csv"


def measure_offset(offset, coherences, groups, directory):
    for rho in coherences:
        def keep_group(rep, metrics, false_alarms):
            write_rows(checkpoint(directory, "metrics", offset, rho, rep), metrics)
            write_rows(checkpoint(directory, "false_alarms", offset, rho, rep), false_alarms)
            print(f"Clutter offset {offset} deg | coherence {rho} | group {rep} saved", flush=True)

        measure_replicates(GRID, groups, keep_group, coherence=rho, clutter_initial_phase_deg=offset)


def load_archive(name):
    return {
        HIGH: read_rows(OUTPUT_DIR/f"{HIGH_PREFIX}_{name}.csv", name),
        FULL: [row for row in read_rows(OUTPUT_DIR/f"isac_coherence_replicates_{name}.csv", name)
               if row["coherence"] == FULL],
    }


def group_pairs(data):
    counts = defaultdict(lambda: [0, 0])
    for name, measures in (
        ("metrics", MEASURES),
        ("false_alarms", (("target_free_local_false_alarms", "false_alarms", "cuts", -1),)),
    ):
        for row in data[name]:
            for metric, field, exposure, _ in measures:
                if row[field] == "":
                    continue
                assert 0 <= row[field] <= row[exposure]
                key = (row["clutter_initial_phase_deg"], metric, row["phase"], row["method"], row["replicate"], row["coherence"])
                counts[key][0] += row[field]
                counts[key][1] += row[exposure]

    for key in sorted({key[:-1] for key in counts}):
        offset, metric, phase, method, rep = key
        low, n0 = counts[(*key, HIGH)]
        full, n1 = counts[(*key, FULL)]
        assert n0 == n1 and n0 > 0
        yield dict(clutter_initial_phase_deg=offset, metric=metric, phase=phase, method=method,
                   replicate=rep, exposure=n0, count_0925=low, count_100=full, change_0925_to_100=full-low)


def plot_local_changes(groups):
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained")
    for ax, metric, title, cells in zip(
        axes, ("target_free_local_false_alarms", "held_out_local_flags"),
        ("Independent target-free", "Current target removed, history retained"),
        ("19,040", "228,480"), strict=True,
    ):
        for offset in PHASE_OFFSETS:
            rows = [row for row in groups if row["metric"] == metric and row["phase"] == "late"
                    and row["method"] == NEW and row["clutter_initial_phase_deg"] == offset]
            ax.plot([row["replicate"] for row in rows], [row["change_0925_to_100"] for row in rows],
                    "o-", markersize=4, label=f"{offset}°")
        ax.set(title=title, xlabel="Paired random group", ylabel=f"Additional flags per {cells} cells",
               xticks=REPLICATES, ylim=(0,None))
        ax.grid(axis="y", alpha=.25)
    axes[0].legend(title="Clutter offset", fontsize=8)
    figure.suptitle("Phase-slope guard · coherence 1.00 minus 0.925 · frames 65–120")
    figure.savefig(OUTPUT_DIR/f"{PREFIX}_local_changes.png", dpi=170)
    plt.close(figure)


def collect_offsets(directory):
    data = {}
    for name in FIELDS:
        baseline = load_archive(name)
        reference = paired_design(baseline[HIGH], name, HIGH)
        data[name] = []
        for rho, archived in baseline.items():
            keys = paired_design(archived, name, rho)
            assert keys == reference
            anchor = {key: float(row["rotation_deg"]) for key, row in zip(keys, archived, strict=True)} if name == "metrics" else {}
            for offset in PHASE_OFFSETS:
                rows = archived if offset == 0 else [
                    row for rep in REPLICATES for row in read_rows(checkpoint(directory, name, offset, rho, rep), name)
                ]
                design = paired_design(rows, name, rho)
                assert design == reference
                if name == "metrics":
                    for key, row in zip(design, rows, strict=True):
                        delta = float(row["rotation_deg"])-anchor[key]-offset
                        assert abs(delta-360*round(delta/360)) <= 1e-10
                data[name].extend(dict(clutter_initial_phase_deg=offset, **row) for row in rows)

    groups = list(group_pairs(data))
    for name, rows in data.items():
        write_rows(OUTPUT_DIR/f"{PREFIX}_{name}.csv", rows)
    write_rows(OUTPUT_DIR/f"{PREFIX}_groups.csv", groups)
    plot_local_changes(groups)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        for offset in PHASE_OFFSETS[1:]:
            measure_offset(offset, COHERENCES, REPLICATES, directory)
        collect_offsets(directory)


if __name__ == "__main__":
    main()
