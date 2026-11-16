"""Figures for the 2D AEB simulation (called by run_sim.py)."""
import json
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Wedge

import run_sim as R

COLORS = {'ok': '#2ca02c', 'too_close': '#ff7f0e', 'collision': '#d62728', 'false_stop': '#9467bd',
          'no_stop': '#7f7f7f'}
LABELS = {'ok': 'stops with gap >= %.1f m' % R.MARGIN, 'too_close': 'stops, gap < %.1f m' % R.MARGIN,
          'collision': 'collision', 'false_stop': 'false stop (parked car in beam)', 'no_stop': 'no stop'}
NOTE = '2D kinematic simulation on the Paldal parking-lot map (not a vehicle test)'


def side_reading(world_free):
    """Smallest radar reading along the aisle with no obstacle: what parked cars alone produce."""
    sp = world_free.scene['spawn']
    vals = []
    for x in np.arange(sp['x'], sp['x'] + R.OBST_AHEAD - 5.5, 0.25):
        d = float(np.min(world_free.cast(x + R.FRONT_OFFSET, sp['y'], R.BEAM, R.RADAR_MAX + 1.0)))
        if d <= R.RADAR_MAX:
            vals.append(round(d / R.RADAR_RES) * R.RADAR_RES)
    return min(vals) if vals else float('inf')


def design_chart(rows, out, side):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    v = np.linspace(R.SPEEDS[0] - 0.05, R.SPEEDS[-1] + 0.05, 100)
    for ax, sensor, title in ((axes[0], 'ideal', 'Ideal range sensor (no beam, no quantization)'),
                              (axes[1], 'radar', 'LD2410-class radar model (+-60 deg, 0.75 m steps, 5 m)')):
        for r in rows:
            if r['sensor'] == sensor:
                ax.scatter(r['v_set'], r['ttc_th'], s=90, c=COLORS[r['outcome']], edgecolors='k', linewidths=0.5)
        err = R.RADAR_RES / 2 if sensor == 'radar' else 0.0
        ax.plot(v, R.min_ttc_th(v, R.ACT_DELAY, R.A_LIMIT, R.MARGIN, 1.0 / R.RADAR_HZ, err), 'k--', lw=1.2,
                label='model: lowest safe threshold')
        if sensor == 'radar' and math.isfinite(side):
            ax.plot(v, side / v, 'k:', lw=1.5, label='model: false-stop limit (%.2f m / v)' % side)
        ax.set_ylim(0.5, R.TTC_THS[-1] + 0.5)
        ax.set_xlabel('approach speed [m/s]')
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc='upper right')
    axes[0].set_ylabel('TTC threshold [s]')
    handles = [plt.Line2D([], [], marker='o', ls='', mfc=COLORS[k], mec='k', ms=9, label=LABELS[k])
               for k in ('ok', 'too_close', 'collision', 'false_stop')]
    fig.legend(handles=handles, loc='lower center', ncol=4, fontsize=9, frameon=False)
    fig.suptitle('AEB design chart: worst case of %d obstacle positions per point' % len(R.OFFSETS), fontsize=11)
    fig.text(0.995, 0.005, NOTE, ha='right', va='bottom', fontsize=7, color='gray')
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    fig.savefig(os.path.join(out, 'sim2d_design_chart.png'), dpi=170)
    plt.close(fig)


def draw_scene(ax, world, xlim, ylim):
    s = world.scene
    ax.imshow(np.array(world.static_img) > 0, extent=(s['x0'], s['x1'], s['y0'], s['y1']), cmap='Greys',
              alpha=0.35, interpolation='nearest')
    for c in s['cars']:
        cs, sn = math.cos(c['yaw']), math.sin(c['yaw'])
        pts = [(c['x'] + cs * dx * c['length'] / 2 - sn * dy * c['width'] / 2,
                c['y'] + sn * dx * c['length'] / 2 + cs * dy * c['width'] / 2)
               for dx, dy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        ax.add_patch(Polygon(pts, closed=True, fc='#4c72b0', ec='k', lw=0.6))
    if world.obstacle_x is not None:
        y = s['spawn']['y']
        ax.add_patch(Polygon([(world.obstacle_x, y - R.OBST_SIZE / 2), (world.obstacle_x + R.OBST_SIZE, y - R.OBST_SIZE / 2),
                              (world.obstacle_x + R.OBST_SIZE, y + R.OBST_SIZE / 2), (world.obstacle_x, y + R.OBST_SIZE / 2)],
                             closed=True, fc='#d62728', ec='k'))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect('equal')
    ax.set_xlabel('x east [m]')


def scene_and_traces(out, world, v_set, th_ok, th_false):
    sp = world.scene['spawn']
    fig = plt.figure(figsize=(11, 7.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1])
    for col, th in enumerate((th_ok, th_false)):
        res, tr = R.run(world, v_set, th, 'radar', keep_trace=True)
        tr = np.array([(a, b, c, d, e if math.isfinite(e) else np.nan, f) for a, b, c, d, e, f, _ in tr])
        states = None
        ax = fig.add_subplot(gs[0, col])
        draw_scene(ax, world, (sp['x'] - 2, sp['x'] + R.OBST_AHEAD + 3), (sp['y'] - 8, sp['y'] + 8))
        ax.plot(tr[:, 1], np.full(len(tr), sp['y']), color='#2ca02c', lw=2.5, label='robot path')
        i_trig = int(np.argmax(tr[:, 5] < tr[:, 5].max() - 1e-9)) if (tr[:, 5] < tr[:, 5].max() - 1e-9).any() else len(tr) - 1
        peak = int(np.argmax(tr[:, 5]))
        after = np.where(tr[peak:, 5] == 0.0)[0]
        i_trig = peak + int(after[0]) if len(after) else len(tr) - 1
        xt = tr[i_trig, 1] + R.FRONT_OFFSET
        ax.add_patch(Wedge((xt, sp['y']), R.RADAR_MAX, -R.RADAR_HALF_FOV, R.RADAR_HALF_FOV, fc='#ff7f0e', alpha=0.22,
                           ec='#ff7f0e'))
        ax.plot(tr[-1, 1], sp['y'], 'ks', ms=7, label='stop position')
        ax.plot(xt, sp['y'], 'o', color='#ff7f0e', ms=6, label='brake decision (radar beam shown)')
        ax.set_ylabel('y north [m]')
        ax.set_title('TTC threshold %.1f s at %.1f m/s -> %s, final gap %.2f m'
                     % (th, v_set, {'ok': 'stops for the obstacle', 'false_stop': 'FALSE STOP at a parked car'}
                        .get(res['outcome'], res['outcome']), res['stop_gap']), fontsize=10)
        ax.legend(fontsize=7.5, loc='lower right')

        ax2 = fig.add_subplot(gs[1, col])
        ax2.plot(tr[:, 0], tr[:, 3], color='k', lw=1.5, label='true gap to obstacle [m]')
        ax2.step(tr[:, 0], tr[:, 4], where='post', color='#ff7f0e', lw=1.5, label='radar reading [m]')
        ax2.axvline(tr[i_trig, 0], color='#ff7f0e', ls=':', lw=1)
        ax2.set_ylim(0, R.OBST_AHEAD + 0.5)
        ax2.set_xlabel('time [s]')
        ax2.set_ylabel('distance [m]')
        ax2.grid(alpha=0.3)
        ax3 = ax2.twinx()
        ax3.plot(tr[:, 0], tr[:, 2], color='#2ca02c', lw=1.5, label='speed [m/s]')
        ax3.set_ylim(0, 1.0)
        ax3.set_ylabel('speed [m/s]')
        h1, l1 = ax2.get_legend_handles_labels()
        h2, l2 = ax3.get_legend_handles_labels()
        ax2.legend(h1 + h2, l1 + l2, fontsize=8, loc='upper right')
    fig.text(0.995, 0.005, NOTE + '; map: team drone survey', ha='right', va='bottom', fontsize=7, color='gray')
    fig.tight_layout(rect=(0, 0.015, 1, 1))
    fig.savefig(os.path.join(out, 'sim2d_scene_runs.png'), dpi=170)
    plt.close(fig)


def make_all(rows, out):
    sp = json.load(open(os.path.join(R.HERE, 'paldal_scene.json')))['spawn']
    side = side_reading(R.World(None))
    design_chart(rows, out, side)
    scene_and_traces(out, R.World(sp['x'] + R.OBST_AHEAD), 0.5, 3.0, 7.0)
    summary = {'side_reading_m': side, 'params': {
        'radar_res_m': R.RADAR_RES, 'radar_half_fov_deg': R.RADAR_HALF_FOV, 'radar_max_m': R.RADAR_MAX,
        'radar_hz_assumed': R.RADAR_HZ, 'accel_limit': R.A_LIMIT, 'act_delay_assumed_s': R.ACT_DELAY,
        'margin_m': R.MARGIN, 'obstacle_offsets_m': R.OFFSETS}, 'window': {}}
    for sensor in ('ideal', 'radar'):
        for v in R.SPEEDS:
            ok = sorted(r['ttc_th'] for r in rows if r['sensor'] == sensor and r['v_set'] == v and r['outcome'] == 'ok')
            summary['window'].setdefault(sensor, {})['%.1f' % v] = [ok[0], ok[-1]] if ok else None
    json.dump(summary, open(os.path.join(out, 'sim2d_summary.json'), 'w'), indent=1)
    print(json.dumps(summary['window'], indent=1), 'side reading', side)
