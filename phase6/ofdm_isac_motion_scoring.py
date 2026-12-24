"""Physical inter-frame target motion and equivalent sparse scoring of the original detector."""

import numpy as np

from ofdm_isac_background_normalization import mean_power, rd_spectrum
from ofdm_isac_clutter_coherence import registrations
from ofdm_isac_clutter_range_separation import associated_main
from ofdm_isac_initial_phase import ALL_METHODS, angle_rows
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, gate_scores
from ofdm_isac_multi_target import MAIN, MAIN_SECONDARY, N_CANDIDATES, NMS_HALF_WIDTH
from ofdm_isac_online_background import PHASES, peaks_for_score
from ofdm_isac_phase_slope_guard import fit_histories
from ofdm_isac_range_walk import moving_grid
from ofdm_isac_two_path import SECONDARY_TAP


def walk_truth(truth, frames, period=FRAME_PERIOD_S):
    """Translate each main-target path in its own signed radial-velocity convention."""
    history = np.broadcast_to(truth, (frames, *truth.shape)).copy()
    ids = [MAIN, MAIN_SECONDARY]
    history[:,ids,0] -= np.arange(frames)[:,None]*period*truth[ids,1]
    return history


def write_walk_target(mvp, tx, truth, paths, phase, filename):
    """Store the coherent two-path RD return, using the Phase 5 retarded-time model."""
    frames, (n,m) = len(phase), tx.shape
    truths = walk_truth(truth, frames)
    midpoint = ((m-1)*mvp["T_SYM_S"] + (n-1)/mvp["SAMPLE_RATE_HZ"])/2

    def component(physical_state, tap):
        r,v = physical_state
        delay = 2*(r+v*midpoint)/mvp["C_M_S"]
        grid = mvp["ALPHA"]*moving_grid(mvp,tx,delay,v,path_factor=2)
        return tap*rd_spectrum(grid,tx)

    direct = component(truth[MAIN],1)
    gain = np.sqrt(mean_power(paths[0])/mean_power(direct))
    np.testing.assert_allclose(gain*direct, paths[0], atol=1e-10, rtol=1e-12)
    np.testing.assert_allclose(gain*component(truth[MAIN_SECONDARY],SECONDARY_TAP),paths[1],atol=1e-10,rtol=1e-12)
    target = np.lib.format.open_memmap(filename, mode="w+", dtype=np.complex128, shape=(frames,n,m))
    target[0] = phase[0,0]*paths[0]+phase[0,1]*paths[1]
    for t in range(1,frames):
        target[t] = gain*(phase[t,0]*component(truths[t,MAIN],1)+
                          phase[t,1]*component(truths[t,MAIN_SECONDARY],SECONDARY_TAP))
    target.flush()
    return truths


def gate_history(mvp, truths, target, reg):
    ranges, velocities = mvp["RANGE_M"], mvp["VELOCITY_M_S"]
    main = truths[:,MAIN]
    r = np.flatnonzero(np.any(abs(ranges[None,:]-main[:,0,None]) <= mvp["DELTA_R_M"], axis=0))
    b = np.flatnonzero(np.any(abs(velocities[None,:]-main[:,1,None]) <= mvp["DELTA_V_M_S"], axis=0))
    r,b = (a.ravel() for a in np.meshgrid(r,b,indexing="ij"))
    in_gate = ((ranges[r]-main[:,0,None])/mvp["DELTA_R_M"])**2 + ((velocities[b]-main[:,1,None])/mvp["DELTA_V_M_S"])**2 <= 1
    keep = in_gate.any(axis=0)
    r,b,in_gate = r[keep],b[keep],in_gate[:,keep]
    candidates = np.stack((r,b),axis=1)
    masks = [in_gate[t] & associated_main(mvp,candidates[:,None,:],truth_t) for t,truth_t in enumerate(truths)]
    assert np.all((b >= reg.near.start) & (b < reg.near.stop))
    return r,b-reg.near.start,abs(target[:,r,b])**2*in_gate,[(r[mask],b[mask]) for mask in masks]


class SparseCFAR:
    """Evaluate the same CA-CFAR and global peak rule only at relevant CUTs."""

    def __init__(self, mvp, shape):
        self.shape = shape
        self.trim = mvp["TRAIN_HALF_WIDTH"]
        self.zero = shape[1]//2
        offsets = np.arange(-self.trim,self.trim+1)
        dr,dc = np.meshgrid(offsets,offsets,indexing="ij")
        ring = np.maximum(abs(dr),abs(dc)) > mvp["GUARD_HALF_WIDTH"]
        self.dr,self.dc = dr[ring],dc[ring]
        self.scale = mvp["CFAR_SCALE"]/mvp["N_TRAIN"]
        self.log_pfa = np.log(mvp["P_FA_DESIGN"])
        nms = np.arange(-NMS_HALF_WIDTH,NMS_HALF_WIDTH+1)
        self.nr,self.nc = (a.ravel() for a in np.meshgrid(nms,nms,indexing="ij"))

    def flags(self, score, r, b, projected=False):
        train = score[r[:,None]+self.dr,b[:,None]+self.dc]
        scale = self.scale
        if projected:
            retained = b[:,None]+self.dc != self.zero
            scale = np.expm1(-self.log_pfa/retained.sum(axis=1))
        flags = score[r,b] > train.sum(axis=1)*scale
        if projected:
            flags &= b != self.zero
        return flags

    def maxima(self, score, r, b):
        return score[r,b] == score[r[:,None]+self.nr,b[:,None]+self.nc].max(axis=1)

    def main_detected(self, score, gate, projected=False):
        r,b = gate
        eligible = self.flags(score,r,b,projected) & self.maxima(score,r,b)
        if not eligible.any():
            return False
        r,b = r[eligible],b[eligible]
        nearest = np.argmax(score[r,b])
        level = score[r[nearest],b[nearest]]
        best = r[nearest]*self.shape[1]+b[nearest]

        # Stable ranking in strongest_peaks uses descending score, then row-major order.
        flat_score = score.ravel()
        higher = np.flatnonzero(flat_score >= level)
        higher = higher[(flat_score[higher] > level) | (higher < best)]
        rr,bb = np.divmod(higher,self.shape[1])
        valid = (rr >= self.trim) & (rr < self.shape[0]-self.trim) & (bb >= self.trim) & (bb < self.shape[1]-self.trim)
        if projected:
            valid &= bb != self.zero
        rr,bb = rr[valid],bb[valid]
        maxima = self.maxima(score,rr,bb)
        return np.count_nonzero(self.flags(score,rr[maxima],bb[maxima],projected)) < N_CANDIDATES


def measure_walk_angles(mvp, without, truth, paths, phase, rotations, fixed, detectors, regs, variance,
                        local, check_angle=None, *, target, truths):
    """Run unmodified history fitting on the moving returns and score using moving truth."""
    single,reg = regs[0],regs[-1]
    np.testing.assert_allclose(target[0],phase[0,0]*paths[0]+phase[0,1]*paths[1],atol=1e-10,rtol=1e-12)
    np.testing.assert_array_equal(truths[0],truth)
    sparse = SparseCFAR(mvp,fixed.shape)
    absent,_,_ = registrations(without,None,reg,single,variance)
    r,b,power,gates = gate_history(mvp,truths,target,reg)
    weights = [gate_scores(fit,r,b,power,h) for fit,h in zip(regs,absent,strict=True)]
    reference = without[:,single.rows,single.zero_column]
    samples = without[:,reg.rows[:,None],reg.doppler_pair]
    target_ref = target[:,single.rows,single.zero_column]
    target_samples = target[:,reg.rows[:,None],reg.doppler_pair]
    tracks = []
    for _,rotation in rotations:
        fits,*_ = fit_histories(reg,samples+rotation*target_samples,variance)
        tracks.append((single.history(reference+rotation*target_ref,variance),*fits))
    penalty = np.array([[10*np.log10(no/gate_scores(fit,r,b,power,on))
                         for no,fit,on in zip(weights,regs,h,strict=True)] for h in tracks])
    raw = np.zeros((len(rotations),len(ALL_METHODS),len(without)),dtype=bool)
    removed = np.zeros_like(raw)
    local_removed = np.zeros(raw.shape,dtype=int)

    def static_power(received):
        power = abs(received)**2
        projected = power.copy()
        projected[:,sparse.zero] = 0
        return power,projected,power*fixed

    def measure(score, gate, projected, t, probe, count_local):
        found = sparse.main_detected(score,gate,projected)
        count = sparse.flags(score,*local,projected).sum() if count_local else 0
        if probe:
            flags = detectors[1 if projected else 0](score)
            assert found == associated_main(mvp,peaks_for_score(score,flags),truths[t])
            if count_local:
                assert count == flags[local].sum()
        return found,count

    for w in PHASES.values():
        for t in range(*w.indices(len(without))):
            gate = gates[t]
            probe = check_angle is not None and t in (0,23,64,119)
            for j,score in enumerate(static_power(without[t])):
                found,count = measure(score,gate,j == 1,t,probe,True)
                removed[:,j,t],local_removed[:,j,t] = found,count
            for i,(_,rotation) in enumerate(rotations):
                full = without[t]+rotation*target[t]
                check = probe and (i == 0 or rotations[i][0] == check_angle)
                for j,score in enumerate(static_power(full)):
                    raw[i,j,t] = measure(score,gate,j == 1,t,check,False)[0]
                for j,(fit,h) in enumerate(zip(regs,tracks[i],strict=True),start=3):
                    yes = fit.score(full,h[t],fixed)
                    no = fit.score(without[t],h[t],fixed)
                    raw[i,j,t] = measure(yes,gate,False,t,check,False)[0]
                    removed[i,j,t],local_removed[i,j,t] = measure(no,gate,False,t,check,True)
    yield from angle_rows(rotations,raw,removed,penalty,local_removed,len(local[0]))
