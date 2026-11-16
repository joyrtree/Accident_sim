import csv, json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Polygon, Wedge, Rectangle, Circle
REPO = '/home/claude/japan_presentation_project'
sys.path.insert(0, REPO + '/sim2d')
import run_sim as R, dart_out as D
for f in ('NotoSansCJK-Regular.ttc', 'NotoSansCJK-Bold.ttc'):
    fm.fontManager.addfont('/usr/share/fonts/opentype/noto/' + f)
plt.rcParams['font.family'] = 'Noto Sans CJK KR'; plt.rcParams['axes.unicode_minus'] = False
INK, MUTE, BG = '#101B2D', '#5B6577', '#FFFFFF'
ORANGE, GREEN, RED, PURPLE, CAR, GREY = '#F26B21', '#1E9E5A', '#D83A3A', '#7A4FD0', '#3D4A60', '#B9C0CC'
world = R.World(None); sp = world.scene['spawn']; y = sp['y']

def snap(v, d, fname, title_col, label):
    res, tr = D.run(world, v, d, 'radar', keep_trace=True)
    tr = np.array([(a, b, c, e, f, g if math.isfinite(g) else np.nan) for a, b, c, e, f, g, _ in tr])
    fig, ax = plt.subplots(figsize=(9.6, 6.0), dpi=200); fig.patch.set_facecolor(BG); ax.set_facecolor('#EEF1F5')
    s = world.scene
    for c in s['cars']:
        cs, sn = math.cos(c['yaw']), math.sin(c['yaw'])
        pts = [(c['x'] + cs*dx*c['length']/2 - sn*dy*c['width']/2, c['y'] + sn*dx*c['length']/2 + cs*dy*c['width']/2) for dx, dy in ((1,1),(1,-1),(-1,-1),(-1,1))]
        ax.add_patch(Polygon(pts, closed=True, fc=CAR, ec='white', lw=1.2))
    xe = tr[-1, 1]
    # beam at the moment the pedestrian starts
    i0 = int(np.argmax(tr[:, 4] < D.PED_Y0 - 1e-6)); xs = tr[i0, 1] + R.FRONT_OFFSET
    ax.add_patch(Wedge((xs, y), R.RADAR_MAX, -60, 60, fc=ORANGE, alpha=0.18, ec=ORANGE, lw=1.2))
    ax.plot([tr[0, 1], xe], [y, y], color=GREEN, lw=5, solid_capstyle='round')
    ax.add_patch(Rectangle((xe - 0.2, y - 0.1), 0.3, 0.2, fc=INK, ec='white', lw=1.2, zorder=5))
    ax.plot([D.CROSS_X, D.CROSS_X], [D.PED_Y0, tr[-1, 4]], color=RED, lw=4, ls=(0, (1, 1.2)), zorder=4)
    ax.add_patch(Circle((D.CROSS_X, D.PED_Y0), 0.25, fc='white', ec=RED, lw=2.5, zorder=5))
    ax.add_patch(Circle((D.CROSS_X, tr[-1, 4]), 0.25, fc=RED, ec='white', lw=1.5, zorder=6))
    ax.text(D.CROSS_X + 0.55, D.PED_Y0 + 0.1, '보행자 출발\n(차 사이)', fontsize=15, color=RED, weight='bold', va='center')
    ax.text(xs, y - 0.9, '이때 로봇 위치\n(%.1f m 앞)' % d, fontsize=14, color=ORANGE, weight='bold', ha='center', va='top')
    ax.plot(xs, y, 'o', color=ORANGE, ms=9, mec='white', mew=1.5, zorder=6)
    ax.text(D.CROSS_X - 6.6, y + 5.9, label, fontsize=22, color=title_col, weight='bold',
            bbox=dict(boxstyle='round,pad=0.4', fc='white', ec=title_col, lw=2))
    ax.plot([D.CROSS_X - 6.5, D.CROSS_X - 4.5], [y - 6.3, y - 6.3], color=INK, lw=3); ax.text(D.CROSS_X - 5.5, y - 6.0, '2 m', ha='center', fontsize=13)
    ax.set_xlim(D.CROSS_X - 7, D.CROSS_X + 5.8); ax.set_ylim(y - 6.8, y + 7.2 - 6.0 * 0 ); ax.set_ylim(y - 7, y + 7 + 1.0 - 1.0)
    ax.set_aspect('equal'); ax.axis('off'); fig.subplots_adjust(0, 0, 1, 1); fig.savefig('img/' + fname, facecolor=BG); plt.close(fig)
    return res
print(snap(0.5, 1.5, 'dart_avoid.png', GREEN, '0.5 m/s · 1.5 m 앞 돌출 → 정지'))
print(snap(0.8, 1.0, 'dart_hit.png', RED, '0.8 m/s · 1.0 m 앞 돌출 → 충돌'))

rows = list(csv.DictReader(open(REPO + '/results/dart_out_sweep.csv')))
COL = {'collision': RED, 'avoided': GREEN, 'passed': GREY, 'false_stop': PURPLE}
fig, axes = plt.subplots(1, 2, figsize=(14, 6.0), dpi=200, sharey=True); fig.patch.set_facecolor(BG)
for ax, sensor, title in ((axes[0], 'radar', '우리 레이더 (넓은 빔)'), (axes[1], 'ideal', '정면만 보는 센서 (비교)')):
    ys = {d: i for i, d in enumerate(D.D_STARTS)}
    for r in rows:
        if r['sensor'] == sensor:
            ax.scatter(float(r['v_set']), ys[float(r['d_start'])], s=520, c=COL[r['outcome']], edgecolors='white', linewidths=1.5,
                       marker='X' if r['outcome'] == 'collision' else 'o', zorder=3)
    n = sum(r['sensor'] == sensor and r['outcome'] == 'collision' for r in rows)
    ax.set_title('%s  —  충돌 %d건' % (title, n), fontsize=20, weight='bold', color=INK, pad=14)
    ax.set_xticks(R.SPEEDS); ax.set_yticks(range(len(D.D_STARTS))); ax.set_yticklabels(['%.1f' % d for d in D.D_STARTS])
    ax.set_xlabel('로봇 속도 [m/s]', fontsize=17, color=MUTE); ax.tick_params(labelsize=15, colors=MUTE)
    ax.set_xlim(0.12, 0.88); ax.set_ylim(-0.6, len(D.D_STARTS) - 0.4); ax.grid(alpha=0.2, zorder=0)
    for sde in ('top', 'right'): ax.spines[sde].set_visible(False)
axes[0].set_ylabel('보행자가 튀어나온 순간의 거리 [m]', fontsize=17, color=MUTE)
axes[0].add_patch(Rectangle((0.15, -0.45), 0.4, 7.9, fill=False, ec=INK, lw=3, ls='--', zorder=4))
axes[0].text(0.35, 7.05, '0.5 m/s 이하: 충돌 0건', fontsize=17, weight='bold', color=INK, ha='center', bbox=dict(boxstyle='round,pad=0.3', fc='white', ec=INK, lw=1.5), zorder=6)
fig.tight_layout(); fig.savefig('img/dart_grid.png', facecolor=BG); plt.close(fig)
