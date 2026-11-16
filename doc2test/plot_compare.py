#!/usr/bin/env python3
"""Figures for the document-grounded scenario study.

fig1: hand-made grid (sim2d/dart_out.py) vs document-grounded scenarios on the current design (A)
fig2: frontal collisions for designs A, B, C, with the unsourced inputs at their nominal and pessimistic values
"""
import csv
import json
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RES = os.path.join(ROOT, 'results')
for f in ('NotoSansCJK-Regular.ttc', 'NotoSansCJK-Bold.ttc'):
    p = '/usr/share/fonts/opentype/noto/' + f
    if os.path.exists(p):
        fm.fontManager.addfont(p)
        plt.rcParams['font.family'] = 'Noto Sans CJK KR'
plt.rcParams['axes.unicode_minus'] = False
INK, MUTE, GREY, GREEN, RED, ORANGE = '#101B2D', '#5B6577', '#D5DAE2', '#2FA36B', '#D83A3A', '#F2A03D'

S = json.load(open(os.path.join(RES, 'doc2test_summary.json'), encoding='utf-8'))
base = [r for r in csv.DictReader(open(os.path.join(RES, 'dart_out_sweep.csv'))) if r['sensor'] == 'radar']
speeds = sorted({float(r['v_set']) for r in base})
peds = [float(k) for k in S['ped_speeds']]
ped_labels = ['%.2f m/s\n%s' % (float(k), v.split(' (')[0]) for k, v in S['ped_speeds'].items()]


def clean(ax):
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=MUTE)


def cells(ax, design, show_pess, labels=True):
    nom = S['designs'][design]['nominal']['collision_cells']
    pes = S['designs'][design]['pessimistic']['collision_cells']
    for j, vp in enumerate(S['ped_speeds']):
        for i, v in enumerate(speeds):
            if v in nom[vp]:
                ax.add_patch(Rectangle((i, j), 0.94, 0.94, fc=RED, ec='white'))
            elif show_pess and v in pes[vp]:
                ax.add_patch(Rectangle((i, j), 0.94, 0.94, fc=ORANGE, ec='white', hatch='//'))
            else:
                ax.add_patch(Rectangle((i, j), 0.94, 0.94, fc=GREEN, ec='white'))
    ax.set_xlim(-0.1, len(speeds)); ax.set_ylim(-0.1, len(peds))
    ax.set_xticks([i + 0.47 for i in range(len(speeds))]); ax.set_xticklabels(['%.1f' % v for v in speeds], fontsize=15)
    ax.set_yticks([j + 0.47 for j in range(len(peds))])
    ax.set_yticklabels(ped_labels if labels else ['%.2f' % p for p in peds], fontsize=13 if labels else 15)
    ax.set_xlabel('로봇 속도 (m/s)', fontsize=17, color=INK)
    clean(ax)


# ---- fig1 -------------------------------------------------------------------------------------
fig, (a, b) = plt.subplots(1, 2, figsize=(16, 6.4), dpi=150, gridspec_kw={'width_ratios': [1, 1.15]})
ds = sorted({float(r['d_start']) for r in base})
col = {'passed': GREY, 'avoided': GREEN, 'collision': RED, 'false_stop': ORANGE}
for r in base:
    a.add_patch(Rectangle((speeds.index(float(r['v_set'])), ds.index(float(r['d_start']))), 0.94, 0.94, fc=col[r['outcome']], ec='white'))
a.set_xlim(-0.1, len(speeds)); a.set_ylim(-0.1, len(ds))
a.set_xticks([i + 0.47 for i in range(len(speeds))]); a.set_xticklabels(['%.1f' % v for v in speeds], fontsize=15)
a.set_yticks([i + 0.47 for i in range(len(ds))]); a.set_yticklabels(['%.1f' % d for d in ds], fontsize=15)
a.set_xlabel('로봇 속도 (m/s)', fontsize=17, color=INK); a.set_ylabel('보행자가 나올 때 로봇까지 거리 (m)', fontsize=17, color=INK)
a.set_title('(a) 임의로 정한 격자 %d가지 (보행자 1.4 m/s 한 가지)' % len(base), fontsize=18, color=INK, weight='bold', loc='left', pad=12)
clean(a)
cells(b, 'A', False)
half = math.radians(S['designs']['A']['spec']['half_fov_deg'])
for j, vp in enumerate(peds):                      # robot speed below which the pedestrian stays outside the beam
    x = (vp / math.tan(half) - speeds[0]) / (speeds[1] - speeds[0]) + 0.47
    if -0.1 < x < len(speeds):
        b.plot([x, x], [j + 0.02, j + 0.92], color=INK, lw=4)
b.set_ylabel('보행자 속도 (문서에서 뽑은 값)', fontsize=17, color=INK)
b.set_title('(b) 문서 근거 시나리오, 현재 설계 A (검은 선 왼쪽은 시야 밖)', fontsize=18, color=INK, weight='bold', loc='left', pad=12)
fig.legend(handles=[Patch(fc=GREEN, label='충돌 없음'), Patch(fc=RED, label='충돌 (b는 정면 충돌)'), Patch(fc=GREY, label='만나지 않음')],
           loc='lower center', ncol=3, fontsize=15, frameon=False)
fig.tight_layout(rect=(0, 0.07, 1, 1))
fig.savefig(os.path.join(RES, 'doc2test_fig1.png'))

# ---- fig2 -------------------------------------------------------------------------------------
names = list(S['designs'])
fig, axes = plt.subplots(1, len(names), figsize=(16, 5.6), dpi=150)
for k, (ax, d) in enumerate(zip(axes, names)):
    cells(ax, d, True, labels=False)
    n, p = S['designs'][d]['nominal']['front_collisions'], S['designs'][d]['pessimistic']['front_collisions']
    ax.set_title('설계 %s: 정면 충돌 %d건 (나쁜 값이면 %d건)' % (d, n, p), fontsize=17, color=INK, weight='bold', loc='left', pad=10)
    if k == 0:
        ax.set_ylabel('보행자 속도 (m/s)', fontsize=17, color=INK)
fig.legend(handles=[Patch(fc=GREEN, label='정면 충돌 없음'), Patch(fc=RED, label='정면 충돌'),
                    Patch(fc=ORANGE, hatch='//', label='근거 없는 입력을 나쁘게 잡을 때만 충돌')],
           loc='lower center', ncol=3, fontsize=15, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(os.path.join(RES, 'doc2test_fig2.png'))
print('saved fig1, fig2')
