"""Independent integer arithmetic, FFT, fitting and sparse CA-CFAR checks."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"phase7"/"phase7c"))
from bittrue_runtime import (OUTPUT, RangeAudit, KernelClient, IntegerScorer, IntegerCFAR,
                             compile_kernel, round_shift, round_div_positive, gen, FixedTracker, PROFILES)
from ofdm_isac_per_path_registration import PathRegistration
from ofdm_isac_bittrue import BASELINE, read_csv
from summarize_bittrue import validate_pairs, group_rows, summarize_audit, summarize_front, decision


class Phase7BittrueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        calibrated=np.ones((512,256))
        for anchor,power in zip((36,39,43),(15,10,5)):
            calibrated[anchor,127:130]+=power
        cls.fixed=1/calibrated;cls.reg=PathRegistration(cls.fixed)
        cls.mvp={};exec(gen.load_mvp(),cls.mvp)

    def test_rounding_and_threshold_equality(self):
        np.testing.assert_array_equal(round_shift(np.arange(-5,6,dtype=np.int64),1),np.rint(np.arange(-5,6)/2))
        np.testing.assert_array_equal(round_div_positive(np.array([1,3,5,7]),np.array([2,2,2,2])),[0,2,2,4])
        cfar=IntegerCFAR(self.mvp,(512,256),RangeAudit())
        training=np.zeros((2,96),dtype=np.int64);training[:,0]=1<<24
        cut=np.array([cfar.coeffs[24],cfar.coeffs[24]+1],dtype=np.int64)
        np.testing.assert_array_equal(cfar.compare_cut_train(cut,training)[24],[False,True])

    def test_sparse_dense_integer_scoring(self):
        audit=RangeAudit();scorer=IntegerScorer(self.reg,self.fixed,1.,audit)
        cfar=IntegerCFAR(self.mvp,(512,256),audit)
        rng=np.random.default_rng(20261224)
        received=(rng.normal(size=(512,256))+1j*rng.normal(size=(512,256)))/np.sqrt(2)
        received[36,129]+=12;received[41,135]+=6
        local=(np.array([35,36,37,43]),np.array([127,129,130,129]))
        for h in (np.array([40,40,40]),np.array([60,30,50])):
            score=scorer.full_score(received,h)
            np.testing.assert_array_equal(scorer.score_cells(received,*local,h),score[local])
            np.testing.assert_array_equal(cfar.local_received(scorer,received,*local,h),cfar.local_counts(score,*local))
            self.assertEqual(cfar.main_received(scorer,received,local,h),cfar.main_detected(score,local))
            expected=self.reg.gain(h)
            # Bound the gain error from the half-LSB intervals of the kernel,
            # coefficients and residual, then apply the reciprocal error bound.
            kernel=self.reg.kernels[np.arange(3),h]
            dk=2**-21;de=2**-19
            denom_error=de+dk*self.reg.excess.sum(axis=0)[None,:]+de*(kernel.sum(axis=0)[:,None]+3*dk)
            denom=1/expected
            bound=denom_error/(denom*(denom-denom_error))+2**-21
            error=abs(scorer.near_gain(tuple(h))/2**20-expected)
            self.assertTrue(np.all(error<=bound+1e-12),(error.max(),bound.max()))
        scorer.near_gain.cache_clear()
        self.assertEqual(sum(audit.saturation.values()),0)

    @unittest.skipUnless(sys.platform == "win32", "requires Windows .NET Framework C# compiler")
    def test_compiled_history_and_rd_transform(self):
        with tempfile.TemporaryDirectory(dir=OUTPUT) as work:
            exe=compile_kernel(Path(work));audit=RangeAudit();kernel=KernelClient(exe,self.reg,audit)
            try:
                rng=np.random.default_rng(20261224)
                samples=rng.normal(size=(120,12,2))+1j*rng.normal(size=(120,12,2))
                h,a,tr=kernel.history(samples,1.,trace=True)
                proxy=FixedTracker(self.reg,"ema_template20",PROFILES["ema_template20"])
                trace={};hb,ab=proxy.history(samples,1.,trace=trace)
                np.testing.assert_array_equal(h,hb);np.testing.assert_array_equal(a,ab)
                np.testing.assert_array_equal(tr["total"],np.rint(trace["total"]*4096))
                changed=samples.copy();changed[30:]*=2j
                hc,ac=kernel.history(changed,1.)
                np.testing.assert_array_equal(h[:31],hc[:31]);np.testing.assert_array_equal(a[:30],ac[:30])
                rd=np.zeros((512,256),complex);rd[36,129]=5+2j
                codes=kernel.rd(rd);reconstructed=(codes[...,0]+1j*codes[...,1])/2048
                self.assertEqual(np.unravel_index(np.argmax(abs(reconstructed)),rd.shape),(36,129))
                self.assertLessEqual(float(np.sqrt(np.mean(abs(reconstructed-rd)**2))),1/2048)
                stats,sat,_=kernel.stats()
                self.assertEqual(sat,0);self.assertFalse(any(row["over_nominal"] for row in stats))
            finally:kernel.close()

    def test_saved_stress_and_gate_probes(self):
        fft={int(r["butterfly_width"]):r for r in read_csv(OUTPUT/"bittrue_narrow_fft_stress.csv")}
        self.assertGreater(int(fft[32]["stage_saturations"]),0)
        self.assertGreater(int(fft[34]["stage_saturations"]),0)
        self.assertEqual(int(fft[36]["stage_saturations"]),0)
        cfar=read_csv(OUTPUT/"bittrue_cfar_width_stress.csv")[0]
        self.assertEqual(cfar["nominal_flag"],"False")
        self.assertEqual(cfar["clipped_32bit_flag"],"True")
        gate={r["configuration"]:r for r in read_csv(OUTPUT/"bittrue_gate_probe.csv")}
        self.assertAlmostEqual(float(gate["Q13_offset_-2"]["following_error_bins"]),1.175)
        self.assertEqual(gate["Q13_offset_0"]["effective_compensation"],"False")
        diff=read_csv(OUTPUT/"bittrue_difference_probe.csv")[0]
        self.assertEqual(int(diff["max_profile_code_difference_before"]),1)
        self.assertEqual(diff["proxy_fit_on_integer_profile_matches"],"True")

    def test_full_paired_integer_acceptance(self):
        rows=read_csv(OUTPUT/"bittrue_metrics.csv");tables=validate_pairs(rows,read_csv(BASELINE))
        self.assertEqual(len(rows),16832)
        self.assertEqual(sum(int(r["index_flips_vs_mixed"]) for r in rows),1)
        self.assertEqual(sum(int(r["gate_flips_vs_mixed"]) for r in rows),0)
        stats=summarize_audit(read_csv(OUTPUT/"bittrue_accumulators.csv"))
        front=summarize_front(read_csv(OUTPUT/"bittrue_rd_probe.csv"))
        results=decision(group_rows(rows,tables),group_rows(rows,tables,True),stats,read_csv(OUTPUT/"bittrue_saturation.csv"),front)
        self.assertTrue(all(r["strict_pass"] for r in results))
        self.assertTrue(all(r["nominal_overflow_events"]==0 and r["storage_saturations"]==0 for r in results))
        self.assertEqual(front[0]["detection_flips"],0)
        self.assertEqual(front[0]["reference_local_flags"],front[0]["integer_rd_local_flags"])


if __name__=="__main__":unittest.main()
