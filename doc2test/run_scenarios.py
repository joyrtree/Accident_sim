#!/usr/bin/env python3
"""Document-grounded scenarios -> digital-twin simulation -> safe-speed limit.

Reads the values that passed check_grounding.py, builds the pedestrian dart-out scenarios the
documents describe (pedestrian timed to meet the robot head-on if it does not brake), runs them
on the Paldal parking-lot map with the same controller and radar model as sim2d/, and compares
the result with the hand-made grid of sim2d/dart_out.py.

  python3 doc2test/run_scenarios.py     # results/doc2test_runs.csv, doc2test_summary.json, doc2test_compare.png

2D kinematic simulation; not a Gazebo or real-robot run.
"""
import collections
import csv
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'sim2d'))
sys.path.insert(0, os.path.join(ROOT, 'aeb'))
import run_sim as R  # noqa: E402
import dart_out as D  # noqa: E402
from check_grounding import check, load_corpus  # noqa: E402

TIMING_OFFSETS = [-1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0]   # m around the head-on timing
_world = None


def _task(args):
    global _world
    design, fov, d_min, case, accel, delay, v_ped, v_set, d_start = args
    if _world is None:
        _world = R.World(None)
    R.A_LIMIT, R.ACT_DELAY, D.PED_SPEED = accel, delay, v_ped
    R.RADAR_HALF_FOV, D.D_MIN = fov, d_min
    res = D.run(_world, v_set, d_start, 'radar')
    return {'design': design, 'case': case, 'accel_limit': accel, 'brake_delay': delay, 'v_ped': round(v_ped, 3), 'v_set': v_set,
            'd_start': round(d_start, 3), 'outcome': res['outcome'], 'contact': res['contact'], 'impact_speed': res['impact_speed']}


def ped_speeds(rows):
    out = {}
    for r in rows:
        if r['param'] == 'ped_speed' and r['status'] == 'grounded':
            v = float(r['value']) / 3.6 if r['unit'] == 'km/h' else float(r['value'])
            out[round(v, 3)] = r['label']
    return dict(sorted(out.items()))


def safe_limit(collided_speeds, speeds):
    """Largest speed such that it and every lower speed are collision-free (None if even the lowest collides)."""
    limit = None
    for v in speeds:
        if v in collided_speeds:
            break
        limit = v
    return limit


def main():
    rows = check(json.load(open(os.path.join(HERE, 'extracted.json'), encoding='utf-8')), load_corpus())
    if any(r['status'] == 'rejected' for r in rows):
        sys.exit('check_grounding.py 에서 탈락한 값이 있습니다. 먼저 고치세요.')
    peds = ped_speeds(rows)
    cases = json.load(open(os.path.join(HERE, 'assumptions.json'), encoding='utf-8'))
    lateral = D.PED_Y0 - R.World(None).scene['spawn']['y']        # nose line of the parked cars -> lane centre
    designs = json.load(open(os.path.join(HERE, 'designs.json'), encoding='utf-8'))
    tasks = []
    for name, dz in designs.items():
        for case in ('nominal', 'pessimistic'):
            a, dly = cases[case]['accel_limit'], cases[case]['brake_delay']
            for v_ped in peds:
                for v in R.SPEEDS:
                    head_on = v * lateral / v_ped                   # robot distance when the pedestrian must start
                    for d in sorted({round(max(0.1, head_on + o), 3) for o in TIMING_OFFSETS}):
                        tasks.append((name, dz['half_fov_deg'], dz['d_min'], case, a, dly, v_ped, v, d))
    with Pool(os.cpu_count() or 1) as pool:
        runs = pool.map(_task, tasks, chunksize=8)
    out = os.path.join(ROOT, 'results')
    with open(os.path.join(out, 'doc2test_runs.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(runs[0].keys()))
        w.writeheader()
        w.writerows(runs)

    summary = {'lateral_m': round(lateral, 2), 'ped_speeds': {str(k): v for k, v in peds.items()},
               'assumed_inputs': [r['param'] for r in rows if r['status'] == 'assumed'], 'designs': {}}
    for name, case in [(n, c) for n in designs for c in ('nominal', 'pessimistic')]:
        sub = [r for r in runs if r['design'] == name and r['case'] == case]
        hit = collections.defaultdict(set)
        for r in sub:
            if r['outcome'] == 'collision' and r['contact'] == 'front':
                hit[r['v_ped']].add(r['v_set'])
        limits = {str(vp): safe_limit(hit[vp], R.SPEEDS) for vp in peds}
        vals = [0.0 if v is None else v for v in limits.values()]
        summary['designs'].setdefault(name, {'spec': designs[name]})[case] = {
            'inputs': cases[case], 'n_runs': len(sub),
            'collisions': sum(r['outcome'] == 'collision' for r in sub),
            'front_collisions': sum(r['contact'] == 'front' for r in sub),
            'side_contacts': sum(r['contact'] == 'side' for r in sub),
            'front_no_brake': sum(r['contact'] == 'front' and r['impact_speed'] >= 0.95 * r['v_set'] for r in sub),
            'no_brake_collisions': sum(r['outcome'] == 'collision' and r['impact_speed'] >= 0.95 * r['v_set'] for r in sub),
            'outcomes': dict(collections.Counter(r['outcome'] for r in sub)),
            'interaction_rate': round(sum(r['outcome'] != 'passed' for r in sub) / len(sub), 3),
            'collision_cells': {str(vp): sorted(hit[vp]) for vp in peds},
            'safe_limit_by_ped_speed': limits, 'safe_limit': min(vals),
            'max_impact_speed': max(r['impact_speed'] for r in sub)}
    base = list(csv.DictReader(open(os.path.join(out, 'dart_out_sweep.csv'))))
    base = [r for r in base if r['sensor'] == 'radar']
    bhit = {float(r['v_set']) for r in base if r['outcome'] == 'collision'}
    summary['baseline_grid'] = {'n_runs': len(base), 'ped_speed': 1.4,
                                'outcomes': dict(collections.Counter(r['outcome'] for r in base)),
                                'interaction_rate': round(sum(r['outcome'] != 'passed' for r in base) / len(base), 3),
                                'safe_limit': safe_limit(bhit, R.SPEEDS)}
    json.dump(summary, open(os.path.join(out, 'doc2test_summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
