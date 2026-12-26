"""Test causal phase compensation in the Phase 6 history guard at 3.1 ms."""

import csv
from pathlib import Path

import numpy as np

from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, random_phases,
    rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_range_drift import DRIFT_REGIONS, receive
from ofdm_isac_clutter_range_separation import TARGET_GROUPS, accepted_case, associated_main, range_cases
from ofdm_isac_history_target_guard import (
    COHERENCE_GATE, HISTORY_LENGTH, METHODS, MIN_HISTORY, protected_history,
)
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, WIDTHS, gate_scores, in_gate_power, phase_history, target_components
from ofdm_isac_online_background import ABSORPTION_DB, PHASES, peaks_for_score
from ofdm_isac_per_path_registration import PathRegistration


OUTPUT_DIR = Path(__file__).resolve().parent
NEW_METHOD = "phase_slope_guarded_per_path_ca_cfar"
FFT_POINTS = 256
FIT_METHODS = (*METHODS[-2:], NEW_METHOD)


def compensated_samples(samples):
    """Estimate one rotating component per fit cell using only preceding frames."""
    residual = samples.copy()
    applied = np.zeros(samples.shape, dtype=bool)
    slopes = np.zeros(samples.shape)
    frequencies = np.fft.fftfreq(FFT_POINTS)
    for t in range(MIN_HISTORY, len(samples)):
        past = samples[max(0,t-HISTORY_LENGTH):t]
        count = len(past)
        spectrum = np.fft.fft(past, n=FFT_POINTS, axis=0)/count
        bins = np.argmax(abs(spectrum), axis=0)
        amplitude = np.take_along_axis(spectrum, bins[None,...], axis=0)[0]
        coherent = abs(amplitude)**2
        variance = np.maximum(np.mean(abs(past)**2, axis=0)-coherent, 0)*count/(count-1)
        # Under iid circular Gaussian noise, one fixed-frequency statistic has
        # tail (1 + gate/(count-1))**(-(count-1)). Bound the search by a union bound.
        gate = (count-1)*np.expm1((COHERENCE_GATE+np.log(FFT_POINTS))/(count-1))
        applied[t] = count*coherent > gate*variance
        slopes[t] = frequencies[bins]
        prediction = amplitude*np.exp(2j*np.pi*slopes[t]*count)
        residual[t] -= np.where(applied[t], prediction, 0)
    return residual, applied, slopes


def fit_histories(reg, samples, variance):
    residual, applied, slopes = compensated_samples(samples/np.sqrt(variance))
    guarded, original_applied = protected_history(reg, samples, variance)
    return (reg.history(samples, variance), guarded, reg.history(residual, 1)), applied, slopes, original_applied


def verify_compensation(reg):
    cycles = np.array([-0.421875,0.1640625,0.3125])
    t = np.arange(96)[:,None,None]
    clean = np.zeros((96,len(reg.rows),2), dtype=complex)
    for (r,b), slope in zip(((0,0),(0,1),(1,0)),cycles,strict=True):
        clean[:,r,b] = (2+3j)*np.exp(2j*np.pi*t[:,0,0]*slope)
    residual, applied, slopes = compensated_samples(clean)
    assert not applied[:MIN_HISTORY].any() and not applied[:,1,1].any()
    assert applied[HISTORY_LENGTH:,0,:].all() and applied[HISTORY_LENGTH:,1,0].all()
    np.testing.assert_allclose(slopes[HISTORY_LENGTH,0,:], cycles[:2], atol=0, rtol=0)
    np.testing.assert_allclose(residual[HISTORY_LENGTH:], 0, atol=2e-12, rtol=0)
    off_grid = np.exp(2j*np.pi*t*0.1625)
    reduced, active, slope = compensated_samples(off_grid)
    assert active[HISTORY_LENGTH:].all()
    np.testing.assert_allclose(slope[HISTORY_LENGTH:], 0.1625, atol=0.5/FFT_POINTS, rtol=0)
    assert abs(reduced[HISTORY_LENGTH:]).max() < 0.27
    changed = clean.copy()
    changed[30:] *= 5j
    a, b = fit_histories(reg, clean, 1)[0][-1], fit_histories(reg, changed, 1)[0][-1]
    np.testing.assert_array_equal(a[:31], b[:31])
    for old, new in zip(compensated_samples(clean)[1:], compensated_samples(changed)[1:], strict=True):
        np.testing.assert_array_equal(old[:31], new[:31])


def measure_target(mvp, z_without, truth, components, phase, fixed, reg, ca, variance, cycles):
    rfit, bfit = reg.rows[:,None], reg.doppler_pair
    cells = z_without[:,rfit,bfit]
    injection = np.einsum("tq,qrb->trb", phase, components[:,rfit,bfit])
    present, applied, slopes, original_applied = fit_histories(reg, cells+injection, variance)
    absent, absent_applied, _, _ = fit_histories(reg, cells, variance)
    rows, cols, power = in_gate_power(mvp, truth, components, phase, reg)
    penalty = [10*np.log10(gate_scores(reg,rows,cols,power,no)/gate_scores(reg,rows,cols,power,yes))
               for yes,no in zip(present,absent,strict=True)]
    raw = np.zeros((len(FIT_METHODS),len(cells)),dtype=bool)
    removed = np.zeros_like(raw)
    active = sorted({t for w in PHASES.values() for t in range(*w.indices(len(cells)))})
    for t in active:
        full = z_without[t]+phase[t,0]*components[0]+phase[t,1]*components[1]
        for received, dst in ((full,raw),(z_without[t],removed)):
            for j, history in enumerate(present):
                score = reg.score(received,history[t],fixed)
                dst[j,t] = associated_main(mvp,peaks_for_score(score,ca(score)),truth)
    confirmed = raw & ~removed
    # The simulated slope is used only offline, on the strongest direct-path fit cell.
    direct_cell = np.unravel_index(np.argmax(abs(components[0,rfit,bfit])), applied.shape[1:])
    selected = applied[:,direct_cell[0],direct_cell[1]]
    error = slopes[:,direct_cell[0],direct_cell[1]]-cycles[0]
    hit = selected & (abs(error-np.round(error)) <= 1/HISTORY_LENGTH)
    for window, w in PHASES.items():
        for j, method in enumerate(FIT_METHODS):
            yield dict(phase=window,method=method,frames=len(confirmed[j,w]),
                       raw_detected_frames=raw[j,w].sum(),removed_gate_frames=removed[j,w].sum(),
                       ambiguous_frames=(raw[j,w] & removed[j,w]).sum(),confirmed_detected_frames=confirmed[j,w].sum(),
                       confirmed_pd=confirmed[j,w].mean(),
                       absorption_max_db=penalty[j][w].max(),absorption_mean_db=penalty[j][w].mean(),
                       absorption_gt_1db_frames=(penalty[j][w] > ABSORPTION_DB).sum(),
                       protected_cell_updates=(original_applied[w].sum() if j == 1 else applied[w].sum() if j == 2 else ""),
                       removed_sequence_updates=absent_applied[w].sum() if j == 2 else "",
                       direct_cell_updates=selected[w].sum() if j == 2 else "",
                       direct_slope_hits=hit[w].sum() if j == 2 else "",
                       new_only_frames=(confirmed[2,w] & ~confirmed[1,w]).sum() if j == 2 else "",
                       original_only_frames=(~confirmed[2,w] & confirmed[1,w]).sum() if j == 2 else "")


def measure_empty(background, fixed, reg, ca, variance, masks):
    histories, applied, _, _ = fit_histories(reg, background[:,reg.rows[:,None],reg.doppler_pair], variance)
    for window, w in PHASES.items():
        counts = np.zeros((len(FIT_METHODS),len(masks)),dtype=int)
        for t in range(*w.indices(len(background))):
            for j, history in enumerate(histories):
                flags = ca(reg.score(background[t],history[t],fixed))
                counts[j] += [np.count_nonzero(flags[mask]) for mask in masks]
        yield window, counts, applied[w].sum()


def plot_results(metrics, false_alarms):
    fig, axes = plt.subplots(1, 3, figsize=(12,4), layout="constrained")
    labels = ("CA-CFAR", "Mean removal", "Fixed map", "Single ref.", "Per path", "History guard", "Phase slope guard")
    x = np.arange(len(labels))
    x_absorption = np.arange(len(labels)-3)
    for j, offset in enumerate(("-1","0")):
        confirmed, absorbed = [], []
        for method in (*METHODS,NEW_METHOD):
            rows = [r for r in metrics if r["phase"] == "late" and r["prior_affected"] == "True"
                    and r["target_offset_bins"] == offset and r["method"] == method]
            frames = sum(int(r["frames"]) for r in rows)
            confirmed.append(100*sum(int(r["confirmed_detected_frames"]) for r in rows)/frames)
            if method in (*METHODS[3:],NEW_METHOD):
                absorbed.append(100*sum(int(r["absorption_gt_1db_frames"]) for r in rows)/frames)
        axes[0].bar(x+(j-0.5)*0.36,confirmed,width=0.36,label=("Adjacent","Co-located")[j])
        axes[1].bar(x_absorption+(j-0.5)*0.36,absorbed,width=0.36)
    axes[0].legend(fontsize=8)
    for j, window in enumerate(PHASES):
        values = []
        for m in (*METHODS,NEW_METHOD):
            local = [r for r in false_alarms if r["phase"] == window and
                     r["cells"] == "moving_clutter_range_bands" and r["method"] == m]
            values.append(100*sum(int(r["false_alarms"]) for r in local)/sum(int(r["cuts"]) for r in local))
        axes[2].bar(x+(j-0.5)*0.36,values,width=0.36,label=window.capitalize())
    axes[2].legend(fontsize=8)
    for ax, title, ylabel in zip(axes,("Confirmed detections","Target attenuation > 1 dB","Local false alarms"),
                                 ("Late frames (%)","Late frames (%)","Local cells (%)"),strict=True):
        ax.set(title=title,ylabel=ylabel)
        ax.tick_params(axis="x",labelrotation=65)
        ax.grid(axis="y",alpha=0.25)
    axes[0].set(xticks=x,xticklabels=labels)
    axes[1].set(xticks=x_absorption,xticklabels=labels[3:])
    axes[2].set(xticks=x,xticklabels=labels)
    fig.savefig(OUTPUT_DIR/"isac_phase_slope_guard_comparison.png",dpi=170)
    plt.close(fig)


def main():
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"],mvp["N_SYMBOLS"])
    frames = mvp["N_TRIALS"]
    tx = mvp["qpsk_map"](rng(mvp,DATA_KEY).integers(0,2,size=(*shape,2),dtype=np.int8))
    ca = mvp["cfar_detections"]
    static = static_clutter(mvp,tx,mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS),shape[1]//2]
    phases = random_phases(mvp,CLUTTER_PHASE_KEY,frames,shape[1])
    noise_std = abs(mvp["ALPHA"])*np.sqrt(10**(-SENSING_SNR_DB/10))
    gen = rng(mvp,SENSING_KEY)
    noises = [rd_spectrum(noise_std*mvp["complex_noise"](gen,shape),tx) for _ in range(frames)]
    targets = {}
    for group, speed in zip(TARGET_GROUPS,(0.5,1),strict=True):
        case = accepted_case(mvp,tx,speed*mvp["DELTA_V_M_S"])
        weak, scenes = range_cases(mvp,tx,case)
        scale = np.sqrt(mean_power(case[3])*10**(CLUTTER_DB/10))
        targets[group] = (weak,scale,{info["separation_label"]:(truth,target_components(mvp,tx,truth,full-weak))
                                    for info,truth,full in scenes if info["separation_label"] in ("-1","0")})
    scale = np.sqrt(mean_power(accepted_case(mvp,tx,25)[3])*10**(CLUTTER_DB/10))
    fixed = background_gain(mvp,tx,static,scale,noise_std)
    reg = PathRegistration(fixed)
    verify_compensation(reg)
    with (OUTPUT_DIR/"isac_interframe_phase_metrics.csv").open(encoding="utf-8",newline="") as f:
        prior = {(float(r["sigma_bins"]),r["scenario"],r["target_group"],r["target_offset_bins"],r["phase"],r["method"]):r
                 for r in csv.DictReader(f) if r["schedule"] == "period_3p1_ms"}
    with (OUTPUT_DIR/"isac_interframe_phase_false_alarms.csv").open(encoding="utf-8",newline="") as f:
        prior_false = {(float(r["sigma_bins"]),r["scenario"],r["phase"],r["cells"],r["method"]):r
                       for r in csv.DictReader(f)}
    metrics, false_alarms = [], []
    for sigma in WIDTHS:
        lines, _ = clutter_spectrum(mvp,tx,phases,sigma,static)
        for name, drifts in ((*LADDER,*DIAGNOSTICS) if sigma == 0.85 else LADDER):
            if name.startswith("common_"):
                continue
            key = (sigma,name)
            clutter, _ = shift_paths(lines,shape[0],drifts)
            empty = np.array(list(receive(noises,clutter,scale)))
            masks = independent_masks(mvp,shape,drifts)
            for w, counts, updates in measure_empty(empty,fixed,reg,ca,noise_std**2,masks):
                for k, cell in enumerate(DRIFT_REGIONS):
                    old = [prior_false[(*key,w,cell,m)] for m in METHODS]
                    assert all(counts[j,k] == int(old[j+4]["false_alarms"]) for j in (0,1))
                    cuts = int(old[0]["cuts"])
                    row = dict(old[0],method=NEW_METHOD,false_alarms=counts[2,k],
                               pfa=counts[2,k]/cuts if cuts else np.nan,protected_cell_updates=updates)
                    false_alarms.extend([dict(r,protected_cell_updates="") for r in old]+[row])
            del empty
            for group, (weak,target_scale,scenes) in targets.items():
                z_without = np.array(list(receive(noises,clutter,target_scale)))+weak
                for offset, (truth,components) in scenes.items():
                    case = (*key,group,offset)
                    if (*case,"late",METHODS[0]) not in prior:
                        continue
                    phase, cycles = phase_history(mvp,FRAME_PERIOD_S,truth,frames)
                    for r in measure_target(mvp,z_without,truth,components,phase,fixed,reg,ca,noise_std**2,cycles):
                        context = prior[(*case,r["phase"],METHODS[0])]
                        if r["method"] == FIT_METHODS[0]:
                            for method in METHODS[:4]:
                                old = prior[(*case,r["phase"],method)]
                                metrics.append(old)
                        if r["method"] != NEW_METHOD:
                            old = prior[(*case,r["phase"],r["method"])]
                            for field in ("raw_detected_frames","removed_gate_frames","ambiguous_frames",
                                          "confirmed_detected_frames","absorption_gt_1db_frames"):
                                assert r[field] == int(old[field]), (case,r["method"],field)
                            for field in ("absorption_max_db","absorption_mean_db"):
                                np.testing.assert_allclose(r[field],float(old[field]),atol=1e-12,rtol=0)
                            if r["method"] == FIT_METHODS[1]:
                                assert r["protected_cell_updates"] == int(old["protected_cell_updates"])
                            metrics.append(old)
                        else:
                            metrics.append(dict(context,**r))
                del z_without
            print(f"Doppler sigma {sigma:.2f} | {name} complete",flush=True)
            del clutter
    for output, rows in (("metrics",metrics),("false_alarms",false_alarms)):
        fields = list(dict.fromkeys(k for row in rows for k in row))
        with (OUTPUT_DIR/f"isac_phase_slope_guard_{output}.csv").open("w",encoding="utf-8",newline="") as out:
            writer = csv.DictWriter(out,fieldnames=fields,lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot_results(metrics,false_alarms)


if __name__ == "__main__":
    main()
