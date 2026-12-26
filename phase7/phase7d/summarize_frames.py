"""Validate complete sequence checkpoints and summarize the current replay coverage."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = []
    for path in sorted((HERE/'work'/'frames').glob('frames_*.csv')):
        with path.open(newline='') as handle:
            records = list(csv.DictReader(handle))
        if len(records) != 480:
            print(f'Skipped incomplete checkpoint {path.name}: {len(records)} rows')
            continue
        by_scenario = {}
        for row in records:
            by_scenario.setdefault(row['scenario'], []).append(int(row['frame']))
        assert len(by_scenario) == 4 and all(sorted(frames) == list(range(120)) for frames in by_scenario.values()), path
        rows.extend(records)
    if not rows:
        raise RuntimeError('No complete checkpoints')
    keys = {(r['replicate'], r['config'], r['scenario'], r['frame']) for r in rows}
    assert len(keys) == len(rows)
    assert len(rows) <= 84480
    summaries = []
    for echo in ('all', 'empty', 'walk'):
        sub = [r for r in rows if echo == 'all' or r['echo'] == echo]
        if not sub:
            continue
        def total(k): return sum(int(r[k]) for r in sub)
        def maximum(k): return max(float(r[k]) for r in sub)
        expected = 84480 if echo == 'all' else 42240
        summaries.append(dict(echo=echo, frames=len(sub), planned_frames=expected,
            trajectories=len(sub)//120, complete=len(sub)==expected,
            mean_rmse=sum(float(r['rmse']) for r in sub)/len(sub), max_rmse=maximum('rmse'),
            max_complex_error=maximum('max_complex_error'), max_component_code_delta=int(maximum('max_component_code_delta')),
            component_code_flips=total('component_code_flips'), components=total('components'),
            reference_local_flags=total('reference_local_flags'), integer_rd_local_flags=total('integer_rd_local_flags'),
            local_flag_count_change_frames=sum(r['reference_local_flags']!=r['integer_rd_local_flags'] for r in sub),
            reference_detected=sum(r['reference_detected']=='True' for r in sub),
            integer_rd_detected=sum(r['integer_rd_detected']=='True' for r in sub),
            detection_flips=sum(r['reference_detected']!=r['integer_rd_detected'] for r in sub),
            input_clips=total('input_clips'), output_clips=total('output_clips'),
            butterfly_peak=max(int(r['butterfly_peak']) for r in sub), product_peak=max(int(r['product_peak']) for r in sub),
            history_index_flips=total('history_index_flips'), history_max_index_delta=int(maximum('history_max_index_delta')),
            history_gate_flips=total('history_gate_flips'), csharp_exact_frames=sum(r['csharp_exact_checked']=='True' for r in sub)))
    for name, data in [('rd_frame_validation.csv', rows), ('rd_frame_summary.csv', summaries)]:
        with (HERE/name).open('w', newline='') as handle:
            writer=csv.DictWriter(handle, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    for summary in summaries:
        print(summary)


if __name__ == '__main__':
    main()
