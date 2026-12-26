"""Replicate the 2.008 m/s initial-phase boundaries with independent random streams."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, projected_detector,
    random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_coherence import (
    ALL_METHODS, LOCAL, SCENARIOS, WIDTH, collect, column_power, match_spectrum, measure_empty, phase_model,
)
from ofdm_isac_clutter_range_separation import accepted_case, range_cases
from ofdm_isac_clutter_slope_gap import shifted_columns
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_initial_phase import COHERENCE, NEW, OLD, measure_angles, rotation_for_angle
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, phase_history, target_components
from ofdm_isac_multi_target import MAIN
from ofdm_isac_online_background import ClutterRegistration
from ofdm_isac_per_path_registration import PathRegistration


OUTPUT_DIR = Path(__file__).resolve().parent
ANGLES = (30,40,50,60,260,270,280,290)
REPLICATES = tuple(range(9))
WINDOWS = (("40–50°",(30,40,50,60),(-1,1)),("270–280°",(260,270,280,290),(1,-1)))


def replicate_rng(mvp, key, replicate):
    # Keep replicate zero bit-identical to the historical substream.
    if replicate == 0:
        return rng(mvp,key)
    return np.random.default_rng(np.random.SeedSequence(mvp["ROOT_SEED"],spawn_key=(key,replicate)))


def jitter_for_replicate(mvp, original, replicate):
    if replicate == 0:
        return original
    gen = replicate_rng(mvp,CLUTTER_PHASE_KEY,replicate)
    draws = np.exp(1j*gen.uniform(-np.pi,np.pi,original.shape))
    draws[0] = original[0]
    draws[:,:,draws.shape[2]//2] = 1
    return draws


def write_rows(name, rows):
    path = OUTPUT_DIR/f"isac_phase_boundary_replicates_{name}.csv"
    temp = path.with_suffix(".csv.tmp")
    with temp.open("w",encoding="utf-8",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def advantage(rows, replicate, angle, field, sign=1):
    return sign*sum((1 if r["method"] == NEW else -1)*r[field] for r in rows
                    if r["replicate"] == replicate and r["phase"] == "late"
                    and r["relative_phase_deg"] == angle and r["method"] in (OLD,NEW))


def boundaries(metrics):
    for replicate in sorted({r["replicate"] for r in metrics}):
        for name,angles,direction in WINDOWS:
            gain = [advantage(metrics,replicate,a,"confirmed_detected_frames") for a in angles]
            exact = tuple(np.sign(gain[1:3])) == direction
            opposite = tuple(np.sign(gain[1:3])) == tuple(-v for v in direction)
            transitions = ";".join(f"{a}–{b}" for a,b,x,y in zip(angles[:-1],angles[1:],gain[:-1],gain[1:],strict=True)
                                   if x*y < 0)
            yield dict(replicate=replicate,nominal_bracket=name,
                       left_flank_angle=angles[0],left_flank_gain=gain[0],left_angle=angles[1],left_gain=gain[1],
                       right_angle=angles[2],right_gain=gain[2],right_flank_angle=angles[3],right_flank_gain=gain[3],
                       historical_direction=int(exact),opposite_direction=int(opposite),
                       endpoint_tie=int(0 in gain[1:3]),observed_strict_brackets=transitions)


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    ids = sorted({r["replicate"] for r in metrics if r["replicate"] != 0})
    for ax, (name,angles,_) in zip(axes[0],WINDOWS,strict=True):
        for rep in ids:
            y = [advantage(metrics,rep,a,"confirmed_detected_frames") for a in angles]
            ax.plot(angles,y,"o-",alpha=0.4,markersize=4,label=f"Group {rep}")
        if 0 in REPLICATES:
            y = [advantage(metrics,0,a,"confirmed_detected_frames") for a in angles]
            ax.plot(angles,y,"ko--",label="Original sequence")
        ax.axhline(0,color="0.55",linewidth=0.8)
        ax.axvspan(angles[1],angles[2],color="0.7",alpha=0.18)
        ax.set(title=f"Confirmed detection near {name}",xticks=angles,xlabel="Initial relative phase (degrees)",
               ylabel="Frames gained vs history guard / 224")
    axes[0,0].legend(fontsize=7,ncol=2)
    abs_ax, fa_ax = axes[1]
    positions = (0,1,2,3,5,6,7,8)
    for k,(_,angles,_) in enumerate(WINDOWS):
        x = positions[4*k:4*k+4]
        values = np.array([[advantage(metrics,rep,a,"absorption_gt_1db_frames") for a in angles] for rep in ids])
        abs_ax.fill_between(x,values.min(axis=0),values.max(axis=0),color="C3",alpha=0.19)
        abs_ax.plot(x,values.mean(axis=0),"o-",color="C3")
    abs_ax.axhline(0,color="0.55",linewidth=0.8)
    abs_ax.set(title="Additional target attenuation > 1 dB",xticks=positions,xticklabels=ANGLES,
               xlabel="Initial relative phase (degrees)",
               ylabel="Frames vs history guard / 224")
    for method,label in ((ALL_METHODS[3],"Single reference"),(ALL_METHODS[4],"Per path"),
                         (OLD,"History guard"),(NEW,"Phase slope guard")):
        rates = []
        for rep in ids:
            rows = [r for r in false_alarms if r["replicate"] == rep and r["phase"] == "late" and r["method"] == method]
            rates.append(100*sum(r["false_alarms"] for r in rows)/sum(r["cuts"] for r in rows))
        fa_ax.plot(ids,rates,"o-",label=label)
    fa_ax.set(title="Independent target-free local false alarms",xticks=ids,xlabel="Independent group",
              ylabel="Local cells (%)")
    fa_ax.legend(fontsize=8)
    for ax in axes.flat:
        ax.grid(axis="y",alpha=0.25)
    fig.suptitle("2.008 m/s · aliased frame slopes · 0.70 coherent power · frames 65–120")
    fig.savefig(OUTPUT_DIR/"isac_phase_boundary_replicates_comparison.png",dpi=170)
    plt.close(fig)


def measure_replicates(angles, replicates, on_group, *, include_false_alarms=True, coherence=COHERENCE,
                       clutter_initial_phase_deg=0, angle_evaluator=measure_angles):
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"],mvp["N_SYMBOLS"])
    frames = mvp["N_TRIALS"]
    center = shape[1]//2
    tx = mvp["qpsk_map"](rng(mvp,DATA_KEY).integers(0,2,size=(*shape,2),dtype=np.int8))
    ca = mvp["cfar_detections"]
    detectors = (ca,projected_detector(mvp,shape),ca)
    static = static_clutter(mvp,tx,mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS),center]
    iid = random_phases(mvp,CLUTTER_PHASE_KEY,frames,shape[1])
    bins = np.arange(shape[1])-center
    reference_cycles = (bins-0.2*np.sign(bins))*FRAME_PERIOD_S/(shape[1]*mvp["T_SYM_S"])
    reference_cycles -= np.round(reference_cycles)
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    variance = noise_std**2
    scale = np.sqrt(mean_power(accepted_case(mvp,tx,25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp,tx,static,scale,noise_std)
    reg,single = PathRegistration(fixed),ClutterRegistration(fixed)
    regs = (single,reg,reg,reg)
    pair = reg.doppler_pair
    case = accepted_case(mvp,tx,mvp["DELTA_V_M_S"])
    weak,scenes = range_cases(mvp,tx,case)
    _,truth,full = next(s for s in scenes if s[0]["separation_label"] == "0")
    paths = target_components(mvp,tx,truth,full-weak)
    phase,cycles = phase_history(mvp,FRAME_PERIOD_S,truth,frames)
    r,b = np.unravel_index(np.argmax(abs(paths[0,reg.rows[:,None],pair])),(len(reg.rows),2))
    assert b == 1
    cell = (reg.rows[r],pair[b])
    target_scale = np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10))
    zero = clutter_spectrum(mvp,tx,iid,WIDTH,static)[0]
    controls = {}
    for name,drifts in (*LADDER,*DIAGNOSTICS):
        if name in SCENARIOS:
            base,_ = shift_paths(zero,shape[0],drifts)
            controls[name] = drifts,column_power(base),base[:,:,center].copy(),independent_masks(mvp,shape,drifts)
            del base
    starts = {}
    clutter_rotation = np.exp(1j*np.deg2rad(clutter_initial_phase_deg))
    for rep in replicates:
        metrics,false_alarms = [],[]
        gen = replicate_rng(mvp,SENSING_KEY,rep)
        noise = np.empty((frames,*shape),dtype=complex)
        for t in range(frames):
            noise[t] = rd_spectrum(noise_std*mvp["complex_noise"](gen,shape),tx)
        jitter = jitter_for_replicate(mvp,iid,rep)
        spread = clutter_spectrum(mvp,tx,phase_model(jitter,reference_cycles,coherence),WIDTH,static)[0]
        for name,(drifts,power,dc,masks) in controls.items():
            clutter,_ = shift_paths(spread,shape[0],drifts)
            match_spectrum(clutter,power,dc)
            shifted,aliased = shifted_columns(clutter[:,:,pair],reference_cycles[pair],cycles[0],0)
            np.testing.assert_allclose(aliased,cycles[[1,0]],atol=1e-12,rtol=0)
            clutter[:,:,pair] = shifted
            if clutter_initial_phase_deg:
                # Rotate the nonzero columns for the whole sequence to preserve frame slopes.
                clutter[:,:,:center] *= clutter_rotation
                clutter[:,:,center+1:] *= clutter_rotation
                np.testing.assert_allclose(column_power(clutter),power,atol=1e-9,rtol=1e-12)
                np.testing.assert_array_equal(clutter[:,:,center],dc)
            start = clutter[0,cell[0],cell[1]]
            expected = starts.setdefault(name,start)
            np.testing.assert_allclose(start,expected,atol=1e-10,rtol=1e-12)
            context = dict(replicate=rep,sigma_bins=WIDTH,coherence=coherence,frame_period_s=FRAME_PERIOD_S,
                           scenario=name,main_speed_m_s=truth[MAIN,1],target_cycles_per_frame=cycles[0],
                           drift_36_bins=drifts[0],drift_39_bins=drifts[1],drift_43_bins=drifts[2],
                           anchor_range_bin=cell[0],anchor_doppler_bin=cell[1]-center)
            if include_false_alarms:
                empty = scale*clutter
                np.add(noise,empty,out=empty)
                records = []
                collect(measure_empty(empty,fixed,detectors,regs,variance,masks),context,records)
                false_alarms.extend(r for r in records if r["cells"] == LOCAL)
                del empty, records
            without = target_scale*clutter
            np.add(noise,without,out=without)
            without += weak
            del clutter,shifted
            rotations = [(a,rotation_for_angle(paths,phase,cell,start,a)) for a in angles]
            for a,rotation in rotations:
                reference = paths[0,cell[0],cell[1]]*phase[0,0]*start.conjugate()
                np.testing.assert_allclose(rotation*reference/abs(reference),np.exp(1j*np.deg2rad(a)),
                                           atol=1e-12,rtol=0)
            metrics.extend(dict(context,**m) for m in angle_evaluator(mvp,without,truth,paths,phase,rotations,
                                                                   fixed,detectors,regs,variance,np.nonzero(masks[-1]),
                                                                   check_angle=40 if rep == 1 and name == SCENARIOS[0] else None))
            del without
            print(f"Group {rep} | {name} complete",flush=True)
        del noise
        on_group(rep,metrics,false_alarms)


def main():
    metrics,false_alarms = [],[]

    def save_group(rep, measured, measured_false_alarms):
        metrics.extend(measured)
        false_alarms.extend(measured_false_alarms)
        write_rows("metrics",metrics)
        write_rows("false_alarms",false_alarms)
        write_rows("boundaries",list(boundaries(metrics)))

    measure_replicates(ANGLES,REPLICATES,save_group)
    plot_results(metrics,false_alarms)


if __name__ == "__main__":
    main()
