"""Compare 0.70 and 1.00 clutter coherence on paired, equal-angle phase grids."""

import csv
from pathlib import Path

from ofdm_isac_initial_phase import ALL_METHODS, NEW, OLD, plt
from ofdm_isac_phase_boundary_replicates import measure_replicates
from ofdm_isac_phase_cycle_replicates import GRID, MEASURES, REPLICATES, read_rows, summarize


OUTPUT_DIR = Path(__file__).resolve().parent
REFERENCE = 0.70
FULL = 1.00


def read_reference():
    with (OUTPUT_DIR/"isac_phase_cycle_replicates_metrics.csv").open(encoding="utf-8",newline="") as f:
        metrics = [r for r in csv.DictReader(f) if int(r["relative_phase_deg"]) in GRID]
    for r in metrics:
        for field in ("replicate","relative_phase_deg","confirmed_detected_frames","frames","absorption_gt_1db_frames",
                      "removed_local_flags","removed_local_cuts"):
            if r[field] != "":
                r[field] = int(r[field])
        r["coherence"] = float(r["coherence"])
    false_alarms = read_rows("false_alarms")
    for r in false_alarms:
        r["coherence"] = float(r["coherence"])
    assert len(metrics) == 5376 and len(false_alarms) == 448
    assert all(r["coherence"] == REFERENCE for r in (*metrics,*false_alarms))
    return metrics,false_alarms


def write_rows(name, rows):
    path = OUTPUT_DIR/f"isac_coherence_replicates_{name}.csv"
    temp = path.with_suffix(".csv.tmp")
    with temp.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def plot_results(summary, false_alarms):
    fig,axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    for ax,(metric,_,_,_),title,unit in zip(
        axes.flat[:3],MEASURES,("Confirmed detections","Fewer attenuation events > 1 dB","Fewer held-out local flags"),
        ("Paired frames / 224","Paired frames / 224","Paired cells / 19,040"),strict=True,
    ):
        for rho,color in ((REFERENCE,"C0"),(FULL,"C3")):
            rows = [r for r in summary if r["coherence"] == rho and r["phase"] == "late" and
                    r["method"] == NEW and r["metric"] == metric]
            x = [*(r["relative_phase_deg"] for r in rows),360]
            low,mid,high = ([*(r[k] for r in rows),rows[0][k]] for k in ("gain_min","gain_median","gain_max"))
            ax.fill_between(x,low,high,color=color,alpha=.15)
            ax.plot(x,mid,"o-",color=color,markersize=3,label=f"{rho:.2f}")
        ax.axhline(0,color="0.45",linewidth=.8)
        ax.set(title=title,xlabel="Initial relative phase (degrees)",ylabel=unit,xlim=(0,360),xticks=range(0,361,60))
    axes[0,0].legend(title="Clutter coherence",fontsize=8)
    ax = axes[1,1]
    for rho,linestyle in ((REFERENCE,"--"),(FULL,"-")):
        for method,label,color in ((ALL_METHODS[3],"Single reference","C1"),(OLD,"History guard","C2"),
                                   (NEW,"Phase slope guard","C6")):
            rate = []
            for rep in REPLICATES:
                rows = [r for r in false_alarms if r["coherence"] == rho and r["replicate"] == rep
                        and r["method"] == method and r["phase"] == "late"]
                rate.append(100*sum(r["false_alarms"] for r in rows)/sum(r["cuts"] for r in rows))
            ax.plot(REPLICATES,rate,marker="o",markersize=4,color=color,linestyle=linestyle,
                    label=f"{label}, {rho:.2f}")
    ax.set(title="Independent target-free local false alarms",xlabel="Random group",ylabel="Local cells (%)",xticks=REPLICATES)
    ax.legend(fontsize=7)
    for ax in axes.flat:
        ax.grid(axis="y",alpha=.25)
    fig.suptitle("2.008 m/s · aliased frame slopes · frames 65–120 · median and min–max vs history guard")
    fig.savefig(OUTPUT_DIR/"isac_coherence_replicates_comparison.png",dpi=170)
    plt.close(fig)


def main():
    metrics,false_alarms = read_reference()

    def keep_group(rep, measured, measured_false_alarms):
        metrics.extend(measured)
        false_alarms.extend(measured_false_alarms)
        write_rows("metrics",metrics)
        write_rows("false_alarms",false_alarms)
        print(f"Full-coherence group {rep} saved",flush=True)

    measure_replicates(GRID,REPLICATES,keep_group,coherence=FULL)
    summary = [
        dict(coherence=rho,**row) for rho in (REFERENCE,FULL)
        for row in summarize([r for r in metrics if r["coherence"] == rho],
                             [r for r in false_alarms if r["coherence"] == rho])
    ]
    write_rows("summary",summary)
    plot_results(summary,false_alarms)


if __name__ == "__main__":
    main()
