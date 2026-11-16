#!/usr/bin/env python3
"""2D closed-loop AEB simulation on the Paldal parking-lot map (no Gazebo, no ROS).

Uses the same controller and radar model as the ROS node (aeb/aeb_core.py). The robot drives
east along the middle aisle from the team's spawn point toward a 0.5 m box placed in the aisle.
Geometry: static occupancy map + parked cars exported by sim2d/extract_scene.py.

  python3 sim2d/run_sim.py            # sweep + figures into results/

This is a kinematic simulation: a point robot whose speed follows the command with an
acceleration limit and a fixed actuation delay. It is not a Gazebo or real-robot run.
"""
import csv
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'aeb'))
sys.path.insert(0, os.path.join(ROOT, 'analysis'))
from aeb_core import STOPPED, AebController, RadarModel  # noqa: E402
from model import min_ttc_th  # noqa: E402

# ---- parameters and where each value comes from ---------------------------------------------
RADAR_RES = 0.75        # m    LD2410C manual: distance resolution 0.75 m
RADAR_HALF_FOV = 60.0   # deg  LD2410C manual: +-60 deg
RADAR_MAX = 5.0         # m    LD2410C manual: farthest sensing distance 5 m
RADAR_HZ = 10.0         # Hz   ASSUMED until measured with radar/log_radar.py
A_LIMIT = 1.0           # m/s2 team sim: diff-drive max_linear_acceleration
ACT_DELAY = 0.10        # s    ASSUMED command-to-motion delay
FRONT_OFFSET = 0.10     # m    sensor to front bumper (team sim: placeholder body 0.30 m long)
HALF_WIDTH = 0.15       # m    collision corridor half width (body 0.20 m wide + margin)
MARGIN = 0.30           # m    required stop gap
OBST_AHEAD = 12.0       # m    obstacle distance from the start
OBST_SIZE = 0.5         # m
DT = 0.02
SPEEDS = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]         # team sim: max 0.8, Nav2 cruise 0.5
TTC_THS = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0, 8.0]
OFFSETS = [0.0, 0.15, 0.30, 0.45, 0.60]              # shift the obstacle to cover quantization phases


class World(object):
    def __init__(self, obstacle_x=None):
        self.scene = json.load(open(os.path.join(HERE, 'paldal_scene.json')))
        s = self.scene
        self.res = s['resolution']
        static = np.array(Image.open(os.path.join(HERE, s['static_png']))) == s['occupied_value']
        img = Image.fromarray((static * 255).astype(np.uint8))
        self.static_img = img.copy()
        draw = ImageDraw.Draw(img)
        for c in s['cars']:
            draw.polygon(self._box(c['x'], c['y'], c['yaw'], c['length'], c['width']), fill=255)
        self.obstacle_x = obstacle_x
        if obstacle_x is not None:
            draw.polygon(self._box(obstacle_x + OBST_SIZE / 2, s['spawn']['y'], 0.0, OBST_SIZE, OBST_SIZE), fill=255)
        self.occ = np.array(img) > 0
        self.h, self.w = self.occ.shape

    def _px(self, x, y):
        return ((x - self.scene['x0']) / self.res, (self.scene['y1'] - y) / self.res)

    def _box(self, x, y, yaw, length, width):
        c, s_ = math.cos(yaw), math.sin(yaw)
        pts = []
        for dx, dy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            lx, ly = dx * length / 2, dy * width / 2
            pts.append(self._px(x + c * lx - s_ * ly, y + s_ * lx + c * ly))
        return pts

    def cast(self, x, y, angles, max_range, step=0.025):
        """First occupied distance [m] along each angle (inf if none within max_range)."""
        d = np.arange(step, max_range + step, step)
        xs = x + np.outer(np.cos(angles), d)
        ys = y + np.outer(np.sin(angles), d)
        col = ((xs - self.scene['x0']) / self.res).astype(int)
        row = ((self.scene['y1'] - ys) / self.res).astype(int)
        ok = (col >= 0) & (col < self.w) & (row >= 0) & (row < self.h)
        hit = np.zeros(xs.shape, bool)
        hit[ok] = self.occ[row[ok], col[ok]]
        first = np.where(hit.any(axis=1), hit.argmax(axis=1), -1)
        return np.where(first >= 0, d[np.clip(first, 0, len(d) - 1)], np.inf)


BEAM = np.radians(np.arange(-RADAR_HALF_FOV, RADAR_HALF_FOV + 0.5, 1.0))


def run(world, v_set, ttc_th, sensor, keep_trace=False):
    """One approach. Returns a result dict (and the trace when asked)."""
    sp = world.scene['spawn']
    x, y, v, t = sp['x'], sp['y'], 0.0, 0.0
    ctrl = AebController(v_set, ttc_th, a_brake=0.0, brake_delay=0.0, a_accel=A_LIMIT)
    radar = RadarModel(RADAR_RES, RADAR_HZ, RADAR_MAX)
    ideal = RadarModel(0.0, RADAR_HZ, 1e9)
    queue, trace = [], []
    min_gap, sensed_at_trigger, gap_at_trigger = float('inf'), None, None
    lanes = np.array([-HALF_WIDTH, 0.0, HALF_WIDTH])
    while t < 90.0:
        sx = x + FRONT_OFFSET - 0.0                      # sensor sits at the bumper in this model
        gap = float(np.min([world.cast(sx, y + o, np.array([0.0]), 30.0)[0] for o in lanes]))
        beam = float(np.min(world.cast(sx, y, BEAM, RADAR_MAX + 1.0)))
        sensed = radar.update(t, beam) if sensor == 'radar' else ideal.update(t, gap)
        was = ctrl.state
        cmd = ctrl.step(t, DT, sensed, v)
        if was == 'CRUISE' and ctrl.state != 'CRUISE':
            sensed_at_trigger, gap_at_trigger = sensed, gap
        queue.append((t + ACT_DELAY, cmd))
        while queue and queue[0][0] <= t + 1e-9:
            target = queue.pop(0)[1]
            applied = target
        if 'applied' not in locals():
            applied = 0.0
        v += max(-A_LIMIT * DT, min(A_LIMIT * DT, applied - v))
        v = max(v, 0.0)
        x += v * DT
        min_gap = min(min_gap, gap)
        if keep_trace:
            trace.append((t, x, v, gap, sensed, cmd, ctrl.state))
        if gap <= 0.0:
            break
        if ctrl.state == STOPPED and v == 0.0:
            break
        t += DT
    gap = float(np.min([world.cast(x + FRONT_OFFSET, y + o, np.array([0.0]), 30.0)[0] for o in lanes]))
    collided = min_gap <= 0.03
    false_stop = (not collided and ctrl.state == STOPPED and gap_at_trigger is not None
                  and sensed_at_trigger < gap_at_trigger - 1.0)
    if collided:
        outcome = 'collision'
    elif false_stop:
        outcome = 'false_stop'
    elif ctrl.state == STOPPED:
        outcome = 'ok' if gap >= MARGIN else 'too_close'
    else:
        outcome = 'no_stop'
    res = {'sensor': sensor, 'v_set': v_set, 'ttc_th': ttc_th, 'outcome': outcome,
           'stop_gap': round(gap, 3), 'min_gap': round(min_gap, 3),
           'sensed_at_trigger': sensed_at_trigger, 'gap_at_trigger': gap_at_trigger, 'stop_x': round(x, 3)}
    return (res, trace) if keep_trace else res


RANK = {'collision': 0, 'too_close': 1, 'false_stop': 2, 'no_stop': 3, 'ok': 4}


def sweep():
    rows = []
    sp = json.load(open(os.path.join(HERE, 'paldal_scene.json')))['spawn']
    worlds = [World(sp['x'] + OBST_AHEAD + o) for o in OFFSETS]
    for sensor in ('ideal', 'radar'):
        for v in SPEEDS:
            for th in TTC_THS:
                runs = [run(w, v, th, sensor) for w in worlds]
                worst = min(runs, key=lambda r: (RANK[r['outcome']], r['stop_gap']))
                worst['n_offsets'] = len(runs)
                worst['outcomes'] = '/'.join(r['outcome'] for r in runs)
                rows.append(worst)
        print(sensor, 'done')
    return rows


if __name__ == '__main__':
    out = os.path.join(ROOT, 'results')
    os.makedirs(out, exist_ok=True)
    rows = sweep()
    with open(os.path.join(out, 'sim2d_sweep.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    import plots
    plots.make_all(rows, out)
