#!/usr/bin/env python3
"""Accident scenario: a pedestrian steps out from between parked cars into the robot's path.

Same map, controller and radar model as run_sim.py. The pedestrian waits at the nose line of
the parked cars (hidden from the robot by them) and starts crossing the aisle when the robot's
bumper is `d_start` metres before the crossing point.

  python3 sim2d/dart_out.py           # sweep -> results/dart_out_sweep.csv + summary

Kinematic 2D simulation; not a Gazebo or real-robot run.
"""
import csv
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_sim as R  # noqa: E402
from aeb_core import STOPPED, AebController, RadarModel  # noqa: E402

PED_SPEED = 1.4        # m/s  ASSUMED brisk walking speed
PED_RADIUS = 0.25      # m    pedestrian modelled as a 0.5 m disc
CROSS_X = -27.0        # m    gap between two parked cars on the north side (pcar at x=-28.3 and -25.7)
PED_Y0 = 52.4          # m    start: nose line of the north row (aisle centre is y=50.2)
ROBOT_REAR, ROBOT_FRONT, ROBOT_HALF_W = 0.20, 0.10, 0.10   # body 0.30 x 0.20 m around the reference point
TTC_TH = 2.5           # s    threshold chosen in the static-obstacle sweep
D_STARTS = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0]
D_MIN = 0.0           # m    brake regardless of TTC inside this gap (0 = TTC rule only, as in the first sweep)


def ped_seen(world, sx, sy, px, py, half_fov, max_range):
    """Radial distance to the pedestrian if inside the beam and not hidden by a parked car."""
    dx, dy = px - sx, py - sy
    dist = math.hypot(dx, dy)
    if dist - PED_RADIUS > max_range or abs(math.atan2(dy, dx)) > half_fov:
        return float('inf')
    block = float(world.cast(sx, sy, np.array([math.atan2(dy, dx)]), dist)[0])
    if block < dist - PED_RADIUS:
        return float('inf')
    return max(dist - PED_RADIUS, 0.0)


def run(world, v_set, d_start, sensor, ttc_th=TTC_TH, keep_trace=False):
    sp = world.scene['spawn']
    y = sp['y']
    x = min(sp['x'], CROSS_X - d_start - R.FRONT_OFFSET - v_set * 4.0 - 1.0)   # room to reach speed
    v, t, applied = 0.0, 0.0, 0.0
    ctrl = AebController(v_set, ttc_th, a_brake=0.0, brake_delay=0.0, d_min=D_MIN, a_accel=R.A_LIMIT)
    radar = RadarModel(R.RADAR_RES, R.RADAR_HZ, R.RADAR_MAX)
    ideal = RadarModel(0.0, R.RADAR_HZ, 1e9)
    px, py, walking = CROSS_X, PED_Y0, False
    queue, trace = [], []
    collided, min_sep, t_walk, braked_for_ped, contact = False, float('inf'), None, None, ''
    half_fov = math.radians(R.RADAR_HALF_FOV)
    while t < 120.0:
        sx = x + R.FRONT_OFFSET
        if not walking and CROSS_X - sx <= d_start:
            walking, t_walk = True, t
        if walking:
            py -= PED_SPEED * R.DT
        # what the sensors see
        beam = R.BEAM if abs(R.RADAR_HALF_FOV - 60.0) < 1e-9 else np.radians(np.arange(-R.RADAR_HALF_FOV, R.RADAR_HALF_FOV + 0.1, 2.0))
        beam_static = float(np.min(world.cast(sx, y, beam, R.RADAR_MAX + 1.0)))
        beam_ped = ped_seen(world, sx, y, px, py, half_fov, R.RADAR_MAX)
        in_lane = abs(py - y) <= R.HALF_WIDTH + PED_RADIUS and px > sx
        lane_gap = (px - sx - PED_RADIUS) if in_lane else float('inf')
        sensed = radar.update(t, min(beam_static, beam_ped)) if sensor == 'radar' else ideal.update(t, lane_gap)
        was = ctrl.state
        cmd = ctrl.step(t, R.DT, sensed, v)
        if was == 'CRUISE' and ctrl.state != 'CRUISE':
            braked_for_ped = walking and (sensor != 'radar' or beam_ped <= beam_static)
        queue.append((t + R.ACT_DELAY, cmd))
        while queue and queue[0][0] <= t + 1e-9:
            applied = queue.pop(0)[1]
        v = max(0.0, v + max(-R.A_LIMIT * R.DT, min(R.A_LIMIT * R.DT, applied - v)))
        x += v * R.DT
        # collision: disc against the robot body rectangle
        cx = min(max(px, x - ROBOT_REAR), x + ROBOT_FRONT)
        cy = min(max(py, y - ROBOT_HALF_W), y + ROBOT_HALF_W)
        sep = math.hypot(px - cx, py - cy) - PED_RADIUS
        if walking:
            min_sep = min(min_sep, sep)
        if keep_trace:
            trace.append((t, x, v, px, py, sensed, ctrl.state))
        if walking and sep <= 0.0 and v > 0.02:
            collided = True
            # front: the pedestrian is ahead of the front edge (robot runs into them); side: they walk into the body
            contact = 'front' if px >= x + ROBOT_FRONT else 'side'
            break
        if walking and py < y - 3.0:             # pedestrian has left the aisle
            break
        if ctrl.state == STOPPED and v == 0.0 and not walking:
            break                                  # false stop before the pedestrian even moved
        t += R.DT
    if collided:
        outcome = 'collision'
    elif ctrl.state == STOPPED and not walking:
        outcome = 'false_stop'
    elif ctrl.state == 'CRUISE':
        outcome = 'passed'                         # never braked and never touched
    else:
        outcome = 'avoided'
    res = {'sensor': sensor, 'v_set': v_set, 'd_start': d_start, 'ttc_th': ttc_th, 'outcome': outcome,
           'min_sep': None if math.isinf(min_sep) else round(min_sep, 3), 'impact_speed': round(v, 3) if collided else 0.0,
           'braked_for_ped': braked_for_ped, 'contact': contact}
    return (res, trace) if keep_trace else res


def unavoidable(v, d_start):
    """True when even an instant decision at the moment the pedestrian starts cannot stop in time
    AND the pedestrian reaches the lane before the robot has passed."""
    return v * R.ACT_DELAY + v * v / (2 * R.A_LIMIT) > d_start


if __name__ == '__main__':
    world = R.World(None)
    rows = []
    for sensor in ('ideal', 'radar'):
        for v in R.SPEEDS:
            for d in D_STARTS:
                rows.append(run(world, v, d, sensor))
    out = os.path.join(R.ROOT, 'results')
    with open(os.path.join(out, 'dart_out_sweep.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    summary = {'params': {'ped_speed_assumed': PED_SPEED, 'ttc_th': TTC_TH, 'cross_x': CROSS_X, 'ped_y0': PED_Y0}}
    for sensor in ('ideal', 'radar'):
        sub = [r for r in rows if r['sensor'] == sensor]
        summary[sensor] = {k: sum(r['outcome'] == k for r in sub) for k in ('collision', 'avoided', 'passed', 'false_stop')}
        summary[sensor]['n'] = len(sub)
        summary[sensor]['max_impact_speed'] = max(r['impact_speed'] for r in sub)
    json.dump(summary, open(os.path.join(out, 'dart_out_summary.json'), 'w'), indent=1)
    print(json.dumps(summary, indent=1))
    for sensor in ('ideal', 'radar'):
        print(sensor)
        for d in reversed(D_STARTS):
            print('  d=%.1f ' % d + ' '.join({'collision': 'X', 'avoided': 'o', 'passed': '-', 'false_stop': 'F'}[r['outcome']]
                                              for r in rows if r['sensor'] == sensor and r['d_start'] == d))
