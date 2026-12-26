"""Extend all 704 Phase 7C probe trajectories to frames 0 through 119."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "phase7c"))
from ofdm_isac_bittrue import prepare_targets, close_targets, rd_probe
from bittrue_runtime import (gen, RangeAudit, KernelClient, IntegerScorer, IntegerCFAR,
                             compile_kernel, configs, prepare_replicate, spread_for_config,
                             clutter_for_scenario)
from rd_integer import matched_codes, transform, TWIDDLE


class AcceleratedRD:
    def rd(self, normalized):
        codes, self.input_clips = matched_codes(normalized)
        out, self.butterfly_peak, self.product_peak, self.output_clips = transform(codes, TWIDDLE)
        self.last = out
        return out


def verify_rep(rep, directory, executable, max_configs):
    base = gen._setup_base()
    reg = base['reg']
    rr, pair = reg.rows[:, None], reg.doppler_pair
    audit = RangeAudit()
    client = KernelClient(executable, reg, audit)
    scorer = IntegerScorer(reg, base['fixed_gain'], base['noise_std'], audit)
    cfar = IntegerCFAR(base['mvp'], base['shape'], audit)
    buffer = np.empty(base['shape'], np.int64)
    front = AcceleratedRD()
    noise, jitter, specs = prepare_replicate(base, rep, directory)
    archive_path = HERE.parent / 'phase7c' / 'bittrue_rd_probe.csv'
    with archive_path.open(newline='') as handle:
        archive = {(r['coherence'], r['speed_bins'], r['interpath_phase'], r['clutter_phase'], r['scenario']): r
                   for r in csv.DictReader(handle) if int(r['replicate']) == rep}
    count = 0
    try:
        for config_no, (rho, mult, phases, offset, _) in enumerate(configs()):
            if config_no >= max_configs:
                break
            checkpoint = directory / f'frames_{rep}_{config_no}.csv'
            if checkpoint.exists():
                with checkpoint.open(newline='') as handle:
                    saved = list(csv.DictReader(handle))
                if len(saved) == 480:
                    count += len(saved)
                    continue
            spread = spread_for_config(base, jitter, rho, phases)
            weak, paths, phase, cycles, cell, scale, targets = specs[mult]
            rows = []
            for scenario_no, (scenario, control) in enumerate(base['controls'].items()):
                received = clutter_for_scenario(base, spread, control, cycles, offset)
                empty = (rep+config_no+scenario_no)%2 == 0
                if empty:
                    received *= base['scale']
                    received += noise
                    gates = [None] * base['frames']
                else:
                    rot = gen.rotation_for_angle(paths, phase, cell, received[0, cell[0], cell[1]], 0)
                    received *= scale
                    received += noise
                    received += weak
                    _, target, (_, _, _, gates) = next(t for t in targets if t[0] == 'walk')
                    for t in range(base['frames']):
                        received[t] += rot*target[t]
                h, a = client.history(received[:, rr, pair], base['variance'])
                front_samples = np.empty((base['frames'], len(reg.rows), 2), complex)
                local = np.nonzero(control[-1][-1])
                key = (str(rho), str(mult), '_'.join(map(str, phases)), str(offset), scenario)
                old = archive[key]
                context = dict(replicate=rep, config=config_no, coherence=rho, speed_bins=mult,
                               interpath_phase=key[2], clutter_phase=offset, scenario=scenario,
                               echo='empty' if empty else 'walk', angle_deg=-1 if empty else 0)
                trajectory = []
                for t in range(base['frames']):
                    row = rd_probe(front, scorer, cfar, received[t], h[t], local, gates[t], dict(**context, frame=t), buffer)
                    front_samples[t] = (front.last[rr, pair, 0]+1j*front.last[rr, pair, 1])*base['noise_std']/2048
                    row.update(input_clips=front.input_clips, output_clips=front.output_clips,
                               butterfly_peak=int(front.butterfly_peak), product_peak=int(front.product_peak),
                               csharp_exact_checked=False)
                    if t == 64:
                        for f in ('component_code_flips', 'max_component_code_delta', 'reference_local_flags', 'integer_rd_local_flags'):
                            assert int(row[f]) == int(old[f]), (rep, config_no, scenario, f, row[f], old[f])
                        for f in ('rmse', 'nmse', 'max_complex_error'):
                            np.testing.assert_allclose(row[f], float(old[f]), rtol=1e-12, atol=1e-15)
                        for f in ('reference_detected', 'integer_rd_detected'):
                            assert row[f] == (old[f] == 'True')
                    # Two independently recomputed frames per replicate, including both FFT axes.
                    if config_no == 0 and scenario_no == 0 and t in (0, 64):
                        np.testing.assert_array_equal(front.last, client.rd(received[t]/base['noise_std']))
                        row['csharp_exact_checked'] = True
                    trajectory.append(row)
                hf, af = client.history(front_samples, base['variance'])
                for t, row in enumerate(trajectory):
                    row.update(history_index_flips=int(np.count_nonzero(h[t] != hf[t])),
                               history_max_index_delta=int(np.max(np.abs(h[t]-hf[t]))),
                               history_gate_flips=int(np.count_nonzero(a[t] != af[t])))
                rows.extend(trajectory)
                del received
            pending = checkpoint.with_suffix('.tmp')
            gen.write_rows(pending, rows)
            pending.replace(checkpoint)
            count += len(rows)
            print(f'rep {rep} config {config_no+1}/{max_configs}: {count} frames', flush=True)
    finally:
        client.close()
        close_targets(specs)
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--configs', type=int, default=22)
    parser.add_argument('--reps', type=int, nargs='+', default=list(gen.REPLICATES))
    args = parser.parse_args()
    directory = HERE / 'work' / 'frames'
    directory.mkdir(parents=True, exist_ok=True)
    prepare_targets(directory)
    executable = directory / 'bittrue_kernel.exe'
    if not executable.exists():
        executable = compile_kernel(directory)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(verify_rep, rep, directory, executable, args.configs) for rep in args.reps]
        total = sum(f.result() for f in as_completed(futures))
    print(f'completed {total} frames in {time.perf_counter()-start:.2f} s', flush=True)


if __name__ == '__main__':
    main()
