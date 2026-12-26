"""Phase 7A: paired fixed-point storage sensitivity of the causal ASYM_F99 tracker."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for folder in ("phase4", "phase5", "phase6"):
    sys.path.insert(0, str(ROOT / folder))

import ofdm_isac_phase6_generalization_complexity as gen
from ofdm_isac_clutter_initial_phase_replicates import PHASE_OFFSETS, COHERENCES
from ofdm_isac_phase_cycle_replicates import GRID
from ofdm_isac_phase_slope_guard import FFT_POINTS, compensated_samples
from ofdm_isac_history_target_guard import HISTORY_LENGTH, MIN_HISTORY, COHERENCE_GATE
from ofdm_isac_symmetry_gated_guard import symmetry_gated_history, TAU_F99, PROPOSED


OUTPUT = Path(__file__).resolve().parent
WIDTHS = (0, 12, 16, 20)  # 0: original double precision
# All ranges are signed powers of two, in noise-normalized units.
RANGES = dict(reference=16, amplitude=16, prediction=32, residual=32,
              total_ema=128, profile_ema=128, template=32, f_threshold=4)


def quantize(values, bits, limit):
    """Nearest-even rounding with signed saturation, returning decoded fixed-point values."""
    step = limit / (1 << (bits - 1))
    return np.clip(np.rint(values / step), -(1 << (bits - 1)), (1 << (bits - 1)) - 1) * step


class FixedTracker:
    def __init__(self, reg, bits, stage_bits=None):
        self.reg = reg
        self.bits = bits
        self.stage_bits = {} if stage_bits is None else stage_bits
        self.stats = defaultdict(lambda: np.zeros(5))  # n, energy error, peak error, saturation, input energy
        if bits:
            from copy import copy
            self.reg = copy(reg)
            self.reg.templates = self.q(reg.templates, "template")
            self.tau = float(self.q(np.array(TAU_F99), "f_threshold"))

    def word_bits(self, stage):
        return self.stage_bits.get(stage, self.bits)

    def record(self, before, after, stage):
        limit = RANGES[stage]
        bits = self.word_bits(stage)
        step = limit / (1 << (bits - 1))
        error = after - before
        a = self.stats[stage]
        a[0] += before.size
        a[1] += np.sum(error * error)
        a[2] = max(a[2], float(np.max(abs(error))))
        rounded = np.rint(before / step)
        a[3] += np.count_nonzero((rounded < -(1 << (bits - 1))) | (rounded >= (1 << (bits - 1))))
        a[4] += np.sum(before * before)

    def q(self, values, stage):
        values = np.asarray(values)
        if np.iscomplexobj(values):
            return self.q(values.real, stage) + 1j * self.q(values.imag, stage)
        result = quantize(values, self.word_bits(stage), RANGES[stage])
        self.record(values, result, stage)
        return result

    def history(self, samples, variance, trace=None, fft_cache=None):
        if not self.bits:
            return symmetry_gated_history(self.reg, samples, variance, TAU_F99)
        # FFT bins, products, reductions and fit similarity use wide intermediates;
        # persistent states and the selected coefficient/prediction are rounded.
        norm = self.q(samples / np.sqrt(variance), "reference")
        predictions = np.zeros_like(norm)
        applied = np.zeros(norm.shape, dtype=bool)
        counts = np.arange(MIN_HISTORY, len(norm))
        ref_bits = self.word_bits("reference")
        if fft_cache is not None and ref_bits in fft_cache:
            amps, past_powers, slopes = fft_cache[ref_bits]
        else:
            frequencies = np.fft.fftfreq(FFT_POINTS)
            amps = np.zeros_like(norm)
            past_powers = np.empty_like(norm.real)
            slopes = np.zeros_like(norm.real)
            for t in counts:
                past = norm[max(0, t - HISTORY_LENGTH):t]
                spec = np.fft.fft(past, n=FFT_POINTS, axis=0) / len(past)
                bins = np.argmax(abs(spec), axis=0)
                amps[t] = np.take_along_axis(spec, bins[None], axis=0)[0]
                slopes[t] = frequencies[bins]
                past_powers[t] = np.mean(abs(past) ** 2, axis=0)
            # Cache is scoped to one identical input sequence by the caller.
            if fft_cache is not None:
                fft_cache[ref_bits] = amps, past_powers, slopes
        amps = self.q(amps, "amplitude")
        for t in counts:
            count = min(t, HISTORY_LENGTH)
            coherent = abs(amps[t]) ** 2
            var = np.maximum(past_powers[t] - coherent, 0) * count / (count - 1)
            gate = (count - 1) * np.expm1((COHERENCE_GATE + np.log(FFT_POINTS)) / (count - 1))
            applied[t] = count * coherent > gate * var
            predictions[t] = amps[t] * np.exp(2j * np.pi * slopes[t] * count)
        predictions = self.q(predictions, "prediction")
        residual = self.q(norm - np.where(applied, predictions, 0), "residual")
        total = self.q(self.reg.profile + 1, "total_ema")
        profile = self.q(self.reg.profile, "profile_ema")
        hist = np.empty((len(norm), 3), dtype=int)
        previous = np.full(3, self.reg.center, dtype=int)
        opened = np.zeros(norm.shape, dtype=bool)
        # Keep the inputs to rounding for aggregated numerical diagnostics.
        pre_total, post_total = np.empty_like(norm.real), np.empty_like(norm.real)
        pre_profile, post_profile = np.empty_like(norm.real), np.empty_like(norm.real)
        norm_power = abs(norm) ** 2
        for t in range(len(norm)):
            if t:
                previous = self.reg.fit(profile.min(axis=1), previous)
                s0, s1 = np.maximum(total, 1e-6).T
                opened[t, :, 0] = s0 > self.tau * s1
                opened[t, :, 1] = s1 > self.tau * s0
            hist[t] = previous
            selected = np.where(opened[t], residual[t], norm[t])
            pre_total[t] = (1 - gen.ALPHA) * total + gen.ALPHA * norm_power[t]
            pre_profile[t] = (1 - gen.ALPHA) * profile + gen.ALPHA * (abs(selected) ** 2 - 1)
            total = post_total[t] = quantize(pre_total[t], self.word_bits("total_ema"), RANGES["total_ema"])
            profile = post_profile[t] = quantize(pre_profile[t], self.word_bits("profile_ema"), RANGES["profile_ema"])
        self.record(pre_total, post_total, "total_ema")
        self.record(pre_profile, post_profile, "profile_ema")
        if trace is not None:
            trace.update(profile=post_profile, total=post_total, slopes=slopes, applied=applied,
                         opened=opened, norm=norm)
        return hist, opened & applied


def configs():
    """Original primary validation plus all nonduplicated generalization configurations."""
    for rho in gen.COHERENCE_LADDER:
        if rho in COHERENCES:
            for offset in PHASE_OFFSETS:
                yield rho, 1.0, (0, 0, 0), offset, True
        else:
            yield rho, 1.0, (0, 0, 0), 0, False
    for rho in COHERENCES:
        for mult in gen.SPEED_MULTIPLIERS:
            if mult != 1.0:
                yield rho, mult, (0, 0, 0), 0, False
        for _, phases in gen.INTERPATH_PHASES[1:]:
            yield rho, 1.0, phases, 0, False


def compare_tracks(trackers, samples, variance):
    fft_cache = {}
    tracks = [tracker.history(samples, variance, fft_cache=fft_cache) for tracker in trackers]
    return tracks


def prepare_replicate(base, rep, directory):
    mvp, shape, frames = (base[k] for k in ("mvp", "shape", "frames"))
    tx, iid = (base[k] for k in ("tx", "iid"))
    reg, std = base["reg"], base["noise_std"]
    pair = reg.doppler_pair
    noise = np.empty((frames, *shape), complex)
    rng = gen.shared.replicate_rng(mvp, gen.SENSING_KEY, rep)
    for t in range(frames):
        noise[t] = gen.rd_spectrum(std * mvp["complex_noise"](rng, shape), tx)
    jitter = gen.shared.jitter_for_replicate(mvp, iid, rep)
    specs = {}
    for mult in gen.SPEED_MULTIPLIERS:
        case = gen.shared.accepted_case(mvp, tx, mult * mvp["DELTA_V_M_S"])
        weak, scenes = gen.shared.range_cases(mvp, tx, case)
        _, truth, full = next(s for s in scenes if s[0]["separation_label"] == "0")
        paths = gen.shared.target_components(mvp, tx, truth, full - weak)
        phase, cycles = gen.shared.phase_history(mvp, gen.FRAME_PERIOD_S, truth, frames)
        r, b = np.unravel_index(np.argmax(abs(paths[0, reg.rows[:, None], pair])), (len(reg.rows), 2))
        cell = reg.rows[r], pair[b]
        tag = f"v{round(10 * mult)}"
        targets = []
        for echo, truth_tag in (("fixed", "static"), ("walk", "walk")):
            target = np.load(directory / f"{tag}_{echo}.npy", mmap_mode="r")
            truths = np.load(directory / f"{tag}_truth_{truth_tag}.npy")
            targets.append((echo, target, gen.gate_history(mvp, truths, target, reg)))
        specs[mult] = weak, paths, phase, cycles, cell, np.sqrt(gen.mean_power(case[3]) * 10 ** (gen.CLUTTER_DB / 10)), targets
    return noise, jitter, specs


def spread_for_config(base, jitter, rho, phases):
    mvp, tx, static, cycles_ref, center = (base[k] for k in ("mvp", "tx", "static", "reference_cycles", "center"))
    spread = gen.clutter_spectrum(mvp, tx, gen.phase_model(jitter, cycles_ref, rho), gen.WIDTH, static)[0]
    if any(phases):
        rot = np.exp(1j * np.deg2rad(phases))[None, :, None]
        spread[:, :, :center] *= rot
        spread[:, :, center + 1:] *= rot
    return spread


def clutter_for_scenario(base, spread, control, cycles, offset):
    drifts, power_ref, dc, _ = control
    shape, center, pair, cycles_ref = base["shape"], base["center"], base["reg"].doppler_pair, base["reference_cycles"]
    clutter, _ = gen.shift_paths(spread, shape[0], drifts)
    gen.match_spectrum(clutter, power_ref, dc)
    clutter[:, :, pair], _ = gen.shifted_columns(clutter[:, :, pair], cycles_ref[pair], cycles[0], 0)
    if offset:
        rot = np.exp(1j * np.deg2rad(offset))
        clutter[:, :, :center] *= rot
        clutter[:, :, center + 1:] *= rot
    return clutter


def evaluation(rep, directory, suite, widths=WIDTHS, stage_bits=None):
    base = gen._setup_base()
    mvp, frames = (base[k] for k in ("mvp", "frames"))
    scale, fixed, reg, sparse = (base[k] for k in ("scale", "fixed_gain", "reg", "sparse"))
    variance = base["variance"]
    trackers = [FixedTracker(reg, bits, (stage_bits or {}).get(bits)) for bits in widths]
    pair = reg.doppler_pair
    noise, jitter, specs = prepare_replicate(base, rep, directory)

    rows = []
    buf = np.empty_like(fixed)
    for rho, mult, phases, offset, primary in configs():
        if suite == "generalization" and offset:
            continue
        angles = GRID if primary and suite == "all" else gen.ANCHOR_ANGLES
        windows = gen.PHASES if primary and suite == "all" else {"late": gen.PHASES["late"]}
        active = sorted({t for w in windows.values() for t in range(*w.indices(frames))})
        weak, paths, phase, cycles, cell, target_scale, targets = specs[mult]
        spread = spread_for_config(base, jitter, rho, phases)
        for scenario, control in base["controls"].items():
            drifts, _, _, masks = control
            clutter = clutter_for_scenario(base, spread, control, cycles, offset)
            rotations = [(a, gen.rotation_for_angle(paths, phase, cell, clutter[0, cell[0], cell[1]], a)) for a in angles]
            local = np.nonzero(masks[-1])
            context = dict(replicate=rep, coherence=rho, speed_bins=mult, speed_m_s=mult*mvp["DELTA_V_M_S"],
                           interpath_phase="_".join(map(str, phases)), clutter_phase=offset, scenario=scenario,
                           drift36=drifts[0], drift39=drifts[1], drift43=drifts[2])

            def emit(echo, angle, tracks, raw, removed, flags, penalty):
                confirmed = raw & ~removed
                for label, w in windows.items():
                    for j, bits in enumerate(widths):
                        hist, gates = tracks[j]
                        h0, a0 = tracks[0]
                        shift_error = gen.SHIFT_GRID[hist[w]] - gen.SHIFT_GRID[h0[w]]
                        d = penalty[j, w] - penalty[0, w]
                        rows.append(dict(**context, echo=echo, angle_deg=angle, window=label, bits=bits,
                                         frames=len(hist[w]), cuts=len(hist[w])*len(local[0]),
                                         confirmed=int(confirmed[j,w].sum()), raw=int(raw[j,w].sum()),
                                         removed_gate=int(removed[j,w].sum()), absorbed=int((penalty[j,w]>gen.ABSORPTION_DB).sum()),
                                         local_flags=int(flags[j,w].sum()),
                                         detection_lost=int((confirmed[0,w] & ~confirmed[j,w]).sum()),
                                         detection_gained=int((~confirmed[0,w] & confirmed[j,w]).sum()),
                                         absorb_changed=int(np.count_nonzero((penalty[j,w]>gen.ABSORPTION_DB)!=(penalty[0,w]>gen.ABSORPTION_DB))),
                                         gate_flips=int(np.count_nonzero(gates[w]!=a0[w])), gate_cells=gates[w].size,
                                         index_flips=int(np.count_nonzero(shift_error)), shift_cells=shift_error.size,
                                         shift_sq=float(np.sum(shift_error**2)), shift_max=float(np.max(abs(shift_error))),
                                         absorption_error_sq=float(np.sum(d*d)), absorption_error_max=float(np.max(abs(d)))))

            empty = scale * clutter
            empty += noise
            tracks = compare_tracks(trackers, empty[:, reg.rows[:, None], pair], variance)
            flags = np.zeros((len(widths), frames), int)
            zeros = np.zeros_like(flags, dtype=bool)
            for t in active:
                power = abs(empty[t])**2
                fg = power * fixed
                cache = {}
                for j, (h, _) in enumerate(tracks):
                    key = tuple(h[t])
                    if key not in cache:
                        cache[key] = int(sparse.flags(gen.score_from_power(reg, power, fg, h[t], buf), *local, False).sum())
                    flags[j,t] = cache[key]
            emit("empty", -1, tracks, zeros, zeros, flags, np.zeros_like(flags, dtype=float))
            del empty

            without = clutter
            without *= target_scale
            without += noise
            without += weak
            del clutter
            w_pair = without[:, reg.rows[:, None], pair]
            absent = compare_tracks(trackers, w_pair, variance)
            for echo, target, (rg, bg, pg, gates) in targets:
                t_pair = target[:, reg.rows[:, None], pair]
                no_w = [gen.gate_scores(reg, rg, bg, pg, h) for h, _ in absent]
                all_tracks = [compare_tracks(trackers, w_pair + rot*t_pair, variance) for _, rot in rotations]
                raw = np.zeros((len(rotations), len(widths), frames), bool)
                removed = np.zeros_like(raw)
                held = np.zeros_like(raw, dtype=int)
                for t in active:
                    no_cache = {}
                    no_power = abs(without[t])**2
                    no_fixed = no_power*fixed
                    for i, (_, rot) in enumerate(rotations):
                        power = abs(without[t] + rot*target[t])**2
                        fg = power*fixed
                        yes_cache = {}
                        for j, (h, _) in enumerate(all_tracks[i]):
                            key = tuple(h[t])
                            if key not in yes_cache:
                                score = gen.score_from_power(reg, power, fg, h[t], buf)
                                yes_cache[key] = sparse.main_detected(score, gates[t], False)
                            if key not in no_cache:
                                score = gen.score_from_power(reg, no_power, no_fixed, h[t], buf)
                                no_cache[key] = (sparse.main_detected(score, gates[t], False), int(sparse.flags(score,*local,False).sum()))
                            raw[i,j,t] = yes_cache[key]
                            removed[i,j,t], held[i,j,t] = no_cache[key]
                for i, (angle, _) in enumerate(rotations):
                    tracks = all_tracks[i]
                    penalty = np.array([10*np.log10(nw/gen.gate_scores(reg, rg, bg, pg, h)) for nw,(h,_) in zip(no_w,tracks)])
                    emit(echo, angle, tracks, raw[i], removed[i], held[i], penalty)
            del without
        print(f"rep {rep} rho={rho} speed={mult} phases={phases} offset={offset} done", flush=True)
    stats = []
    for tracker in trackers[1:]:
        for stage, (n, se, peak, sat, power) in tracker.stats.items():
            stats.append(dict(replicate=rep, bits=tracker.bits, stage=stage, samples=int(n), squared_error=se,
                              peak_error=peak, saturation=int(sat), input_energy=power))
    gen.write_rows(directory / f"metrics_{rep}.csv", rows)
    gen.write_rows(directory / f"numeric_{rep}.csv", stats)
    for spec in specs.values():
        for _, target, _ in spec[-1]:
            gen.close_memmap(target)
    return len(rows)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", choices=("all", "generalization"), default="all")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--work", type=Path, default=OUTPUT / "work")
    parser.add_argument("--reps", type=int, nargs="+", default=gen.REPLICATES)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    if not all((args.work / f"v{v}_{t}.npy").exists() for v in (5,10,15) for t in ("fixed", "walk", "truth_walk", "truth_static")):
        gen.prepare_speed_targets(args.work)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(evaluation, rep, args.work, args.suite) for rep in args.reps]
        for rep, job in zip(args.reps, jobs):
            print(f"rep {rep}: {job.result()} rows", flush=True)
    rows = [r for rep in args.reps for r in read_csv(args.work / f"metrics_{rep}.csv")]
    stats = [r for rep in args.reps for r in read_csv(args.work / f"numeric_{rep}.csv")]
    gen.write_rows(OUTPUT / "isac_fixed_point_metrics.csv", rows)
    gen.write_rows(OUTPUT / "isac_fixed_point_numeric.csv", stats)
    print(f"Total evaluation seconds: {time.perf_counter()-start:.2f}", flush=True)


if __name__ == "__main__":
    main()
