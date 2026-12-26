"""Write RTL fixtures with independently checked Phase 7C integer expected words."""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'phase7c'))
from bittrue_runtime import compile_kernel, RangeAudit, KernelClient, gen
from rd_integer import TWIDDLE, matched_codes, transform


def hex_words(path, codes, bits):
    mask = (1<<bits)-1
    words = ((int(r)&mask)<<bits | (int(i)&mask) for r, i in codes.reshape(-1, 2))
    with path.open('w') as handle:
        handle.writelines(f'{word:0{bits*2//4}x}\n' for word in words)


def main():
    work = HERE / 'work' / 'rtl'
    work.mkdir(parents=True, exist_ok=True)
    hex_words(HERE / 'twiddle_q26.hex', TWIDDLE[:256], 28)
    base = gen._setup_base()
    client = KernelClient(compile_kernel(work), base['reg'], RangeAudit())
    rng = np.random.default_rng(20261219)
    impulse = np.zeros((512, 256), complex)
    impulse[36, 128] = 10+2j
    impulse[43, 129] = -5+3j
    noise = (rng.normal(size=impulse.shape)+1j*rng.normal(size=impulse.shape))/np.sqrt(2)
    for name, rd in [('impulse', impulse), ('noise', impulse+noise)]:
        codes, clips = matched_codes(rd)
        expected = client.rd(rd)
        got, peak, product, sat = transform(codes, TWIDDLE)
        np.testing.assert_array_equal(got, expected)
        assert clips == sat == 0
        hex_words(work / f'{name}_in.hex', codes, 36)
        hex_words(work / f'{name}_out.hex', expected, 36)
        print(f'{name}: C# and accelerated model exactly match; peak={peak} product={product}')
    # Adversarial full-scale matched-grid stress fixture (constant Q22 negative full scale -> DC peak saturates Q18 output).
    fs_codes = np.full((512, 256, 2), -(1 << 21), dtype=np.int64)
    fs_got, fs_peak, fs_prod, fs_sat = transform(fs_codes, TWIDDLE)
    # Cross-check with C# kernel directly via raw matched codes (op=2).
    client.proc.stdin.write(b"\x02")
    client.proc.stdin.write(fs_codes.astype("<i4").tobytes())
    client.proc.stdin.flush()
    fs_expected = client.array("<i4", (512, 256, 2)).astype(np.int64)
    np.testing.assert_array_equal(fs_got, fs_expected)
    assert fs_sat > 0
    hex_words(work / 'fullscale_in.hex', fs_codes, 36)
    hex_words(work / 'fullscale_out.hex', fs_expected, 36)
    print(f'fullscale: C# and accelerated model exactly match; peak={fs_peak} product={fs_prod} sat={fs_sat}')
    client.close()


if __name__ == '__main__':
    main()
