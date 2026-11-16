#!/usr/bin/env python3
"""Design chart: stop gap over (approach speed, TTC threshold) from the stopping model,
with Gazebo runs from results/aeb_runs.csv overlaid as validation points.

  python3 analysis/sweep_plot.py --delay 0.25 --decel 0.4 --margin 0.05
  (delay/decel default to results/brake_summary.json when it exists)
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import min_ttc_th, stop_gap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, '..', 'results')


def load_runs(path, sim=None):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        rows = [r for r in csv.DictReader(f) if r['result'] == 'stopped' or r['collided'] == '1']
    return [r for r in rows if sim is None or r['sim'] == sim]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--delay', type=float)
    ap.add_argument('--decel', type=float)
    ap.add_argument('--margin', type=float, default=0.05, help='required stop gap [m]')
    ap.add_argument('--sensor-hz', type=float, default=10.0)
    ap.add_argument('--range-res', type=float, default=0.75,
                    help='sensor range resolution [m]; worst-case error is half of it (0 = ideal sensor)')
    ap.add_argument('--v-max', type=float, default=0.8)
    ap.add_argument('--ttc-max', type=float, default=6.0)
    ap.add_argument('--sim', default=None, help='only overlay runs with this sim label')
    ap.add_argument('--runs', default=os.path.join(RESULTS, 'aeb_runs.csv'))
    ap.add_argument('--out', default=os.path.join(RESULTS, 'aeb_design_chart.png'))
    a = ap.parse_args()

    source = 'given'
    summary = os.path.join(RESULTS, 'brake_summary.json')
    if (a.delay is None or a.decel is None) and os.path.exists(summary):
        with open(summary) as f:
            s = json.load(f)
        if s.get('n', 0) > 0:
            a.delay = s['delay']['median'] if a.delay is None else a.delay
            a.decel = s['decel']['median'] if a.decel is None else a.decel
            source = 'measured from bag (n=%d)' % s['n']
    if a.delay is None or a.decel is None:
        sys.exit('give --delay and --decel, or run analysis/bag_brake.py first')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm

    T = 1.0 / a.sensor_hz
    err = a.range_res / 2.0
    v = np.linspace(0.05, a.v_max, 200)
    th = np.linspace(0.1, a.ttc_max, 200)
    V, TH = np.meshgrid(v, th)
    gap = stop_gap(V, TH, a.delay, a.decel, T, err)

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    lim = float(np.max(np.abs(gap)))
    im = ax.pcolormesh(V, TH, gap, cmap='RdBu', norm=TwoSlopeNorm(0.0, -lim, lim), shading='auto')
    fig.colorbar(im, ax=ax, label='stop gap [m]  (negative = collision)')
    ax.contour(V, TH, gap, levels=[0.0], colors='k', linewidths=1.5)
    ax.plot(v, min_ttc_th(v, a.delay, a.decel, a.margin, T, err), 'k--', lw=1.2,
            label='design line: gap = %.2f m' % a.margin)
    runs = load_runs(a.runs, a.sim)
    for r in runs:
        hit = r['collided'] == '1'
        ax.scatter(float(r['v_set']), float(r['ttc_th']), marker='X' if hit else 'o', s=70,
                   c='red' if hit else 'limegreen', edgecolors='k', zorder=3)
    if runs:
        ax.scatter([], [], marker='o', c='limegreen', edgecolors='k', label='Gazebo run: stopped')
        ax.scatter([], [], marker='X', c='red', edgecolors='k', label='Gazebo run: collision')
    ax.set_xlabel('approach speed [m/s]')
    ax.set_ylabel('TTC threshold [s]')
    ax.set_title('AEB design chart  (delay %.2f s, decel %.2f m/s$^2$ %s; sensor %.0f Hz, res %.2f m)'
                 % (a.delay, a.decel, source, a.sensor_hz, a.range_res),
                 fontsize=10)
    ax.legend(loc='upper right', fontsize=8)
    fig.tight_layout()
    fig.savefig(a.out, dpi=160)
    print('saved', a.out, '| %d Gazebo runs overlaid' % len(runs))
    for speed in (0.1, 0.2, 0.3, 0.5, 0.8):
        if speed <= a.v_max:
            print('  v=%.2f m/s -> min ttc_th %.2f s' % (speed, min_ttc_th(speed, a.delay, a.decel, a.margin, T, err)))


if __name__ == '__main__':
    main()
