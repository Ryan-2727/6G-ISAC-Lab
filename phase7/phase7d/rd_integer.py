"""Accelerated Phase 7C RD arithmetic; all products and shifts are integer."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "work" / "fast"))
from numba import njit

TWIDDLE = np.rint(np.exp(-2j*np.pi*np.arange(512)/512).view(np.float64).reshape(-1, 2)*(1<<26)).astype(np.int64)


@njit(cache=True)
def rne(value, shift):
    q = value >> shift
    rem = value - (q << shift)
    half = 1 << (shift - 1)
    return q + int(rem > half or (rem == half and q & 1 != 0))


@njit(cache=True)
def fft(re, im, inverse, twiddle):
    n = len(re)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            re[i], re[j] = re[j], re[i]
            im[i], im[j] = im[j], im[i]
    length = 2
    stage = 1
    peak = 0
    product = 0
    while length <= n:
        half = length >> 1
        for b in range(0, n, length):
            for j in range(half):
                u, v = b+j, b+j+half
                xr, xi = re[v], im[v]
                wr, wi = twiddle[j*(512//length)]
                if inverse:
                    wi = -wi
                pr, pi = xr*wr-xi*wi, xr*wi+xi*wr
                product = max(product, abs(pr), abs(pi), abs(xr*wr), abs(xi*wi), abs(xr*wi), abs(xi*wr))
                tr, ti = rne(pr, 26), rne(pi, 26)
                ar, ai = re[u], im[u]
                a, b0, c, d = ar+tr, ai+ti, ar-tr, ai-ti
                peak = max(peak, abs(a), abs(b0), abs(c), abs(d))
                if stage % 2 == 0:
                    a, b0, c, d = rne(a, 1), rne(b0, 1), rne(c, 1), rne(d, 1)
                re[u], im[u], re[v], im[v] = a, b0, c, d
        length <<= 1
        stage += 1
    if n == 512:
        for j in range(n):
            pr, pi = re[j]*twiddle[64, 0], im[j]*twiddle[64, 0]
            product = max(product, abs(pr), abs(pi))
            re[j], im[j] = rne(pr, 26), rne(pi, 26)
            peak = max(peak, abs(re[j]), abs(im[j]))
    return peak, product


@njit(cache=True)
def transform(codes, twiddle):
    re, im = codes[:, :, 0].copy()<<3, codes[:, :, 1].copy()<<3
    peak, product, saturation = 0, 0, 0
    for b in range(256):
        fr, fi = re[:, b].copy(), im[:, b].copy()
        p, q = fft(fr, fi, True, twiddle)
        peak, product = max(p, peak), max(q, product)
        re[:, b], im[:, b] = fr, fi
    out = np.empty((512, 256, 2), np.int64)
    for a in range(512):
        fr, fi = re[a], im[a]
        p, q = fft(fr, fi, False, twiddle)
        peak, product = max(p, peak), max(q, product)
        for b in range(256):
            j = (b+128)%256
            r, i = rne(fr[j], 8), rne(fi[j], 8)
            saturation += int(r < -131072 or r > 131071) + int(i < -131072 or i > 131071)
            out[a, b, 0] = min(131071, max(-131072, r))
            out[a, b, 1] = min(131071, max(-131072, i))
    return out, peak, product, saturation


def matched_codes(normalized):
    grid = np.fft.fft(np.fft.ifft(np.fft.ifftshift(normalized, axes=1), axis=1, norm="ortho"), axis=0, norm="ortho")
    codes = np.rint(np.stack((grid.real, grid.imag), axis=-1)*(1<<16)).astype(np.int64)
    nclip = np.count_nonzero((codes < -(1<<21)) | (codes >= 1<<21))
    return np.clip(codes, -(1<<21), (1<<21)-1), int(nclip)
