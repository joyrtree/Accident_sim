#!/usr/bin/env python3
"""Large-type figures for the talk: v_grid, v_doc, v_blind, v_fix (read results/doc2test_summary.json)."""
import csv
import json
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.patches import Arc, FancyArrowPatch, Rectangle, Wedge  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', '..', 'results')
for f in ('NotoSansCJK-Regular.ttc', 'NotoSansCJK-Bold.ttc'):
    p = '/usr/share/fonts/opentype/noto/' + f
    if os.path.exists(p):
        fm.fontManager.addfont(p)
        plt.rcParams['font.family'] = 'Noto Sans CJK KR'
plt.rcParams['axes.unicode_minus'] = False
INK, MUTE, GREY, GREEN, RED, ORANGE, PURPLE = '#101B2D', '#5B6577', '#D5DAE2', '#2FA36B', '#D83A3A', '#F26B21', '#6B4FC0'
S = json.load(open(os.path.join(RES, 'doc2test_summary.json'), encoding='utf-8'))
base = [r for r in csv.DictReader(open(os.path.join(RES, 'dart_out_sweep.csv'))) if r['sensor'] == 'radar']
speeds = sorted({float(r['v_set']) for r in base})


def clean(ax):
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=MUTE)


def save(fig, name):
    fig.savefig(os.path.join(HERE, name), facecolor='white')
    plt.close(fig)


# ---- v_grid: the hand-made grid ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 5.6), dpi=150)
ds = sorted({float(r['d_start']) for r in base})
col = {'passed': GREY, 'avoided': GREEN, 'collision': RED, 'false_stop': ORANGE}
for r in base:
    ax.add_patch(Rectangle((speeds.index(float(r['v_set'])), ds.index(float(r['d_start']))), 0.93, 0.93, fc=col[r['outcome']], ec='white'))
ax.set_xlim(-0.05, len(speeds)); ax.set_ylim(-0.05, len(ds))
ax.set_xticks([i + 0.46 for i in range(len(speeds))]); ax.set_xticklabels(['%.1f' % v for v in speeds], fontsize=20)
ax.set_yticks([i + 0.46 for i in range(len(ds))]); ax.set_yticklabels(['%.0f m' % d if d == int(d) else '%.1f m' % d for d in ds], fontsize=18)
ax.set_xlabel('로봇 속도 (m/s)', fontsize=22, color=INK); ax.set_ylabel('사람이 나올 때 거리', fontsize=22, color=INK)
ax.text(3.5, 6.0, '회색: 만나지도 않음', fontsize=24, color=INK, weight='bold', ha='center', va='center')
clean(ax); fig.tight_layout(); save(fig, 'v_grid.png')

# ---- v_doc: document-grounded scenarios on the current design ---------------------------------
fig, ax = plt.subplots(figsize=(8.6, 5.6), dpi=150)
peds = [float(k) for k in S['ped_speeds']]
short = ['느린 보행자', '일반 보행자', '평균 보행자', '달려 나온 어린이', '달리는 성인']
hit = S['designs']['A']['nominal']['collision_cells']
for j, vp in enumerate(S['ped_speeds']):
    for i, v in enumerate(speeds):
        ax.add_patch(Rectangle((i, j), 0.93, 0.93, fc=RED if v in hit[vp] else GREEN, ec='white'))
for j, vp in enumerate(peds):
    x = (vp / math.tan(math.radians(60)) - speeds[0]) / (speeds[1] - speeds[0]) + 0.46
    if x < len(speeds):
        ax.plot([x, x], [j + 0.02, j + 0.91], color=INK, lw=6)
ax.set_xlim(-0.05, len(speeds)); ax.set_ylim(-0.05, len(peds))
ax.set_xticks([i + 0.46 for i in range(len(speeds))]); ax.set_xticklabels(['%.1f' % v for v in speeds], fontsize=20)
ax.set_yticks([j + 0.46 for j in range(len(peds))]); ax.set_yticklabels(['%s\n%.1f m/s' % (s, p) for s, p in zip(short, peds)], fontsize=16)
ax.set_xlabel('로봇 속도 (m/s)', fontsize=22, color=INK)
clean(ax); fig.tight_layout(); save(fig, 'v_doc.png')

# ---- v_blind: why a slow robot cannot see the pedestrian ---------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 6.2), dpi=150)
for ax, v_r, head in zip(axes, (0.2, 0.8), ('로봇이 느릴 때 (0.2 m/s)', '로봇이 빠를 때 (0.8 m/s)')):
    th = math.degrees(math.atan2(1.0, v_r))
    seen = th < 60
    c = GREEN if seen else RED
    ax.add_patch(Wedge((0, 0), 2.9, -60, 60, fc=ORANGE, alpha=0.22, ec=ORANGE, lw=2))
    ax.plot([0, 3.1], [0, 0], color=MUTE, lw=1.5, ls=(0, (4, 4)))
    ax.add_patch(Rectangle((-0.34, -0.17), 0.44, 0.34, fc=INK, ec='white', lw=2, zorder=5))
    rs = [2.5, 1.9, 1.3, 0.7]
    pts = [(r * math.cos(math.radians(th)), r * math.sin(math.radians(th))) for r in rs]
    ax.plot([0, pts[0][0]], [0, pts[0][1]], color=c, lw=2.5, ls=(0, (2, 3)))
    for k, (x, y) in enumerate(pts):
        ax.plot(x, y, 'o', ms=26, color=c, mec='white', mew=2.5, alpha=0.45 + 0.18 * k, zorder=6)
    ax.add_patch(FancyArrowPatch((pts[0][0] + 0.32, pts[0][1] - 0.05), (pts[2][0] + 0.32, pts[2][1] - 0.05), arrowstyle='-|>', mutation_scale=30, color=c, lw=3))
    ax.add_patch(Arc((0, 0), 1.3, 1.3, theta1=0, theta2=th, color=INK, lw=2.5))
    ax.text(0.62 * math.cos(math.radians(th / 2)) + 0.25, 0.62 * math.sin(math.radians(th / 2)) + 0.08, '%.0f°' % th, fontsize=30, color=INK, weight='bold')
    ax.text(2.35, -0.95, '레이더가\n보는 범위\n(좌우 60°)', fontsize=19, color='#B4500F', ha='center', va='center')
    ax.text(-0.12, -0.5, '로봇', fontsize=20, color=INK, ha='center', weight='bold')
    ax.text(pts[0][0] + (0.75 if not seen else 0.55), pts[0][1] + 0.02, '사람\n1.0 m/s', fontsize=20, color=c, weight='bold', va='center')
    ax.set_title(head, fontsize=27, color=INK, weight='bold', pad=14)
    ax.text(1.25, -1.72, '끝까지 시야 밖 → 제동 없이 충돌' if not seen else '시야 안 → 보고 멈춘다', fontsize=24, color=c, weight='bold', ha='center')
    ax.set_xlim(-0.9, 3.4); ax.set_ylim(-2.0, 2.9); ax.set_aspect('equal'); ax.axis('off')
fig.tight_layout(); save(fig, 'v_blind.png')

# ---- v_fix: frontal collisions by design ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=150)
names = ['A', 'B', 'C']
labels = ['지금 설계\n앞만 본다', '옆도 본다', '옆도 보고\n가까우면 무조건 정지']
nom = [sum(len(v) for v in S['designs'][d]['nominal']['collision_cells'].values()) for d in names]
pes = [sum(len(v) for v in S['designs'][d]['pessimistic']['collision_cells'].values()) for d in names]
for i, (n, p) in enumerate(zip(nom, pes)):
    ax.bar(i - 0.2, n, 0.38, color=RED if i < 2 else GREEN)
    ax.bar(i + 0.2, p, 0.38, color='white', ec=PURPLE, hatch='//', lw=2)
    ax.text(i - 0.2, n + 1.2, '%d개' % n, ha='center', fontsize=30, weight='bold', color=INK)
    ax.text(i + 0.2, p + 1.2, '%d개' % p, ha='center', fontsize=24, color=PURPLE, weight='bold')
ax.set_xticks(range(3)); ax.set_xticklabels(labels, fontsize=21, color=INK)
ax.set_yticks([]); ax.set_ylim(0, 50)
ax.bar(0, 0, color=RED, label='정면 충돌이 난 조합 (35개 중)')
ax.bar(0, 0, color='white', ec=PURPLE, hatch='//', label='재 보지 않은 값 두 개를 나쁘게 잡으면')
ax.legend(fontsize=19, frameon=False, loc='upper right')
clean(ax); fig.tight_layout(); save(fig, 'v_fix.png')
print('saved v_grid, v_doc, v_blind, v_fix')
