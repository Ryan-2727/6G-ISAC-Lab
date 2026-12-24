"""Complete the 2.008 m/s initial-phase sweep on the eight existing random groups."""

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from ofdm_isac_initial_phase import ALL_METHODS, NEW, OLD, plt
from ofdm_isac_online_background import PHASES
from ofdm_isac_phase_boundary_replicates import ANGLES as ARCHIVED_ANGLES, measure_replicates


OUTPUT_DIR = Path(__file__).resolve().parent
REPLICATES = tuple(range(1,9))
GRID = tuple(range(0,360,30))
PROBE = 40
MEASURES = (
    ("confirmed_detection","confirmed_detected_frames","frames",1),
    ("target_attenuation","absorption_gt_1db_frames","frames",-1),
    ("held_out_local_flags","removed_local_flags","removed_local_cuts",-1),
)


def read_rows(name):
    with (OUTPUT_DIR/f"isac_phase_boundary_replicates_{name}.csv").open(encoding="utf-8",newline="") as f:
        rows = [r for r in csv.DictReader(f) if int(r["replicate"]) in REPLICATES]
    for r in rows:
        for field in ("replicate","relative_phase_deg","confirmed_detected_frames","frames","absorption_gt_1db_frames",
                      "removed_local_flags","removed_local_cuts","false_alarms","cuts"):
            if r.get(field,"") != "":
                r[field] = int(r[field])
    return rows


def write_rows(name, rows):
    path = OUTPUT_DIR/f"isac_phase_cycle_replicates_{name}.csv"
    temp = path.with_suffix(".csv.tmp")
    with temp.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def summarize(metrics, false_alarms):
    def aggregate(source, measures, angle_field):
        counts = defaultdict(lambda: np.zeros(2,dtype=int))
        for row in source:
            angle = row[angle_field] if angle_field else None
            for label,field,denominator,_ in measures:
                if row[field] != "":
                    counts[angle,row["phase"],row["method"],label,row["replicate"]] += (row[field],row[denominator])
        keys = {k[:-1] for k in counts}
        for angle,phase,method,label in sorted(keys,key=lambda k:(-1 if k[0] is None else k[0],k[1],ALL_METHODS.index(k[2]),k[3])):
            sign = next(s for name,_,_,s in measures if name == label)
            samples,trials = np.array([counts[angle,phase,method,label,rep] for rep in REPLICATES]).T
            previous,previous_trials = np.array([counts[angle,phase,OLD,label,rep] for rep in REPLICATES]).T
            assert np.all(trials > 0) and np.array_equal(trials,previous_trials) and np.all(trials == trials[0])
            gain = sign*(samples-previous)
            yield dict(relative_phase_deg=angle if angle is not None else "",phase=phase,method=method,metric=label,
                       groups=len(samples),trials_per_group=trials[0],
                       count_min=samples.min(),count_median=np.median(samples),count_max=samples.max(),
                       count_mean=samples.mean(),gain_min=gain.min(),gain_median=np.median(gain),gain_max=gain.max(),
                       gain_mean=gain.mean(),groups_better=(gain > 0).sum(),groups_tied=(gain == 0).sum(),
                       groups_worse=(gain < 0).sum())
    yield from aggregate(metrics,MEASURES,"relative_phase_deg")
    yield from aggregate(false_alarms,(("target_free_local_false_alarms","false_alarms","cuts",-1),),None)


def refinement_angles(summary):
    extra = set()
    for metric in ("confirmed_detection","target_attenuation"):
        support = {r["relative_phase_deg"]:r["groups_better"] for r in summary if r["phase"] == "late"
                   and r["method"] == NEW and r["metric"] == metric}
        angles = sorted(support)
        for lo,hi in zip(angles,(*angles[1:],360),strict=True):
            if (support[lo] >= 7) != (support[hi%360] >= 7):
                extra.update(range(lo+10,hi,10))
    return tuple(sorted(extra))


def compare_probe(rep, previous, measured):
    keys = ("scenario","phase","method")
    prior = {tuple(r[k] for k in keys):r for r in previous if r["replicate"] == rep and r["relative_phase_deg"] == PROBE}
    test = [r for r in measured if r["relative_phase_deg"] == PROBE]
    assert len(test) == len(prior) == 56
    for row in test:
        ref = prior[tuple(row[k] for k in keys)]
        for field in ("frames","raw_detected_frames","removed_gate_frames","ambiguous_frames","confirmed_detected_frames",
                      "absorption_gt_1db_frames","slope_only_frames","original_only_frames","removed_local_cuts",
                      "removed_local_flags"):
            assert str(row[field]) == str(ref[field]), (rep,tuple(row[k] for k in keys),field)
        for field in ("absorption_max_db","absorption_mean_db"):
            if row[field] != "":
                np.testing.assert_allclose(row[field],float(ref[field]),atol=1e-10,rtol=0)


def plot_results(summary):
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    late = [r for r in summary if r["phase"] == "late" and r["relative_phase_deg"] != ""]
    labels = ("CA-CFAR","Mean removal","Fixed map","Single reference","Per path","History guard","Phase slope guard")

    def series(rows, field):
        values = [r[field] for r in rows]
        return [*values,values[0]]

    for i,(method,label) in enumerate(zip(ALL_METHODS,labels,strict=True)):
        rows = [r for r in late if r["method"] == method and r["metric"] == "confirmed_detection"]
        axes[0,0].plot([*(r["relative_phase_deg"] for r in rows),360],series(rows,"count_median"),
                       "o-",markersize=3,color=f"C{i}",label=label)
    axes[0,0].legend(fontsize=7,ncol=2)
    for ax,(metric,_,_,_) in zip(axes.flat[1:],MEASURES,strict=True):
        rows = [r for r in late if r["method"] == NEW and r["metric"] == metric]
        x = [*(r["relative_phase_deg"] for r in rows),360]
        ax.fill_between(x,series(rows,"gain_min"),series(rows,"gain_max"),alpha=0.22,color="C6",label="Min–max")
        ax.plot(x,series(rows,"gain_median"),"o-",markersize=3,color="C6",label="Median paired gain")
        ax.axhline(0,color="0.45",linewidth=0.8)
    titles = ("Confirmed detection by method","Confirmed detection","Fewer attenuation events > 1 dB","Fewer held-out local flags")
    units = ("Median frames / 224","Paired frames / 224","Paired frames / 224","Paired cells / 19,040")
    for ax,title,unit in zip(axes.flat,titles,units,strict=True):
        ax.set(title=title,ylabel=unit,xlabel="Initial relative phase (degrees)",xlim=(0,360),xticks=range(0,361,60))
        ax.grid(axis="y",alpha=0.25)
    axes[0,1].legend(fontsize=8)
    fig.suptitle("2.008 m/s · aliased frame slopes · 0.70 coherent power · 8 groups · frames 65–120")
    fig.savefig(OUTPUT_DIR/"isac_phase_cycle_replicates_comparison.png",dpi=170)
    plt.close(fig)


def main():
    previous = read_rows("metrics")
    false_alarms = read_rows("false_alarms")
    assert len(previous) == len(REPLICATES)*len(ARCHIVED_ANGLES)*4*len(ALL_METHODS)*len(PHASES)
    assert len(false_alarms) == len(REPLICATES)*4*len(ALL_METHODS)*len(PHASES)
    metrics = list(previous)

    def keep_group(rep, measured, _):
        if any(r["relative_phase_deg"] == PROBE for r in measured):
            compare_probe(rep,previous,measured)
        metrics.extend(r for r in measured if r["relative_phase_deg"] != PROBE)
        write_rows("metrics",metrics)
        print(f"Group {rep} saved",flush=True)

    angles = tuple(sorted((set(GRID)-set(ARCHIVED_ANGLES))|{PROBE}))
    measure_replicates(angles,REPLICATES,keep_group,include_false_alarms=False)
    extra = refinement_angles(list(summarize(metrics,false_alarms)))
    print(f"Support-boundary refinement angles: {list(extra)}",flush=True)
    if extra:
        measure_replicates(extra,REPLICATES,keep_group,include_false_alarms=False)
    summary = list(summarize(metrics,false_alarms))
    write_rows("summary",summary)
    plot_results(summary)


if __name__ == "__main__":
    main()
