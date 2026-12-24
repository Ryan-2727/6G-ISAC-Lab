"""Pair physical two-path target range walk with the fixed-range Phase 6 archive."""

from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import ofdm_isac_phase_boundary_replicates as shared
from ofdm_isac_clutter_initial_phase_replicates import COHERENCES, PHASE_OFFSETS, PREFIX as FIXED_PREFIX, group_pairs, checkpoint
from ofdm_isac_coherence_midpoint import OUTPUT_DIR, paired_design, read_rows, write_rows
from ofdm_isac_interframe_phase import FRAME_PERIOD_S
from ofdm_isac_initial_phase import NEW, plt
from ofdm_isac_motion_scoring import measure_walk_angles, write_walk_target
from ofdm_isac_multi_target import MAIN, MAIN_SECONDARY
from ofdm_isac_phase_cycle_replicates import GRID, REPLICATES


PREFIX = "isac_interframe_range_walk"


def prepare_target(directory):
    mvp = {}
    exec(shared.load_mvp(),mvp)
    shape = (mvp["N_SUBCARRIERS"],mvp["N_SYMBOLS"])
    tx = mvp["qpsk_map"](shared.rng(mvp,shared.DATA_KEY).integers(0,2,size=(*shape,2),dtype=np.int8))
    case = shared.accepted_case(mvp,tx,mvp["DELTA_V_M_S"])
    weak,scenes = shared.range_cases(mvp,tx,case)
    _,truth,full = next(s for s in scenes if s[0]["separation_label"] == "0")
    paths = shared.target_components(mvp,tx,truth,full-weak)
    phase,_ = shared.phase_history(mvp,FRAME_PERIOD_S,truth,mvp["N_TRIALS"])
    truths = write_walk_target(mvp,tx,truth,paths,phase,directory/"target.npy")
    np.save(directory/"truth.npy",truths)
    target = np.load(directory/"target.npy",mmap_mode="r")
    rows = []
    for t,state in enumerate(truths):
        fixed = phase[t,0]*paths[0]+phase[t,1]*paths[1]
        rows.append(dict(frame=t+1,time_s=t*FRAME_PERIOD_S,main_range_m=state[MAIN,0],
                         secondary_range_m=state[MAIN_SECONDARY,0],main_walk_bins=(state[MAIN,0]-truth[MAIN,0])/mvp["DELTA_R_M"],
                         moving_target_power=shared.mean_power(target[t]),fixed_target_power=shared.mean_power(fixed)))
    write_rows(directory/"trajectory.csv",rows)
    print(f"Prepared {len(truths)} moving target frames; direct change {rows[-1]['main_walk_bins']:.6f} bins",flush=True)


def measure_motion(offset, rho, groups, directory):
    target = np.load(directory/"target.npy",mmap_mode="r")
    truths = np.load(directory/"truth.npy")
    evaluator = partial(measure_walk_angles,target=target,truths=truths)

    def keep_group(rep, metrics, false_alarms):
        assert not false_alarms  # Target-free inputs are identical to the fixed-range archive.
        write_rows(checkpoint(directory,"metrics",offset,rho,rep),metrics)
        print(f"Walk | offset {offset} deg | coherence {rho} | group {rep} saved",flush=True)

    shared.measure_replicates(GRID,groups,keep_group,coherence=rho,clutter_initial_phase_deg=offset,
                              include_false_alarms=False,angle_evaluator=evaluator)


def plot_motion(groups):
    figure,axes = plt.subplots(1,3,figsize=(12,4),layout="constrained")
    for ax,metric,title,units in zip(
        axes,("confirmed_detection","target_attenuation","held_out_local_flags"),
        ("Confirmed detections","Attenuation > 1 dB","Current target removed"),
        ("Frames / 2,688","Frames / 2,688","Flags / 228,480 cells"),strict=True,
    ):
        for rho,key,color in ((.925,"walk_minus_fixed_0925","C0"),(1.,"walk_minus_fixed_100","C3")):
            samples = np.array([[r[key] for r in groups if r["clutter_initial_phase_deg"] == offset
                                 and r["metric"] == metric and r["phase"] == "late" and r["method"] == NEW]
                                for offset in PHASE_OFFSETS])
            ax.fill_between(PHASE_OFFSETS,samples.min(axis=1),samples.max(axis=1),color=color,alpha=.12)
            ax.plot(PHASE_OFFSETS,np.median(samples,axis=1),"o-",color=color,label=f"{rho:g}")
        ax.axhline(0,color="0.4",linewidth=.8)
        ax.set(title=title,xlabel="Clutter initial phase offset (degrees)",ylabel=units,xticks=PHASE_OFFSETS)
        ax.grid(axis="y",alpha=.25)
    axes[0].legend(title="Coherence",fontsize=8)
    figure.suptitle("Phase-slope guard · walk minus fixed range · median and min–max across eight paired groups")
    figure.savefig(OUTPUT_DIR/f"{PREFIX}_comparison.png",dpi=170)
    plt.close(figure)


def collect_motion(directory):
    archive = {name:read_rows(OUTPUT_DIR/f"{FIXED_PREFIX}_{name}.csv",name) for name in ("metrics","false_alarms")}
    for rows in archive.values():
        for row in rows:
            row["clutter_initial_phase_deg"] = int(row["clutter_initial_phase_deg"])
    measured = []
    for offset in PHASE_OFFSETS:
        for rho in COHERENCES:
            fixed = [r for r in archive["metrics"] if r["coherence"] == rho and r["clutter_initial_phase_deg"] == offset]
            walk = [r for rep in REPLICATES for r in read_rows(checkpoint(directory,"metrics",offset,rho,rep),"metrics")]
            reference = paired_design(fixed,"metrics",rho)
            design = paired_design(walk,"metrics",rho)
            assert reference == design
            anchor = {key:float(row["rotation_deg"]) for key,row in zip(reference,fixed,strict=True)}
            for key,row in zip(design,walk,strict=True):
                assert abs(float(row["rotation_deg"])-anchor[key]) <= 1e-10
            measured.extend(dict(clutter_initial_phase_deg=offset,**r) for r in walk)

    keys = ("clutter_initial_phase_deg","metric","phase","method","replicate","exposure")
    fixed_groups = {tuple(r[k] for k in keys):r for r in group_pairs(archive)}
    motion_groups = {tuple(r[k] for k in keys):r for r in group_pairs(dict(metrics=measured,false_alarms=archive["false_alarms"]))}
    assert fixed_groups.keys() == motion_groups.keys()
    groups = []
    for key,fixed in fixed_groups.items():
        walk = motion_groups[key]
        groups.append(dict(**dict(zip(keys,key,strict=True)),fixed_0925=fixed["count_0925"],fixed_100=fixed["count_100"],
                           walk_0925=walk["count_0925"],walk_100=walk["count_100"],
                           walk_minus_fixed_0925=walk["count_0925"]-fixed["count_0925"],
                           walk_minus_fixed_100=walk["count_100"]-fixed["count_100"],
                           fixed_change_0925_to_100=fixed["change_0925_to_100"],walk_change_0925_to_100=walk["change_0925_to_100"]))
    write_rows(OUTPUT_DIR/f"{PREFIX}_metrics.csv",measured)
    write_rows(OUTPUT_DIR/f"{PREFIX}_groups.csv",groups)
    (OUTPUT_DIR/f"{PREFIX}_trajectory.csv").write_bytes((directory/"trajectory.csv").read_bytes())
    plot_motion(groups)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        prepare_target(directory)
        for offset in PHASE_OFFSETS:
            for rho in COHERENCES:
                measure_motion(offset,rho,REPLICATES,directory)
        collect_motion(directory)


if __name__ == "__main__":
    main()
