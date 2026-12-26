"""Evaluate causal F-ratio symmetry-gated phase-slope compensation and ablations on Phase 6."""

from collections import defaultdict
import csv
import gc
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.stats import f as f_dist

import ofdm_isac_phase_boundary_replicates as shared
from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_coherence import ALL_METHODS, SCENARIOS, WIDTH, column_power, match_spectrum, phase_model
from ofdm_isac_clutter_initial_phase_replicates import COHERENCES, PHASE_OFFSETS, PREFIX as FIXED_PREFIX
from ofdm_isac_clutter_slope_gap import shifted_columns
from ofdm_isac_coherence_midpoint import OUTPUT_DIR, read_rows, write_rows
from ofdm_isac_gate_decomposition import close_memmap, prepare_targets, score_from_power
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_initial_phase import NEW, OLD, rotation_for_angle
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, gate_scores
from ofdm_isac_interframe_range_walk import PREFIX as WALK_PREFIX
from ofdm_isac_motion_scoring import SparseCFAR, gate_history
from ofdm_isac_online_background import ABSORPTION_DB, ALPHA, PHASES, SHIFT_GRID
from ofdm_isac_per_path_registration import PathRegistration
from ofdm_isac_phase_cycle_replicates import GRID, REPLICATES
from ofdm_isac_phase_slope_guard import compensated_samples


PREFIX = "isac_symmetry_gated_guard"
K_EFF = (2.0 - ALPHA) / ALPHA  # Exact EMA effective sample size: (2 - 1/8) / (1/8) = 15.0
TAU_F99 = float(f_dist.ppf(0.99, 2.0 * K_EFF, 2.0 * K_EFF))
TAU_F995 = float(f_dist.ppf(0.995, 2.0 * K_EFF, 2.0 * K_EFF))

PROPOSED = "symmetry_gated_phase_slope_ca_cfar"
ABLATION_F995 = "symmetry_gated_phase_slope_f995_ca_cfar"
ABLATION_TRI = "tri_doppler_median_per_path_ca_cfar"
CANDIDATE_METHODS = (PROPOSED, ABLATION_F995, ABLATION_TRI)
SINGLE = ALL_METHODS[3]


def symmetry_gated_history(reg, samples, variance, tau=TAU_F99):
    """Apply causal phase-slope subtraction only when +-1 EMA power breaks clutter symmetry."""
    norm = samples / np.sqrt(variance)
    residual, applied, _ = compensated_samples(norm)
    total = reg.profile + 1.0  # Causal EMA of total normalized power (clutter + noise)
    gated = norm.copy()
    gate_open = np.zeros(samples.shape, dtype=bool)
    for t in range(len(samples)):
        if t > 0:
            s0 = np.maximum(total[:, 0], 1e-6)
            s1 = np.maximum(total[:, 1], 1e-6)
            allow0 = s0 > tau * s1
            allow1 = s1 > tau * s0
            gate_open[t, :, 0] = allow0
            gate_open[t, :, 1] = allow1
            gated[t, :, 0] = np.where(allow0, residual[t, :, 0], norm[t, :, 0])
            gated[t, :, 1] = np.where(allow1, residual[t, :, 1], norm[t, :, 1])
        total = (1.0 - ALPHA) * total + ALPHA * (abs(norm[t]) ** 2)
    return reg.history(gated, 1.0), gate_open & applied


def tri_doppler_median_history(reg, full_frames, fixed_gain, variance):
    """Causal calibrated-normalized median over (-1, 0, +1) Doppler columns (no FFT slope search)."""
    center = fixed_gain.shape[1] // 2
    cols = np.array([center - 1, center, center + 1])
    cal = 1.0 / fixed_gain - 1.0
    ref_sum = 0.5 * (
        np.maximum(cal[reg.anchors, center - 1], 0.0).sum()
        + np.maximum(cal[reg.anchors, center + 1], 0.0).sum()
    )
    weights = np.array([np.maximum(cal[reg.anchors, c], 0.0).sum() / ref_sum for c in cols])
    profile = cal[np.ix_(reg.rows, cols)] / weights[None, :]
    previous = np.full(3, reg.center, dtype=int)
    history = np.empty((len(full_frames), 3), dtype=int)
    samples = full_frames[:, reg.rows[:, None], cols]
    for t, received in enumerate(samples):
        if t > 0:
            obs_vec = np.partition(profile, 1, axis=1)[:, 1]
            previous = reg.fit(obs_vec, previous)
        history[t] = previous
        obs = (abs(received) ** 2 / variance - 1.0) / weights[None, :]
        profile = (1.0 - ALPHA) * profile + ALPHA * obs
    return history


def verify_causality(reg, fixed_gain):
    """Ensure changing frames t>=30 cannot affect fitted histories through frame 30."""
    gen = np.random.default_rng(20261224)
    shape = fixed_gain.shape
    frames = np.zeros((64, *shape), dtype=complex)
    center = shape[1] // 2
    cols = slice(center - 1, center + 2)
    frames[:, reg.rows, cols] = gen.standard_normal((64, len(reg.rows), 3)) + 1j * gen.standard_normal((64, len(reg.rows), 3))
    altered = frames.copy()
    altered[30:] *= 5j
    s_orig = frames[:, reg.rows[:, None], reg.doppler_pair]
    s_alt = altered[:, reg.rows[:, None], reg.doppler_pair]
    h0, a0 = symmetry_gated_history(reg, s_orig, 1.0, TAU_F99)
    h1, a1 = symmetry_gated_history(reg, s_alt, 1.0, TAU_F99)
    np.testing.assert_array_equal(h0[:31], h1[:31])
    np.testing.assert_array_equal(a0[:30], a1[:30])
    t0 = tri_doppler_median_history(reg, frames, fixed_gain, 1.0)
    t1 = tri_doppler_median_history(reg, altered, fixed_gain, 1.0)
    np.testing.assert_array_equal(t0[:31], t1[:31])


def checkpoint(directory, kind, offset, rho, rep):
    return directory / f"{kind}_{offset}_{round(1000 * rho)}_{rep}.csv"


def measure_candidate_slice(offset, rho, groups, directory):
    """Evaluate all 3 candidate methods on empty, fixed (static gate), and walk (dynamic gate)."""
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    frames = mvp["N_TRIALS"]
    center = shape[1] // 2
    tx = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    static = static_clutter(mvp, tx, mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS), center]
    iid = random_phases(mvp, CLUTTER_PHASE_KEY, frames, shape[1])
    bins = np.arange(shape[1]) - center
    reference_cycles = (bins - 0.2 * np.sign(bins)) * FRAME_PERIOD_S / (shape[1] * mvp["T_SYM_S"])
    reference_cycles -= np.round(reference_cycles)
    noise_std = abs(mvp["ALPHA"]) * np.sqrt(10 ** (-SENSING_SNR_DB / 10))
    variance = noise_std ** 2
    scale = np.sqrt(mean_power(shared.accepted_case(mvp, tx, 25)[3]) * 10 ** (CLUTTER_DB / 10))
    fixed_gain = background_gain(mvp, tx, static, scale, noise_std)
    reg = PathRegistration(fixed_gain)
    sparse = SparseCFAR(mvp, shape)
    pair = reg.doppler_pair

    case = shared.accepted_case(mvp, tx, mvp["DELTA_V_M_S"])
    weak, scenes = shared.range_cases(mvp, tx, case)
    _, truth, full = next(s for s in scenes if s[0]["separation_label"] == "0")
    paths = shared.target_components(mvp, tx, truth, full - weak)
    phase, cycles = shared.phase_history(mvp, FRAME_PERIOD_S, truth, frames)
    r_anc, b_anc = np.unravel_index(np.argmax(abs(paths[0, reg.rows[:, None], pair])), (len(reg.rows), 2))
    cell = (reg.rows[r_anc], pair[b_anc])
    target_scale = np.sqrt(mean_power(case[3]) * 10 ** (CLUTTER_DB / 10))
    zero = clutter_spectrum(mvp, tx, iid, WIDTH, static)[0]
    controls = {}
    for name, drifts in (*LADDER, *DIAGNOSTICS):
        if name in SCENARIOS:
            base, _ = shift_paths(zero, shape[0], drifts)
            controls[name] = drifts, column_power(base), base[:, :, center].copy(), independent_masks(mvp, shape, drifts)
            del base

    fixed_target = np.load(directory / "fixed_target.npy", mmap_mode="r")
    walk_target = np.load(directory / "walk_target.npy", mmap_mode="r")
    truths_static = np.load(directory / "truth_static.npy")
    truths_walk = np.load(directory / "truth_walk.npy")
    tri_cols = np.array([center - 1, center, center + 1])
    clutter_rot = np.exp(1j * np.deg2rad(offset))
    buf_y = np.empty_like(fixed_gain)
    buf_n = np.empty_like(fixed_gain)
    active = sorted({t for w in PHASES.values() for t in range(*w.indices(frames))})

    def fit_candidates(full_arr, pair_samples):
        h99, act99 = symmetry_gated_history(reg, pair_samples, variance, TAU_F99)
        h995, act995 = symmetry_gated_history(reg, pair_samples, variance, TAU_F995)
        htri = tri_doppler_median_history(reg, full_arr, fixed_gain, variance)
        return (h99, h995, htri), (act99, act995, None)

    try:
        for rep in groups:
            fa_rows, fix_rows, wlk_rows = [], [], []
            gen = shared.replicate_rng(mvp, SENSING_KEY, rep)
            noise = np.empty((frames, *shape), dtype=complex)
            for t in range(frames):
                noise[t] = rd_spectrum(noise_std * mvp["complex_noise"](gen, shape), tx)
            jitter = shared.jitter_for_replicate(mvp, iid, rep)
            spread = clutter_spectrum(mvp, tx, phase_model(jitter, reference_cycles, rho), WIDTH, static)[0]

            for name, (drifts, power_ref, dc, masks) in controls.items():
                drifts_arr = np.asarray(drifts, dtype=float)
                clutter, _ = shift_paths(spread, shape[0], drifts)
                match_spectrum(clutter, power_ref, dc)
                shifted, _ = shifted_columns(clutter[:, :, pair], reference_cycles[pair], cycles[0], 0)
                clutter[:, :, pair] = shifted
                if offset:
                    clutter[:, :, :center] *= clutter_rot
                    clutter[:, :, center + 1:] *= clutter_rot
                start = clutter[0, cell[0], cell[1]]
                loc_r, loc_b = np.nonzero(masks[-1])
                rotations = [(a, rotation_for_angle(paths, phase, cell, start, a)) for a in GRID]
                ctx = dict(
                    clutter_initial_phase_deg=offset, replicate=rep, sigma_bins=WIDTH, coherence=rho,
                    frame_period_s=FRAME_PERIOD_S, scenario=name, main_speed_m_s=truth[0, 1],
                    target_cycles_per_frame=cycles[0], drift_36_bins=drifts[0], drift_39_bins=drifts[1],
                    drift_43_bins=drifts[2], anchor_range_bin=cell[0], anchor_doppler_bin=cell[1] - center,
                )

                # 1. Independent target-free local false alarms
                empty = scale * clutter
                np.add(noise, empty, out=empty)
                eh, eact = fit_candidates(empty, empty[:, reg.rows[:, None], pair])
                eflags = np.zeros((3, frames), dtype=int)
                for t in active:
                    pt = abs(empty[t]) ** 2
                    ft_g = pt * fixed_gain
                    cache = {}
                    for m_i in range(3):
                        idx = eh[m_i][t]
                        key = (int(idx[0]), int(idx[1]), int(idx[2]))
                        if key not in cache:
                            sc = score_from_power(reg, pt, ft_g, idx, buf_n)
                            cache[key] = int(sparse.flags(sc, loc_r, loc_b, False).sum())
                        eflags[m_i, t] = cache[key]
                for ph_name, w in PHASES.items():
                    n_fr = len(range(*w.indices(frames)))
                    cuts = n_fr * len(loc_r)
                    for m_i, m_name in enumerate(CANDIDATE_METHODS):
                        fa_cnt = int(eflags[m_i, w].sum())
                        err = abs(SHIFT_GRID[eh[m_i][w]] - drifts_arr[None, :])
                        fa_rows.append(dict(
                            **ctx, phase=ph_name, method=m_name, cells="local_clutter_window",
                            frames=n_fr, cuts=cuts, false_alarms=fa_cnt, pfa=fa_cnt / cuts,
                            path0_mae=float(err[:, 0].mean()), path1_mae=float(err[:, 1].mean()),
                            path2_mae=float(err[:, 2].mean()),
                            active_rate=float(eact[m_i][w].mean()) if eact[m_i] is not None else 0.0,
                        ))
                del empty

                # 2. Target-present streams: fixed (static gate) and walk (dynamic gate)
                without = target_scale * clutter
                np.add(noise, without, out=without)
                without += weak
                del clutter, shifted
                w_pair = without[:, reg.rows[:, None], pair]
                ah, _ = fit_candidates(without, w_pair)

                no_power = {t: abs(without[t]) ** 2 for t in active}
                no_fixed = {t: no_power[t] * fixed_gain for t in active}

                for echo_name, tgt, trs, dest in (
                    ("fixed", fixed_target, truths_static, fix_rows),
                    ("walk", walk_target, truths_walk, wlk_rows),
                ):
                    rg, bg, pg, gates = gate_history(mvp, trs, tgt, reg)
                    no_w = [gate_scores(reg, rg, bg, pg, h) for h in ah]
                    t_pair = tgt[:, reg.rows[:, None], pair]
                    # Lightweight 3-column target slice for tri_doppler_median_history
                    t_tri = tgt[:, reg.rows[:, None], tri_cols]
                    w_tri = without[:, reg.rows[:, None], tri_cols]
                    cal = 1.0 / fixed_gain - 1.0
                    ref_sum = 0.5 * (
                        np.maximum(cal[reg.anchors, center - 1], 0.0).sum()
                        + np.maximum(cal[reg.anchors, center + 1], 0.0).sum()
                    )
                    tri_w = np.array([np.maximum(cal[reg.anchors, c], 0.0).sum() / ref_sum for c in tri_cols])
                    tri_init = cal[np.ix_(reg.rows, tri_cols)] / tri_w[None, :]

                    def fast_tri_history(comb_tri):
                        prof = tri_init.copy()
                        prev = np.full(3, reg.center, dtype=int)
                        hist = np.empty((frames, 3), dtype=int)
                        for tt, rec in enumerate(comb_tri):
                            if tt > 0:
                                prev = reg.fit(np.partition(prof, 1, axis=1)[:, 1], prev)
                            hist[tt] = prev
                            prof = (1.0 - ALPHA) * prof + ALPHA * ((abs(rec) ** 2 / variance - 1.0) / tri_w[None, :])
                        return hist

                    tracks = []
                    acts = []
                    for _, rot in rotations:
                        h99, a99 = symmetry_gated_history(reg, w_pair + rot * t_pair, variance, TAU_F99)
                        h995, a995 = symmetry_gated_history(reg, w_pair + rot * t_pair, variance, TAU_F995)
                        htri = fast_tri_history(w_tri + rot * t_tri)
                        tracks.append((h99, h995, htri))
                        acts.append((a99, a995, None))
                    penalty = np.array([[10.0 * np.log10(nw / gate_scores(reg, rg, bg, pg, h))
                                         for nw, h in zip(no_w, tr, strict=True)] for tr in tracks])
                    raw = np.zeros((len(rotations), 3, frames), dtype=bool)
                    removed = np.zeros_like(raw)
                    local_rem = np.zeros(raw.shape, dtype=int)

                    for t in active:
                        gt = gates[t]
                        p_no, f_no = no_power[t], no_fixed[t]
                        no_cache = {}
                        for i, (_, rot) in enumerate(rotations):
                            full_t = without[t] + rot * tgt[t]
                            p_yes = abs(full_t) ** 2
                            f_yes = p_yes * fixed_gain
                            yes_cache = {}
                            for m_i in range(3):
                                idx = tracks[i][m_i][t]
                                key = (int(idx[0]), int(idx[1]), int(idx[2]))
                                if key not in yes_cache:
                                    sc_y = score_from_power(reg, p_yes, f_yes, idx, buf_y)
                                    yes_cache[key] = sparse.main_detected(sc_y, gt, False)
                                raw[i, m_i, t] = yes_cache[key]
                                if key not in no_cache:
                                    sc_n = score_from_power(reg, p_no, f_no, idx, buf_n)
                                    no_cache[key] = (
                                        sparse.main_detected(sc_n, gt, False),
                                        int(sparse.flags(sc_n, loc_r, loc_b, False).sum()),
                                    )
                                removed[i, m_i, t], local_rem[i, m_i, t] = no_cache[key]

                    confirmed = raw & ~removed
                    for i, (angle, rot) in enumerate(rotations):
                        rot_deg = float(np.rad2deg(np.angle(rot)))
                        for ph_name, w in PHASES.items():
                            n_fr = len(confirmed[i, 0, w])
                            for m_i, m_name in enumerate(CANDIDATE_METHODS):
                                loss = penalty[i, m_i, w]
                                err = abs(SHIFT_GRID[tracks[i][m_i][w]] - drifts_arr[None, :])
                                dest.append(dict(
                                    **ctx, relative_phase_deg=angle, rotation_deg=rot_deg,
                                    phase=ph_name, method=m_name, frames=n_fr,
                                    raw_detected_frames=int(raw[i, m_i, w].sum()),
                                    removed_gate_frames=int(removed[i, m_i, w].sum()),
                                    ambiguous_frames=int((raw[i, m_i, w] & removed[i, m_i, w]).sum()),
                                    confirmed_detected_frames=int(confirmed[i, m_i, w].sum()),
                                    confirmed_pd=float(confirmed[i, m_i, w].mean()),
                                    absorption_max_db=float(loss.max()),
                                    absorption_mean_db=float(loss.mean()),
                                    absorption_gt_1db_frames=int((loss > ABSORPTION_DB).sum()),
                                    removed_local_cuts=n_fr * len(loc_r),
                                    removed_local_flags=int(local_rem[i, m_i, w].sum()),
                                    path0_mae=float(err[:, 0].mean()),
                                    path1_mae=float(err[:, 1].mean()),
                                    path2_mae=float(err[:, 2].mean()),
                                    active_rate=float(acts[i][m_i][w].mean()) if acts[i][m_i] is not None else 0.0,
                                ))
                del without, no_power, no_fixed
            del noise
            write_rows(checkpoint(directory, "fa", offset, rho, rep), fa_rows)
            write_rows(checkpoint(directory, "fixed", offset, rho, rep), fix_rows)
            write_rows(checkpoint(directory, "walk", offset, rho, rep), wlk_rows)
            print(f"SymGuard | offset {offset} deg | coherence {rho} | group {rep} saved", flush=True)
    finally:
        close_memmap(fixed_target)
        close_memmap(walk_target)
        del fixed_target, walk_target
        gc.collect()


def plot_comparison(groups):
    """Compare OLD, NEW, PROPOSED (F99), and TRI_MED across all 32 paired (offset, group) cells."""
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 7.8), layout="constrained")
    show = (
        (OLD, "History guard (OLD)", "C0", "o-"),
        (NEW, "Phase-slope guard (NEW)", "C3", "s--"),
        (PROPOSED, "Symmetry-gated F99 (Proposed)", "C2", "D-"),
        (ABLATION_TRI, "Tri-Doppler median (Ablation)", "C4", "^:"),
    )
    x = np.arange(len(PHASE_OFFSETS))

    def median_minmax(echo, metric, method, tag):
        arr = []
        for off in PHASE_OFFSETS:
            vals = [100.0 * r[f"{echo}_{tag}"] / r["exposure"] for r in groups
                    if r["clutter_initial_phase_deg"] == off and r["metric"] == metric
                    and r["phase"] == "late" and r["method"] == method]
            arr.append(vals)
        arr = np.array(arr, dtype=float)
        return np.median(arr, axis=1), arr.min(axis=1), arr.max(axis=1)

    panels = (
        (axes[0, 0], "walk", "confirmed_detection", "100", "Walk confirmed detection (ρ = 1.00)", "Scored frames (%)"),
        (axes[0, 1], "walk", "target_attenuation", "100", "Walk mis-absorption > 1 dB (ρ = 1.00)", "Scored frames (%)"),
        (axes[1, 0], "fixed", "target_free_local_false_alarms", "100", "Target-free local false alarms (ρ = 1.00)", "Local cells (%)"),
        (axes[1, 1], "walk", "held_out_local_flags", "100", "Walk held-out local flags (ρ = 1.00)", "Local cells (%)"),
    )
    for ax, echo, metric, tag, title, ylabel in panels:
        for m, label, color, style in show:
            med, lo, hi = median_minmax(echo, metric, m, tag)
            ax.fill_between(x, lo, hi, color=color, alpha=0.10)
            ax.plot(x, med, style, color=color, label=label, linewidth=1.7)
        ax.set(title=title, xlabel="Clutter initial phase offset", ylabel=ylabel,
               xticks=x, xticklabels=[f"{o}°" for o in PHASE_OFFSETS])
        ax.grid(axis="y", alpha=0.25)
    axes[0, 0].legend(fontsize=8, loc="best")
    fig.suptitle("Phase 6 symmetry-gated phase-slope guard vs baselines · ρ = 1.00 · median & min–max across 8 groups")
    fig.savefig(OUTPUT_DIR / f"{PREFIX}_comparison.png", dpi=170)
    plt.close(fig)


def collect_candidates(directory):
    """Merge candidate runs with archived baselines, verify counts, and save summaries."""
    fa_new, fix_new, wlk_new = [], [], []
    for offset in PHASE_OFFSETS:
        for rho in COHERENCES:
            for rep in REPLICATES:
                with checkpoint(directory, "fa", offset, rho, rep).open(encoding="utf-8", newline="") as f:
                    fa_new.extend(csv.DictReader(f))
                with checkpoint(directory, "fixed", offset, rho, rep).open(encoding="utf-8", newline="") as f:
                    fix_new.extend(csv.DictReader(f))
                with checkpoint(directory, "walk", offset, rho, rep).open(encoding="utf-8", newline="") as f:
                    wlk_new.extend(csv.DictReader(f))

    assert len(fa_new) == 4 * 2 * 8 * 4 * 2 * len(CANDIDATE_METHODS)
    assert len(fix_new) == 4 * 2 * 8 * 4 * 12 * 2 * len(CANDIDATE_METHODS)
    assert len(wlk_new) == 4 * 2 * 8 * 4 * 12 * 2 * len(CANDIDATE_METHODS)
    for r in (*fix_new, *wlk_new):
        assert int(r["confirmed_detected_frames"]) == int(r["raw_detected_frames"]) - int(r["ambiguous_frames"])

    # Combine with archived OLD, NEW, SINGLE, per_path for unified group-level comparison.
    keep_arch = (SINGLE, ALL_METHODS[4], OLD, NEW)
    arch_fa = [r for r in read_rows(OUTPUT_DIR / f"{FIXED_PREFIX}_false_alarms.csv", "false_alarms") if r["method"] in keep_arch]
    arch_fix = [r for r in read_rows(OUTPUT_DIR / f"{FIXED_PREFIX}_metrics.csv", "metrics") if r["method"] in keep_arch]
    arch_wlk = [r for r in read_rows(OUTPUT_DIR / f"{WALK_PREFIX}_metrics.csv", "metrics") if r["method"] in keep_arch]

    all_methods = (*keep_arch, *CANDIDATE_METHODS)
    # Build group-level paired table across (offset, metric, phase, method, rep)
    def accumulate(rows, kind):
        acc = defaultdict(lambda: [0, 0])
        if kind == "fa":
            specs = (("target_free_local_false_alarms", "false_alarms", "cuts"),)
        else:
            specs = (
                ("confirmed_detection", "confirmed_detected_frames", "frames"),
                ("target_attenuation", "absorption_gt_1db_frames", "frames"),
                ("held_out_local_flags", "removed_local_flags", "removed_local_cuts"),
            )
        for r in rows:
            off = int(r["clutter_initial_phase_deg"])
            rho = float(r["coherence"])
            rep = int(r["replicate"])
            ph = r["phase"]
            m = r["method"]
            for metric, num, den in specs:
                if r[num] == "":
                    continue
                k = (off, metric, ph, m, rep, rho)
                acc[k][0] += int(r[num])
                acc[k][1] += int(r[den])
        return acc

    fa_acc = accumulate((*arch_fa, *fa_new), "fa")
    fix_acc = accumulate((*arch_fix, *fix_new), "metrics")
    wlk_acc = accumulate((*arch_wlk, *wlk_new), "metrics")

    groups = []
    for metric, f_src, w_src in (
        ("confirmed_detection", fix_acc, wlk_acc),
        ("target_attenuation", fix_acc, wlk_acc),
        ("held_out_local_flags", fix_acc, wlk_acc),
        ("target_free_local_false_alarms", fa_acc, fa_acc),
    ):
        for off in PHASE_OFFSETS:
            for ph in ("early", "late"):
                for m in all_methods:
                    for rep in REPLICATES:
                        k0 = (off, metric, ph, m, rep, 0.925)
                        k1 = (off, metric, ph, m, rep, 1.0)
                        f0, n0 = f_src[k0]
                        f1, n1 = f_src[k1]
                        w0, wn0 = w_src[k0]
                        w1, wn1 = w_src[k1]
                        assert n0 == n1 == wn0 == wn1 > 0
                        groups.append(dict(
                            clutter_initial_phase_deg=off, metric=metric, phase=ph, method=m,
                            replicate=rep, exposure=n0,
                            fixed_0925=f0, fixed_100=f1, walk_0925=w0, walk_100=w1,
                        ))

    # Build summary table (late window, pooled 4 offsets + per offset, including path MAE for candidates)
    mae_acc = defaultdict(lambda: [[], [], [], []])
    for echo_label, rows in (("empty", fa_new), ("fixed", fix_new), ("walk", wlk_new)):
        for r in rows:
            if r["phase"] != "late":
                continue
            k = (echo_label, float(r["coherence"]), r["method"])
            mae_acc[k][0].append(float(r["path0_mae"]))
            mae_acc[k][1].append(float(r["path1_mae"]))
            mae_acc[k][2].append(float(r["path2_mae"]))
            mae_acc[k][3].append(float(r["active_rate"]))

    summary = []
    for metric in ("confirmed_detection", "target_attenuation", "held_out_local_flags", "target_free_local_false_alarms"):
        for rho, tag in ((0.925, "0925"), (1.0, "100")):
            for m in all_methods:
                sub = [r for r in groups if r["metric"] == metric and r["phase"] == "late" and r["method"] == m]
                exp = sum(r["exposure"] for r in sub)
                vf = sum(r[f"fixed_{tag}"] for r in sub)
                vw = sum(r[f"walk_{tag}"] for r in sub)
                row_s = dict(
                    coherence=rho, metric=metric, method=m, exposure=exp,
                    fixed_count=vf, fixed_pct=100.0 * vf / exp,
                    walk_count=vw, walk_pct=100.0 * vw / exp,
                )
                if m in CANDIDATE_METHODS:
                    ek = ("empty" if metric == "target_free_local_false_alarms" else "fixed", rho, m)
                    wk = ("empty" if metric == "target_free_local_false_alarms" else "walk", rho, m)
                    row_s.update(
                        fixed_p0_mae=float(np.mean(mae_acc[ek][0])),
                        walk_p0_mae=float(np.mean(mae_acc[wk][0])),
                        fixed_active_rate=float(np.mean(mae_acc[ek][3])),
                        walk_active_rate=float(np.mean(mae_acc[wk][3])),
                    )
                else:
                    row_s.update(fixed_p0_mae="", walk_p0_mae="", fixed_active_rate="", walk_active_rate="")
                summary.append(row_s)

    write_rows(OUTPUT_DIR / f"{PREFIX}_false_alarms.csv", fa_new)
    write_rows(OUTPUT_DIR / f"{PREFIX}_fixed_metrics.csv", fix_new)
    write_rows(OUTPUT_DIR / f"{PREFIX}_walk_metrics.csv", wlk_new)
    write_rows(OUTPUT_DIR / f"{PREFIX}_groups.csv", groups)
    write_rows(OUTPUT_DIR / f"{PREFIX}_summary.csv", summary)
    plot_comparison(groups)
    print(f"Saved {len(fa_new)} FA, {len(fix_new)} fixed, {len(wlk_new)} walk, {len(groups)} group, {len(summary)} summary rows", flush=True)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        prepare_targets(directory)
        for offset in PHASE_OFFSETS:
            for rho in COHERENCES:
                measure_candidate_slice(offset, rho, REPLICATES, directory)
        collect_candidates(directory)


if __name__ == "__main__":
    main()
