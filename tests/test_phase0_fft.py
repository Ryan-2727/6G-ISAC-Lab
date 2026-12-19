import json
from pathlib import Path
import unittest

import matplotlib
import numpy as np


NOTEBOOK_PATH = Path(__file__).resolve().parents[1] / "phase0/day1_sine_fft_starter.ipynb"
ABS_TOLERANCE_HZ = 1e-12


class Phase0FFTTest(unittest.TestCase):
    def test_day1_notebook(self):
        notebook = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
        self.assertEqual(notebook["nbformat"], 4)
        code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
        self.assertEqual(len(code_cells), 1)

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        self.addCleanup(plt.close, "all")
        namespace = {}
        source = "".join(code_cells[0]["source"])
        exec(compile(source, str(NOTEBOOK_PATH), "exec"), namespace)

        frequencies_hz = namespace["frequencies_hz"]
        peak_frequencies_hz = namespace["peak_frequencies_hz"]
        spacing_hz = np.diff(frequencies_hz)
        np.testing.assert_allclose(peak_frequencies_hz, [64.0, 128.0], rtol=0, atol=ABS_TOLERANCE_HZ)
        np.testing.assert_allclose(spacing_hz, 8.0, rtol=0, atol=ABS_TOLERANCE_HZ)
        for time_axis, frequency_axis in namespace["axes"]:
            self.assertEqual(time_axis.get_xlabel(), "Time (s)")
            self.assertEqual(time_axis.get_ylabel(), "Signal amplitude (unitless)")
            self.assertEqual(frequency_axis.get_xlabel(), "Frequency (Hz)")
            self.assertEqual(frequency_axis.get_ylabel(), "FFT magnitude (unitless)")
        print(f"Grid spacing (Hz): {spacing_hz[0]:.1f} (absolute tolerance: {ABS_TOLERANCE_HZ:g} Hz)")


if __name__ == "__main__":
    unittest.main()
