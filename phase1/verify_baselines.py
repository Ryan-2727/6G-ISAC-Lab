"""Re-execute and verify the six Phase 1 reference notebooks."""

import asyncio
import argparse
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import nbformat
from nbclient import NotebookClient
from jupyter_client import AsyncKernelManager
from jupyter_client.kernelspec import KernelSpecManager
from matplotlib.image import imread
import numpy as np
from scipy.special import ndtr


BASE = Path(__file__).resolve().parent
EXPERIMENTS = (
    ("bpsk_noiseless", ()),
    ("bpsk_awgn", ("bpsk_awgn_ber.csv", "bpsk_awgn_ber.png")),
    ("qpsk_awgn", ("qpsk_awgn_ber.csv", "qpsk_awgn_ber.png", "qpsk_awgn_constellation.png")),
    ("qam16_awgn", ("qam16_awgn_stats.csv", "qam16_awgn_constellation.png", "qam16_awgn_ber_ser.png")),
    ("bpsk_rayleigh", ("bpsk_rayleigh_ber.csv", "bpsk_rayleigh_ber.png")),
    ("bpsk_two_path", ("bpsk_two_path_ber.csv", "bpsk_two_path_ber.png",
                      "bpsk_two_path_impulse_response.png")),
)


def stdout(notebook):
    return [
        "".join(output.text for output in cell.get("outputs", [])
                if output.output_type == "stream" and output.name == "stdout")
        for cell in notebook.cells if cell.cell_type == "code"
    ]


def compare_rayleigh_csv(expected, actual):
    # BLAS reduction order can change the last bits of the observed variances.
    with expected.open(encoding="utf-8", newline="") as reference, actual.open(encoding="utf-8", newline="") as result:
        reference_reader = csv.DictReader(reference)
        result_reader = csv.DictReader(result)
        assert reference_reader.fieldnames == result_reader.fieldnames
        for reference_row, result_row in zip(reference_reader, result_reader, strict=True):
            for field in ("noise_i_variance_observed", "noise_q_variance_observed"):
                np.testing.assert_allclose(float(result_row.pop(field)), float(reference_row.pop(field)),
                                           rtol=0, atol=1e-12)
            assert result_row == reference_row


def compare_statistics(directory):
    def load(filename):
        with (directory / filename).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert [int(row["eb_n0_db"]) for row in rows] == [-2, 0, 2, 4, 6, 8, 10]
        assert all(int(row["bit_count"]) == 5_000_000 for row in rows)
        return rows

    awgn, qpsk, qam, flat, two_path = (
        load(files[0]) for _, files in EXPERIMENTS if files
    )
    for b, q, m, f, t in zip(awgn, qpsk, qam, flat, two_path, strict=True):
        bits = int(b["bit_count"])
        gamma = 10 ** (int(b["eb_n0_db"]) / 10)
        awgn_theory = ndtr(-np.sqrt(2 * gamma))
        boundary = np.sqrt(0.8 * gamma)
        p1, p3, p5 = ndtr(-boundary * np.array([1, 3, 5]))
        qam_ber = (3 * p1 + 2 * p3 - p5) / 4
        qam_ser = 1 - (1 - 1.5 * p1)**2
        flat_ber = (1 - np.sqrt(gamma / (1 + gamma))) / 2
        two_path_ber = (1 - np.sqrt(0.8 / (1 + 1 / gamma))) / 2
        for row, count_key, value_key, theory_key, expected in (
            (b, "bit_errors", "ber_sim", "ber_theory", awgn_theory),
            (q, "qpsk_bit_errors", "qpsk_ber", "ber_theory", awgn_theory),
            (m, "bit_errors", "ber_sim", "ber_theory", qam_ber),
            (f, "rayleigh_bit_errors", "rayleigh_ber", "rayleigh_ber_theory", flat_ber),
            (t, "two_path_bit_errors", "two_path_ber", "two_path_ber_theory", two_path_ber),
        ):
            assert float(row[value_key]) == int(row[count_key]) / bits
            np.testing.assert_allclose(float(row[theory_key]), expected, rtol=0, atol=1e-12)
        assert int(m["symbol_count"]) * 4 == bits
        assert float(m["ser_sim"]) == int(m["symbol_errors"]) / int(m["symbol_count"])
        np.testing.assert_allclose(float(m["ser_theory"]), qam_ser, rtol=0, atol=1e-12)

        for row, count_key in ((b, "bit_errors"), (q, "qpsk_bit_errors"), (f, "rayleigh_bit_errors")):
            assert int(row["acceptance_errors_low"]) <= int(row[count_key]) <= int(row["acceptance_errors_high"])
        for key in ("axis_one_error", "axis_two_errors", "symbol_error"):
            assert int(m[f"{key}_low"]) <= int(m[f"{key}_count"]) <= int(m[f"{key}_high"])
        assert float(t["simultaneous99_low"]) <= two_path_ber <= float(t["simultaneous99_high"])
        assert q["bpsk_ber"] == m["bpsk_ber"] == f["awgn_ber"] == t["awgn_ber"] == b["ber_sim"]
        assert m["qpsk_ber"] == q["qpsk_ber"] and t["flat_rayleigh_ber"] == f["rayleigh_ber"]
    print("35 sweep rows: counts, theory, comparison data and simultaneous bounds verified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numeric-only", action="store_true",
                        help="verify numerical results and PNG readability without requiring identical PNG bytes")
    args = parser.parse_args()
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    with TemporaryDirectory(prefix="phase1_review_") as scratch:
        output_dir = Path(scratch)
        kernel_dir = output_dir / "kernels" / "isac-review"
        kernel_dir.mkdir(parents=True)
        (kernel_dir / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "ISAC review", "language": "python",
            "env": {"IPYTHONDIR": str(output_dir / "ipython")},
        }), encoding="utf-8")
        kernel_specs = KernelSpecManager(kernel_dirs=[str(kernel_dir.parent)], ensure_native_kernel=False)
        print(f"Notebook kernel: {sys.executable}", flush=True)
        print("Figure check: " + ("PNG readability" if args.numeric_only else "byte identity"), flush=True)
        for name, files in EXPERIMENTS:
            original = nbformat.read(BASE / f"{name}.ipynb", as_version=4)
            nbformat.validate(original)
            expected_stdout = stdout(original)
            manager = AsyncKernelManager(kernel_name="isac-review", kernel_spec_manager=kernel_specs,
                                         connection_file=str(output_dir / f"{name}-kernel.json"))
            NotebookClient(
                original, km=manager, timeout=120, record_timing=False,
                resources={"metadata": {"path": scratch}},
            ).execute(cleanup_kc=True)
            assert stdout(original) == expected_stdout, name
            for filename in files:
                expected, actual = BASE / filename, output_dir / filename
                if filename == "bpsk_rayleigh_ber.csv":
                    compare_rayleigh_csv(expected, actual)
                elif expected.suffix == ".csv":
                    assert actual.read_text(encoding="utf-8") == expected.read_text(encoding="utf-8"), filename
                elif args.numeric_only:
                    pixels = imread(actual)
                    assert pixels.size > 0 and np.all(np.isfinite(pixels)), filename
                else:
                    assert actual.read_bytes() == expected.read_bytes(), filename
            print(f"{name}: fresh kernel, assertions and {len(files)} saved artifacts verified.", flush=True)
        compare_statistics(output_dir)


if __name__ == "__main__":
    main()
