"""Generate Phase 7C bit-true ROM hex tables and end-to-end adaptive RTL test fixtures."""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "phase7c"))
from bittrue_runtime import (
    gen, RangeAudit, KernelClient, IntegerScorer, IntegerCFAR,
    compile_kernel, configs, prepare_replicate, spread_for_config, clutter_for_scenario,
    REF_F, COH_F,
)
from ofdm_isac_bittrue import prepare_targets, close_targets


def write_hex(path, values, bits, pad_to=None):
    mask = (1 << bits) - 1
    hex_w = (bits + 3) // 4
    arr = [int(v) & mask for v in values]
    if pad_to is not None and len(arr) < pad_to:
        arr.extend([0] * (pad_to - len(arr)))
    with path.open("w") as handle:
        for v in arr:
            handle.write(f"{v:0{hex_w}x}\n")


def main():
    work_rtl = HERE / "work" / "rtl"
    work_frames = HERE / "work" / "frames"
    work_rtl.mkdir(parents=True, exist_ok=True)
    prepare_targets(work_frames)

    base = gen._setup_base()
    reg = base["reg"]
    audit = RangeAudit()
    exe = work_frames / "bittrue_kernel.exe"
    if not exe.exists():
        exe = compile_kernel(work_frames)
    client = KernelClient(exe, reg, audit)
    scorer = IntegerScorer(reg, base["fixed_gain"], base["noise_std"], audit)
    cfar = IntegerCFAR(base["mvp"], base["shape"], audit)

    # 1. Export exact Phase 7C quantized ROM tables for RTL synthesis & simulation.
    templates_q14 = audit.encode("rtl_tpl", reg.templates, 20, 14)  # (3, 81, 12)
    for p in range(3):
        write_hex(HERE / f"tpl{p}_q14.hex", templates_q14[p].ravel(), 20, pad_to=1024)

    counts = np.arange(49)
    coh = np.zeros(49)
    coh[16:] = (counts[16:] - 1) * np.expm1((4 + np.log(256)) / (counts[16:] - 1))
    coh_q20 = np.rint(coh * (1 << COH_F)).astype(np.int64)
    write_hex(HERE / "coh_q20.hex", coh_q20, 26, pad_to=64)

    init_tot = audit.encode("rtl_init_tot", reg.profile + 1, 20, 12).ravel()
    init_prf = audit.encode("rtl_init_prf", reg.profile, 20, 12).ravel()
    write_hex(HERE / "init_total_q12.hex", init_tot, 20, pad_to=32)
    write_hex(HERE / "init_profile_q12.hex", init_prf, 20, pad_to=32)

    # excess_rom[p*16 + d] for p=0..2, d=0..10 (padded to 64 entries)
    excess_flat = np.zeros(64, dtype=np.int64)
    for p in range(3):
        for d in range(11):
            excess_flat[p * 16 + d] = int(scorer.excess[p, d])
    write_hex(HERE / "excess_q18.hex", excess_flat, 24, pad_to=64)

    # 2. Build a realistic drifting coherent clutter + walking target 120-frame sequence
    # (Replicate 1, Config 0: rho=0.925, walking target, non-zero drift scenario).
    noise, jitter, specs = prepare_replicate(base, 1, work_frames)
    try:
        rho, mult, phases, offset, _ = list(configs())[0]
        spread = spread_for_config(base, jitter, rho, phases)
        weak, paths, phase, cycles, cell, scale, targets = specs[mult]
        # Pick the 4th scenario (drifting clutter) for rich registration & F99 gating activity.
        scenario_items = list(base["controls"].items())
        scenario_name, control = scenario_items[-1]
        received = clutter_for_scenario(base, spread, control, cycles, offset)
        rot = gen.rotation_for_angle(paths, phase, cell, received[0, cell[0], cell[1]], 0)
        received *= scale
        received += noise
        received += weak
        _, target, _ = next(t for t in targets if t[0] == "walk")
        for t in range(base["frames"]):
            received[t] += rot * target[t]

        rr, pair = reg.rows[:, None], reg.doppler_pair
        ref_samples = received[:, rr, pair]  # (120, 12, 2)
        h_ref, a_ref, trace = client.history(ref_samples, base["variance"], trace=True)

        # Quantize reference inputs identically to KernelClient.history
        norm_ref = ref_samples / np.sqrt(base["variance"])
        re_q11 = np.clip(np.rint(norm_ref.real * (1 << REF_F)).astype(np.int64), -32768, 32767)
        im_q11 = np.clip(np.rint(norm_ref.imag * (1 << REF_F)).astype(np.int64), -32768, 32767)

        # Write 120 x 24 packed 32-bit {re[15:0], im[15:0]}
        ref_words = []
        for t in range(120):
            for x in range(12):
                for col in range(2):
                    r_v = int(re_q11[t, x, col]) & 0xFFFF
                    i_v = int(im_q11[t, x, col]) & 0xFFFF
                    ref_words.append((r_v << 16) | i_v)
        write_hex(work_rtl / "adapt_ref_in.hex", ref_words, 32)

        # Expected per-frame h0, h1, h2 (21-bit packed: {h0[6:0], h1[6:0], h2[6:0]})
        h_words = [(int(h_ref[t, 0]) << 14) | (int(h_ref[t, 1]) << 7) | int(h_ref[t, 2]) for t in range(120)]
        write_hex(work_rtl / "adapt_exp_h.hex", h_words, 24)

        # Expected per-frame {open_mask[23:0], applied_mask[23:0]} (48-bit)
        flag_words = []
        for t in range(120):
            open_mask = 0
            app_mask = 0
            for x in range(12):
                for col in range(2):
                    c = 2 * x + col
                    if trace["opened"][t, x, col]:
                        open_mask |= (1 << c)
                    if a_ref[t, x, col]:
                        app_mask |= (1 << c)
            flag_words.append((open_mask << 24) | app_mask)
        write_hex(work_rtl / "adapt_exp_flags.hex", flag_words, 48)

        # 3. Pick a late frame (frame 90) with non-center registration indices for full 512x256
        # near-gain reciprocal + scorer + 2D CA-CFAR verification!
        eval_t = 90
        h_eval = tuple(int(v) for v in h_ref[eval_t])
        print(f"scenario={scenario_name} eval_t={eval_t} h_eval={h_eval} "
              f"total_applied={int(a_ref.sum())} total_opened={int(trace['opened'].sum())} "
              f"noncenter_frames={int(np.any(h_ref != 40, axis=1).sum())}")

        # Near-gain vectors for ALL 512 x 11 = 5632 cells at h_eval
        near_g_exp = scorer.near_gain(h_eval)  # (512, 11)
        ng_in_words = []
        ng_exp_words = []
        for r in range(512):
            k0 = int(scorer.kernels[0, h_eval[0], r])
            k1 = int(scorer.kernels[1, h_eval[1], r])
            k2 = int(scorer.kernels[2, h_eval[2], r])
            for d in range(11):
                res = int(scorer.residual[r, d])
                # Pack: {d[3:0], res[23:0], k0[20:0], k1[20:0], k2[20:0]} = 91 bits -> 92-bit hex (23 hex chars)
                word = (d << 87) | (res << 63) | (k0 << 42) | (k1 << 21) | k2
                ng_in_words.append(word)
                ng_exp_words.append(int(near_g_exp[r, d]))
        write_hex(work_rtl / "adapt_ng_in.hex", ng_in_words, 92)
        write_hex(work_rtl / "adapt_ng_exp.hex", ng_exp_words, 24)

        # Full 512x256 RD scoring + 2D CA-CFAR verification for frame eval_t
        rd_re, rd_im = scorer.rd_codes(received[eval_t])
        gain_map = scorer.fixed.copy()
        if any(idx != reg.center for idx in h_eval):
            gain_map[:, reg.near] = near_g_exp
        score_exp = scorer.full_score(received[eval_t], h_eval)

        # Pack per-cell input: {re[17:0], im[17:0], gain[20:0]} = 57 bits -> 60-bit hex
        rd_in_words = []
        for r in range(512):
            for c in range(256):
                rv = int(rd_re[r, c]) & 0x3FFFF
                iv = int(rd_im[r, c]) & 0x3FFFF
                gv = int(gain_map[r, c]) & 0x1FFFFF
                rd_in_words.append((rv << 39) | (iv << 21) | gv)
        write_hex(work_rtl / "adapt_rd_in.hex", rd_in_words, 60)

        # Expected CFAR flags and 5x5 local-max for every valid CUT (rows 5..506, cols 5..250)
        rr_grid, cc_grid = np.meshgrid(np.arange(5, 507), np.arange(5, 251), indexing="ij")
        rr_flat, cc_flat = rr_grid.ravel(), cc_grid.ravel()
        cfar_flags = cfar.flags(score_exp, rr_flat, cc_flat, False)
        is_max = cfar.maxima(score_exp, rr_flat, cc_flat)
        cut_exp_words = [((1 if f else 0) << 1) | (1 if m else 0) for f, m in zip(cfar_flags, is_max)]
        write_hex(work_rtl / "adapt_cfar_exp.hex", cut_exp_words, 4)

        # Expected Top-2 candidate peaks (matching Phase 7C tie-break: higher score, then smaller raster index)
        cands = np.flatnonzero(cfar_flags & is_max)
        cand_scores = score_exp[rr_flat[cands], cc_flat[cands]]
        cand_raster = rr_flat[cands] * 256 + cc_flat[cands]
        order = sorted(range(len(cands)), key=lambda i: (-int(cand_scores[i]), int(cand_raster[i])))
        top_meta = []
        for rank in range(2):
            if rank < len(order):
                i = order[rank]
                idx = cands[i]
                top_meta.append((1, int(rr_flat[idx]), int(cc_flat[idx]), int(cand_scores[i])))
            else:
                top_meta.append((0, 0, 0, 0))
        # Write meta: 2 lines of {valid[0], row[8:0], col[7:0], score[34:0]} = 53 bits -> 56-bit hex
        meta_words = [(v << 52) | (r << 43) | (c << 35) | s for v, r, c, s in top_meta]
        write_hex(work_rtl / "adapt_top2_exp.hex", meta_words, 56)
        print(f"CFAR valid CUTs={len(rr_flat)} cfar_hits={int(cfar_flags.sum())} "
              f"cand_peaks={len(cands)} top2={top_meta}")
    finally:
        client.close()
        close_targets(specs)


if __name__ == "__main__":
    main()
