"""Integer boundary, compiled history FFT/fit kernel and CA-CFAR score model."""

from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np

OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUTPUT.parent))
sys.path.insert(0, str(OUTPUT.parent / "phase7b"))
from ofdm_isac_fixed_point import gen, FixedTracker, configs, prepare_replicate, spread_for_config, clutter_for_scenario, read_csv, TAU_F99
from ofdm_isac_mixed_precision import PROFILES
from ofdm_isac_motion_scoring import SparseCFAR
from ofdm_isac_multi_target import N_CANDIDATES


REF_F = 11
COH_F = 20
F99_ALTERNATIVES = (9, 11, 15, 17)
COH_ALTERNATIVES = (12, 16, 18)
CFAR_FRACS = (12, 16, 20, 24)
SCORE_F = 20
GAIN_F = 20


class RangeAudit:
    """Conservative map/operation-group width audit; real clipping counted separately."""
    def __init__(self):
        self.entries = {}
        self.saturation = defaultdict(int)

    def measure(self, name, values, widths, signed=False):
        values = np.asarray(values)
        if not values.size:
            return
        low, high = int(values.min()), int(values.max())
        bits = max(high.bit_length()+int(signed), (-low-1).bit_length()+1 if low<0 else 0)
        row = self.entries.setdefault(name, [*widths, 0, 0, 0, 0, 0])
        row[3] += 1
        row[4] = max(row[4], bits)
        for k,width in enumerate(widths):
            row[5+k] += int(bits>width)

    def encode(self, name, values, bits, fraction, signed=True):
        q = np.asarray(np.rint(np.asarray(values)*2**fraction), dtype=np.int64)
        lower = -(1<<(bits-1)) if signed else 0
        upper = (1<<(bits-int(signed)))-1
        self.measure(name,q,(bits-4,bits-2,bits),signed)
        if q.min()<lower or q.max()>upper:
            self.saturation[name] += int(np.count_nonzero((q<lower)|(q>upper)))
            q = np.clip(q,lower,upper)
        return q

    def rows(self):
        return [dict(stage=name, narrow_width=a[0], middle_width=a[1], nominal_width=a[2],
                     measurements=a[3], observed_required_bits=a[4], over_narrow=a[5], over_middle=a[6],
                     over_nominal=a[7], saturation=self.saturation[name]) for name,a in self.entries.items()]


def round_shift(values, shift):
    """Signed right shift with ties to even, with no floating-point arithmetic."""
    q = values >> shift
    remainder = values & ((1<<shift)-1)
    half = 1<<(shift-1)
    return q + ((remainder>half)|((remainder==half)&((q&1)!=0)))


def round_div_positive(numerator, denominator):
    q = numerator // denominator
    r = numerator % denominator
    return q + ((r>denominator-r)|((r==denominator-r)&((q&1)!=0)))


def rom_words(reg, audit, tau_offset=0):
    i = np.arange(512)
    twiddle = np.stack((np.cos(-2*np.pi*i/512),np.sin(-2*np.pi*i/512)),axis=1)
    lut = np.rint(twiddle*(1<<26)).astype(np.int32)
    counts=np.arange(49)
    coh=np.zeros(49)
    coh[16:] = (counts[16:]-1)*np.expm1((4+np.log(256))/(counts[16:]-1))
    table=[lut.ravel(), np.rint(coh*2**COH_F), np.array([round(TAU_F99*2**13)+tau_offset]),
           np.array([round(TAU_F99*2**f) for f in F99_ALTERNATIVES]),
           np.concatenate([np.rint(coh*2**f) for f in COH_ALTERNATIVES]),
           audit.encode("template_rom",reg.templates,20,14).ravel(),
           audit.encode("initial_total",reg.profile+1,20,12).ravel(),
           audit.encode("initial_profile",reg.profile,20,12).ravel()]
    return np.concatenate(table).astype("<i4")


def compile_kernel(directory):
    directory.mkdir(parents=True,exist_ok=True)
    compiler=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    exe=directory/"bittrue_kernel.exe"
    command=[str(compiler),"/nologo","/optimize+","/r:System.Numerics.dll",f"/out:{exe.resolve()}",str((OUTPUT/"bittrue_kernel.cs").resolve())]
    subprocess.run(command,check=True)
    subprocess.run([str(exe.resolve()),"--selftest"],check=True)
    return exe.resolve()


class KernelClient:
    def __init__(self,exe,reg,audit,tau_offset=0):
        self.audit=audit
        self.proc=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=1024*1024)
        self.proc.stdin.write(rom_words(reg,audit,tau_offset).tobytes());self.proc.stdin.flush()

    def read(self,size):
        data=self.proc.stdout.read(size)
        if len(data)!=size:
            raise RuntimeError(f"Integer kernel returned {len(data)}/{size} bytes; exit={self.proc.poll()}")
        return data

    def array(self,dtype,shape):
        return np.frombuffer(self.read(np.dtype(dtype).itemsize*int(np.prod(shape))),dtype=dtype).reshape(shape).copy()

    def history(self,samples,variance,trace=False):
        normalized=samples/np.sqrt(variance)
        re=self.audit.encode("reference_input",normalized.real,16,REF_F)
        im=self.audit.encode("reference_input",normalized.imag,16,REF_F)
        packed=np.stack((re,im),axis=-1).astype("<i4")
        self.proc.stdin.write(bytes((1,int(trace))));self.proc.stdin.write(packed.tobytes());self.proc.stdin.flush()
        h=self.array("<i2",(120,3)).astype(int)
        a=self.array("u1",(120,12,2)).astype(bool)
        if trace:
            shape=(120,12,2)
            return h,a,dict(total=self.array("<i4",shape),profile=self.array("<i4",shape),bins=self.array("<i2",shape),
                            coherent=self.array("u1",shape).astype(bool),opened=self.array("u1",shape).astype(bool))
        return h,a

    def rd(self,rd_normalized):
        # Convert the synthetic RD-domain observation back to the matched grid for
        # a front-end transform probe; this is a scenario reconstruction only.
        grid=np.fft.fft(np.fft.ifft(np.fft.ifftshift(rd_normalized,axes=1),axis=1,norm="ortho"),axis=0,norm="ortho")
        re=self.audit.encode("rd_matched_input",grid.real,22,16)
        im=self.audit.encode("rd_matched_input",grid.imag,22,16)
        self.proc.stdin.write(b"\x02");self.proc.stdin.write(np.stack((re,im),axis=-1).astype("<i4").tobytes());self.proc.stdin.flush()
        out=self.array("<i4",(512,256,2)).astype(np.int64)
        return out

    def integer(self,fmt):
        return struct.unpack("<"+fmt,self.read(struct.calcsize("<"+fmt)))[0]

    def string(self):
        n=0;shift=0
        while True:
            b=self.integer("B");n|=(b&127)<<shift
            if b<128:break
            shift+=7
        return self.read(n).decode("utf-8")

    def stats(self):
        self.proc.stdin.write(b"\x03");self.proc.stdin.flush()
        rows=[]
        for _ in range(self.integer("i")):
            stage=self.string();widths=[self.integer("i") for _ in range(3)];n=self.integer("q");peak=self.integer("i")
            over=[self.integer("q") for _ in range(3)]
            rows.append(dict(stage=stage,narrow_width=widths[0],middle_width=widths[1],nominal_width=widths[2],measurements=n,
                             observed_required_bits=peak,over_narrow=over[0],over_middle=over[1],over_nominal=over[2],saturation=""))
        saturations=self.integer("q");gate_trials=self.integer("q");coh_trials=self.integer("q")
        sensitivity=[]
        for frac in F99_ALTERNATIVES:
            sensitivity.append(dict(kind="F99",fraction_bits=frac,comparison_events=gate_trials,decision_changes=self.integer("q"),effective_changes=self.integer("q")))
        for frac in COH_ALTERNATIVES:
            sensitivity.append(dict(kind="coherence",fraction_bits=frac,comparison_events=coh_trials,decision_changes=self.integer("q"),effective_changes=""))
        return rows,saturations,sensitivity

    def close(self):
        self.proc.stdin.write(b"\x00");self.proc.stdin.flush();self.proc.stdin.close()
        if self.proc.wait()!=0:raise RuntimeError("Integer kernel failed")
        self.proc.stdout.close()


class IntegerScorer:
    def __init__(self,reg,fixed,noise_std,audit):
        self.reg=reg;self.noise_std=noise_std;self.audit=audit
        self.fixed=audit.encode("fixed_gain_rom",fixed,21,GAIN_F,False)
        self.kernels=audit.encode("kernel_rom",reg.kernels,21,20,False)
        self.excess=audit.encode("excess_rom",reg.excess,24,18,False)
        self.residual=audit.encode("residual_rom",reg.residual,24,18,False)

    def rd_codes(self,received):
        norm=received/self.noise_std
        re=self.audit.encode("score_rd_input",norm.real,18,REF_F)
        im=self.audit.encode("score_rd_input",norm.imag,18,REF_F)
        return re,im

    def power(self,received):
        re,im=self.rd_codes(received)
        return self.power_codes(re,im)

    def power_codes(self,re,im):
        power=re*re+im*im
        self.audit.measure("score_power",power,(28,32,36))
        return power

    @lru_cache(maxsize=128)
    def near_gain(self,indices):
        if all(k==self.reg.center for k in indices):return self.fixed[:,self.reg.near]
        kernel=self.kernels[np.arange(3),np.asarray(indices)]
        den=(self.residual<<20)+kernel.T@self.excess
        self.audit.measure("gain_denominator",den,(38,42,46))
        if den.min()<=0:raise ArithmeticError("Nonpositive fixed background power")
        gain=round_div_positive(1<<(38+GAIN_F),den)
        self.audit.measure("gain_reciprocal",gain,(18,20,21))
        if gain.max()>=(1<<21):
            self.audit.saturation["gain_reciprocal"]+=int(np.count_nonzero(gain>=(1<<21)))
            gain=np.minimum(gain,(1<<21)-1)
        return gain

    def multiply(self,power,gain):
        prod=power*gain
        self.audit.measure("score_product",prod,(46,50,56))
        score=round_shift(prod,2*REF_F+GAIN_F-SCORE_F)
        self.audit.measure("score_word",score,(26,30,35))
        return score

    def base_score(self,power):
        return self.multiply(power,self.fixed)

    def score(self,power,base,indices,buffer):
        np.copyto(buffer,base)
        key=tuple(int(i) for i in indices)
        if not all(i==self.reg.center for i in key):
            buffer[:,self.reg.near]=self.multiply(power[:,self.reg.near],self.near_gain(key))
        return buffer

    def score_cells(self,received,r,b,indices):
        """One exact integer score per requested cell, with the same full-map arithmetic."""
        r,b=np.broadcast_arrays(r,b)
        codes=self.rd_codes(received[r,b])
        power=self.power_codes(*codes)
        gain=self.fixed[r,b].copy()
        key=tuple(int(i) for i in indices)
        if not all(i==self.reg.center for i in key):
            near=(b>=self.reg.near.start)&(b<self.reg.near.stop)
            gain[near]=self.near_gain(key)[r[near],b[near]-self.reg.near.start]
        return self.multiply(power,gain)

    def full_score(self,received,indices):
        power=self.power(received)
        base=self.base_score(power)
        return self.score(power,base,indices,base)

    def gate_weights(self,r,b,target_power,hist):
        gains=np.stack([self.near_gain(tuple(int(i) for i in h))[r,b] for h in hist])
        # Target-only power and logarithms are evaluation statistics, not hardware inputs.
        return np.sum((gains/(1<<GAIN_F))*target_power,axis=1)


class IntegerCFAR(SparseCFAR):
    def __init__(self,mvp,shape,audit):
        super().__init__(mvp,shape)
        self.audit=audit
        self.coeffs={frac:round(self.scale*(1<<frac)) for frac in CFAR_FRACS}
        self.events=0;self.changes=dict.fromkeys(CFAR_FRACS[:-1],0)

    def compare_cut_train(self,cut,train):
        total=train.sum(axis=1,dtype=np.int64)
        self.audit.measure("cfar_training_sum",total,(28,32,42))
        left=cut<<24;right=total*self.coeffs[24]
        self.audit.measure("cfar_threshold_product",right,(44,50,63))
        self.audit.measure("cfar_scaled_cut",left,(44,50,63))
        nominal=left>right
        results={24:nominal}
        self.events+=int(cut.size)
        for frac in CFAR_FRACS[:-1]:
            flags=(cut<<frac)>total*self.coeffs[frac]
            results[frac]=flags;self.changes[frac]+=int(np.count_nonzero(flags!=nominal))
        return results

    def comparisons(self,score,r,b):
        return self.compare_cut_train(score[r,b],score[r[:,None]+self.dr,b[:,None]+self.dc])

    def flags(self,score,r,b,projected=False):
        if projected:raise ValueError("ASYM_F99 uses unprojected CA-CFAR")
        return self.comparisons(score,r,b)[24]

    def local_counts(self,score,r,b):
        result=self.comparisons(score,r,b)
        return np.array([np.count_nonzero(result[frac]) for frac in CFAR_FRACS],dtype=int)

    def local_received(self,scorer,received,r,b,h):
        cut=scorer.score_cells(received,r,b,h)
        train=scorer.score_cells(received,r[:,None]+self.dr,b[:,None]+self.dc,h)
        result=self.compare_cut_train(cut,train)
        return np.array([np.count_nonzero(result[frac]) for frac in CFAR_FRACS],dtype=int)

    def main_received(self,scorer,received,gate,h):
        """Evaluate the original sparse rule, materializing global scores only for an eligible gate."""
        r,b=gate
        if not len(r):return False
        cut=scorer.score_cells(received,r,b,h)
        train=scorer.score_cells(received,r[:,None]+self.dr,b[:,None]+self.dc,h)
        flags=self.compare_cut_train(cut,train)[24]
        if not flags.any():return False
        r,b,cut=r[flags],b[flags],cut[flags]
        neighbors=scorer.score_cells(received,r[:,None]+self.nr,b[:,None]+self.nc,h)
        eligible=cut==neighbors.max(axis=1)
        if not eligible.any():return False
        r,b,cut=r[eligible],b[eligible],cut[eligible]
        nearest=np.argmax(cut);level=cut[nearest];best=r[nearest]*self.shape[1]+b[nearest]
        score=scorer.full_score(received,h)
        flat=score.ravel()
        higher=np.flatnonzero(flat>=level)
        higher=higher[(flat[higher]>level)|(higher<best)]
        rr,bb=np.divmod(higher,self.shape[1])
        valid=(rr>=self.trim)&(rr<self.shape[0]-self.trim)&(bb>=self.trim)&(bb<self.shape[1]-self.trim)
        rr,bb=rr[valid],bb[valid]
        maxima=self.maxima(score,rr,bb)
        return np.count_nonzero(self.flags(score,rr[maxima],bb[maxima],False))<N_CANDIDATES

    def sensitivity(self):
        return [dict(kind="CA_CFAR",fraction_bits=f,comparison_events=self.events,decision_changes=n,effective_changes="") for f,n in self.changes.items()]
