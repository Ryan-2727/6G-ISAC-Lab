"""Sweep subcarrier spacing with a fixed OFDM grid and CP ratio around the MVP."""

import csv

from ofdm_isac_sweeps import (
    BASELINE,
    PHASE4_DIR,
    load_mvp,
    plot_sensing_metrics,
    simulate_configuration,
    verify_mvp_reference,
)


BASELINE_SPACING_HZ = 120_000
SPACINGS_HZ = (BASELINE_SPACING_HZ, 96_000, 240_000)
SHARED_FIRST_KEY = 24  # Same frame and matched noise realizations at all spacings.


def main():
    definitions = load_mvp()
    metrics, checks = [], []
    for spacing in SPACINGS_HZ:
        rows, check = simulate_configuration(definitions, "spacing", *BASELINE, SHARED_FIRST_KEY,
                                             delta_f_hz=spacing)
        if spacing == BASELINE_SPACING_HZ:
            verify_mvp_reference(rows, check)
            reference_rows, reference_check = rows, check
            print("120 kHz matches the accepted MVP at all SNR points and in the noise-only control.", flush=True)
        else:
            # The unit-gain AWGN samples and the noise-only CFAR maps are identical.
            for row, reference in zip(rows, reference_rows, strict=True):
                for metric in ("bit_errors", "symbol_errors", "rms_evm"):
                    assert row[metric] == reference[metric], metric
            for metric in ("inner_cuts", "false_alarms", "cfar_pfa", "cfar_pfa_frame_se"):
                assert check[metric] == reference_check[metric], metric

        bandwidth_hz = check["bandwidth_hz"]  # All FFT bins are occupied, so this is also the sample rate.
        t_sym_s = check["observation_time_s"] / check["symbols"]
        # f_D = 2v/lambda and delta_v = lambda/(2 M T_sym).
        doppler_hz = rows[0]["v_true_m_s"] / (check["velocity_step_m_s"] * check["symbols"] * t_sym_s)
        geometry = dict(subcarrier_spacing_hz=spacing, symbol_period_s=t_sym_s,
                        cp_duration_s=check["cp_samples"] / bandwidth_hz,
                        cp_range_limit_m=check["range_step_m"] * check["cp_samples"],
                        range_ambiguity_period_m=check["range_step_m"] * check["subcarriers"],
                        unambiguous_velocity_limit_m_s=check["velocity_step_m_s"] * check["symbols"] / 2,
                        normalized_abs_doppler=abs(doppler_hz) / spacing)
        metrics.extend({**geometry, **row} for row in rows)
        checks.append({**geometry, **check})
        print(f"{spacing / 1000:g} kHz: B={bandwidth_hz / 1e6:g} MHz, "
              f"Tobs={1e3 * check['observation_time_s']:.4f} ms, "
              f"Pd={[row['cfar_detections'] for row in rows]}/{check['frames']}", flush=True)

    for filename, rows in (("isac_spacing_metrics.csv", metrics), ("isac_spacing_checks.csv", checks)):
        rows.sort(key=lambda row: row["subcarrier_spacing_hz"])
        with (PHASE4_DIR / filename).open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    spacing_axis = (("spacing", "subcarrier_spacing_hz", 1e-3, "Subcarrier spacing (kHz)",
                     "Fixed N = 512, M = 256, CP = 128 samples"),)
    plot_sensing_metrics(metrics, spacing_axis, "isac_spacing_sensing.png",
                         title="Shared-frame ISAC · Subcarrier spacing")


if __name__ == "__main__":
    main()
