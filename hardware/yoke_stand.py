#!/usr/bin/env python3
"""U-yoke stand for the printed front panel -> hardware/yoke/yoke_base.stl, yoke_arm.stl, preview.png

  python3 hardware/yoke_stand.py [--h 0.4]

The pattern used for floodlights, monitors and pan-tilt camera heads: a one-piece U cradle, the load swings between
its two cheeks on a pivot at mid height, and a bolt in a curved slot locks the angle.

  yoke_base.stl  print 1, floor plate on the bed, cheeks standing up, no supports
  yoke_arm.stl   print 2, flat with the round bosses facing up. One bolts behind each side edge of the panel.

Bolts (all M3): panel -> arm 4 x M3x12 screwed into the 2.8 mm pilot holes; pivot 2 x M3x20 + nut;
lock 2 x M3x20 + wing nut or nut; base -> floor plate 4 x M3.

Side view: u = back, w = up. Arm: s = up along the panel from its bottom edge, d = behind the panel's back face.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_panel as fp  # noqa: E402
from tilt_stand import grid, mesh, mx, mn, D  # noqa: E402

PIV = (50.0, 9.0)          # pivot on the arm: mid height of the panel, 9 mm behind it
LOCK = (75.0, 9.0)         # locking bolt on the arm, 25 mm above the pivot
RL = LOCK[0] - PIV[0]
PW = 58.0                  # pivot height above the floor plate's underside
ARM_T, BOSS, ARM_D = 8.0, 2.0, 18.0
X_IN, CHEEK_T, FLOOR_T = 41.0, 5.0, 4.0
U0, U1 = -16.0, 26.0
LEAN0, LEAN1 = -10.0, 40.0
R_TOP = 33.0


def rbox(a, b, a0, a1, b0, b1, r):
    """Rounded rectangle, true distance (so corners come out round)."""
    qa = np.abs(a - (a0 + a1) / 2) - (a1 - a0) / 2 + r
    qb = np.abs(b - (b0 + b1) / 2) - (b1 - b0) / 2 + r
    return np.sqrt(np.maximum(qa, 0) ** 2 + np.maximum(qb, 0) ** 2) + np.minimum(np.maximum(qa, qb), 0) - r


def disc(a, b, c, r):
    return np.sqrt((a - c[0]) ** 2 + (b - c[1]) ** 2) - r


def smin(a, b, k):
    hh = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * hh - k * hh * (1 - hh)


def arm(h):
    lo, hi = (-3, -3, -2), (103, ARM_D + 3, ARM_T + BOSS + 2)
    s, d, x = grid(lo, hi, h)
    solid = mx(rbox(s, d, 0, 100, 0, ARM_D, 3.0), -x, x - ARM_T)
    bosses = mx(mn(disc(s, d, PIV, 6.5), disc(s, d, LOCK, 6.5)), -x, x - ARM_T - BOSS)
    cuts = mn(disc(s, d, PIV, 1.7), disc(s, d, LOCK, 1.7),
              *[mx(np.sqrt((s - sp) ** 2 + (x - ARM_T / 2) ** 2) - 1.4, d - 10.0) for sp in (5.0, 95.0)])
    return mesh(mx(mn(solid, bosses), -cuts), h, lo)


def base(h):
    xo = X_IN + CHEEK_T
    lo, hi = (U0 - 3, -3, -xo - 3), (U1 + 3, PW + R_TOP + 3, xo + 3)
    u, w, x = grid(lo, hi, h)
    ax = np.abs(x)
    r = np.sqrt(u ** 2 + (w - PW) ** 2)
    tomb = mx(rbox(u, w, U0, U1, -10, PW + 2 * R_TOP, 3.0), mn(w - PW, r - R_TOP))    # straight sides, round top
    cheeks = mx(tomb, -w, X_IN - ax, ax - xo)
    floor = mx(rbox(u, x, U0, U1, -xo, xo, 3.0), -w, w - FLOOR_T)
    solid = smin(cheeks, floor, 4.0)
    ang = np.arctan2(u, w - PW) / D                                # 0 = straight up, positive = back
    slot = mx(np.abs(r - RL) - 1.7, LEAN0 - ang, ang - LEAN1)
    ends = mn(*[disc(u, w, (RL * np.sin(a * D), PW + RL * np.cos(a * D)), 1.7) for a in (LEAN0, LEAN1)])
    ticks = mn(*[disc(u, w, (R_TOP * np.sin(a * D), PW + R_TOP * np.cos(a * D)), 1.0) for a in range(0, 41, 10)])
    side_cuts = mx(mn(disc(u, w, (0, PW), 1.7), slot, ends, ticks), X_IN - 1 - ax)
    window = mx(rbox(u, x, U0 + 8, U1 - 8, -28, 28, 4.0), w - FLOOR_T - 1)
    holes = mx(mn(*[np.sqrt((u - uh) ** 2 + (ax - 35.0) ** 2) - 1.7 for uh in (U0 + 5, U1 - 4)]), w - FLOOR_T - 1)
    return mesh(mx(solid, -mn(side_cuts, window, holes)), h, lo)


PARTS = {'yoke_base': base, 'yoke_arm': arm}


def preview(path, lean=15):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    h = 0.6
    pv, pf = fp.build(h)
    av, af = arm(h)
    bv, bf = base(h)
    t = lean * D

    def from_arm(s, d, x):
        rs, rd = s - PIV[0], d - PIV[1]
        return np.c_[x, rs * np.sin(t) + rd * np.cos(t), PW + rs * np.cos(t) - rd * np.sin(t)]

    armw = from_arm(av[:, 0], av[:, 1], X_IN - BOSS - ARM_T + av[:, 2])
    parts = [(from_arm(pv[:, 1], -pv[:, 2], pv[:, 0]), pf, (0.93, 0.55, 0.20)),
             (armw, af, (0.18, 0.55, 0.60)), (armw * np.array([-1, 1, 1]), af, (0.18, 0.55, 0.60)),
             (np.c_[bv[:, 2], bv[:, 0], bv[:, 1]], bf, (0.36, 0.40, 0.46))]
    fig = plt.figure(figsize=(18, 7.5))
    for i, (el, az, ttl) in enumerate([(14, -58, 'front'), (2, 0, 'side (front is left)'), (16, 52, 'back')]):
        ax = fig.add_subplot(1, 3, i + 1, projection='3d')
        L = np.array([np.cos(el * D) * np.cos((az - 30) * D), np.cos(el * D) * np.sin((az - 30) * D), np.sin(el * D) + 0.6])
        L /= np.linalg.norm(L)
        for v, f, c in parts:
            tri = v[f]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            sh = 0.30 + 0.70 * np.clip(np.abs(n @ L), 0, 1)
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[c[0] * sh, c[1] * sh, c[2] * sh, np.ones(len(sh))],
                                                 edgecolors='none'))
        ax.set_xlim(-58, 58); ax.set_ylim(-63, 53); ax.set_zlim(0, 116)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_axis_off(); ax.set_title(f'{ttl}, lean {lean} deg')
    plt.tight_layout()
    plt.savefig(path, dpi=100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--h', type=float, default=0.4)
    a = ap.parse_args()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'yoke')
    os.makedirs(out, exist_ok=True)
    for name, f in PARTS.items():
        v, faces = f(a.h)
        p = os.path.join(out, name + '.stl')
        fp.write_stl(p, v, faces)
        e = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        _, cnt = np.unique(e, axis=0, return_counts=True)
        print(f'{name}: size {np.round(v.max(0) - v.min(0), 1)} mm, {fp.signed_volume(v, faces) / 1000:.1f} cm3, '
              f'{len(faces)} tris, {os.path.getsize(p) / 1e6:.1f} MB, watertight {bool((cnt == 2).all())}')
    # lowest point of the swinging parts over the whole range, must stay above the floor plate
    lows = []
    for lean in np.arange(LEAN0, LEAN1 + 0.1, 1.0):
        t = lean * D
        pts = [(s - PIV[0], d - PIV[1]) for s in (0.0, 100.0) for d in (-3.0, ARM_D)]
        lows.append(min(PW + rs * np.cos(t) - rd * np.sin(t) for rs, rd in pts))
    print(f'lowest swinging point over {LEAN0:.0f}..{LEAN1:.0f} deg: {min(lows):.1f} mm (floor plate top is {FLOOR_T} mm)')
    preview(os.path.join(out, 'preview.png'))


if __name__ == '__main__':
    main()
