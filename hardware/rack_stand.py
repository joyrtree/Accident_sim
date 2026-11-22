#!/usr/bin/env python3
"""Top-hinged stand with a notched rack at the bottom -> hardware/rack/rack_base.stl, rack_arm.stl, preview.png

  python3 hardware/rack_stand.py [--h 0.4]

For the printed front panel (80 x 100 x 3, M3 holes 70 x 90 apart). The panel hangs from a pivot at the top.
A cross pin near its bottom edge sits in one of seven notches; which notch decides the angle (0 to 30 deg in 5 deg
steps, panel looking further up as the pin moves forward). The pivot hole is a short vertical slot: lift the panel
7 mm, swing it, lower it into another notch. Tighten the pin's nut to lock it for driving.

  rack_base.stl  print 1, floor plate on the bed, no supports
  rack_arm.stl   print 2, flat, round bosses facing up; one bolts behind each side edge of the panel

Bolts (all M3): panel -> arm 4 x M3x12 into the 2.8 mm pilot holes; pivot 2 x M3x20 + nut (snug, not tight);
pin 2 x M3x20 + washer + nut; base -> floor plate 4 x M3.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_panel as fp  # noqa: E402
from tilt_stand import grid, mesh, mx, mn, D  # noqa: E402
from yoke_stand import rbox, disc, smin  # noqa: E402

PIV, PIN = (90.0, 9.0), (10.0, 9.0)     # on the arm (s up the panel, d behind it)
L = PIV[0] - PIN[0]                      # pivot to pin
TOP = 98.0                               # pivot height above the underside of the base
LIFT = 7.0
LEANS = (0, 5, 10, 15, 20, 25, 30)
TOOTH = 3.5                              # how far the rack stands above the pin centre
ARM_T, BOSS, ARM_D = 8.0, 2.0, 18.0
X_IN, CHEEK_T, FLOOR_T = 41.0, 5.0, 4.0
U0, U1 = -52.0, 14.0


def pin_at(lean):
    return (-L * np.sin(lean * D), TOP - L * np.cos(lean * D))


def arm(h):
    lo, hi = (-3, -3, -2), (103, ARM_D + 3, ARM_T + BOSS + 2)
    s, d, x = grid(lo, hi, h)
    solid = mx(rbox(s, d, 0, 100, 0, ARM_D, 3.0), -x, x - ARM_T)
    bosses = mx(mn(disc(s, d, PIV, 6.5), disc(s, d, PIN, 6.5)), -x, x - ARM_T - BOSS)
    cuts = mn(disc(s, d, PIV, 1.7), disc(s, d, PIN, 1.7),
              *[mx(np.sqrt((s - sp) ** 2 + (x - ARM_T / 2) ** 2) - 1.4, d - 10.0) for sp in (5.0, 95.0)])
    return mesh(mx(mn(solid, bosses), -cuts), h, lo)


def base(h):
    xo = X_IN + CHEEK_T
    lo, hi = (U0 - 3, -3, -xo - 3), (U1 + 3, TOP + LIFT + 12, xo + 3)
    u, w, x = grid(lo, hi, h)
    ax = np.abs(x)
    r = np.sqrt(u ** 2 + (w - TOP) ** 2)
    post = rbox(u, w, -9, U1, -10, TOP + LIFT + 9, 5.0)
    rack = mx(rbox(u, w, U0, U1, -10, 42, 3.0), (L - TOOTH) - r)       # top surface follows the pin's arc
    cheeks = mx(smin(post, rack, 5.0), -w, X_IN - ax, ax - xo)
    floor = mx(rbox(u, x, U0, U1, -xo, xo, 3.0), -w, w - FLOOR_T)
    solid = smin(cheeks, floor, 4.0)
    notches = []
    for a in LEANS:
        pu, pw = pin_at(a)
        notches.append(mn(disc(u, w, (pu, pw), 1.75), mx(np.abs(u - pu) - 1.75, pw - w, w - pw - TOOTH - 2)))
    # the space the lifted pin sweeps through; it has to stay open where the post would otherwise fill it
    notches.append(mx(r - (L - TOOTH), (L - TOOTH - LIFT - 2.5) - r, u - 1.75, w - TOP))
    slot = mn(disc(u, w, (0, TOP), 1.7), disc(u, w, (0, TOP + LIFT), 1.7), mx(np.abs(u) - 1.7, TOP - w, w - TOP - LIFT))
    side_cuts = mx(mn(slot, *notches), X_IN - 1 - ax)
    window = mx(rbox(u, x, U0 + 8, U1 - 8, -28, 28, 4.0), w - FLOOR_T - 1)
    holes = mx(mn(*[np.sqrt((u - uh) ** 2 + (ax - 35.0) ** 2) - 1.7 for uh in (U0 + 5, U1 - 5)]), w - FLOOR_T - 1)
    return mesh(mx(solid, -mn(side_cuts, window, holes)), h, lo)


PARTS = {'rack_base': base, 'rack_arm': arm}


def preview(path, leans=(0, 15, 30)):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    h = 0.6
    pv, pf = fp.build(h)
    av, af = arm(h)
    bv, bf = base(h)
    basew = np.c_[bv[:, 2], bv[:, 0], bv[:, 1]]

    def scene(lean):
        t = lean * D

        def from_arm(s, d, x):
            rs, rd = s - PIV[0], d - PIV[1]
            return np.c_[x, rs * np.sin(t) + rd * np.cos(t), TOP + rs * np.cos(t) - rd * np.sin(t)]

        armw = from_arm(av[:, 0], av[:, 1], X_IN - BOSS - ARM_T + av[:, 2])
        return [(from_arm(pv[:, 1], -pv[:, 2], pv[:, 0]), pf, (0.93, 0.55, 0.20)),
                (armw, af, (0.18, 0.55, 0.60)), (armw * np.array([-1, 1, 1]), af, (0.18, 0.55, 0.60)),
                (basew, bf, (0.36, 0.40, 0.46))]

    views = [(leans[1], 14, -58, f'front, {leans[1]} deg'), (leans[1], 16, 128, f'back, {leans[1]} deg')] + \
            [(a, 2, 0, f'side, {a} deg (front is left)') for a in leans]
    fig = plt.figure(figsize=(20, 5.6))
    for i, (lean, el, az, ttl) in enumerate(views):
        ax = fig.add_subplot(1, len(views), i + 1, projection='3d')
        Lg = np.array([np.cos(el * D) * np.cos((az - 30) * D), np.cos(el * D) * np.sin((az - 30) * D), np.sin(el * D) + 0.6])
        Lg /= np.linalg.norm(Lg)
        for v, f, c in scene(lean):
            tri = v[f]
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            sh = 0.30 + 0.70 * np.clip(np.abs(n @ Lg), 0, 1)
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[c[0] * sh, c[1] * sh, c[2] * sh, np.ones(len(sh))],
                                                 edgecolors='none'))
        ax.set_xlim(-62, 62); ax.set_ylim(-86, 38); ax.set_zlim(0, 124)
        ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_axis_off(); ax.set_title(ttl)
    plt.tight_layout()
    plt.savefig(path, dpi=100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--h', type=float, default=0.4)
    a = ap.parse_args()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rack')
    os.makedirs(out, exist_ok=True)
    for name, f in PARTS.items():
        v, faces = f(a.h)
        p = os.path.join(out, name + '.stl')
        fp.write_stl(p, v, faces)
        e = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        _, cnt = np.unique(e, axis=0, return_counts=True)
        print(f'{name}: size {np.round(v.max(0) - v.min(0), 1)} mm, {fp.signed_volume(v, faces) / 1000:.1f} cm3, '
              f'{len(faces)} tris, {os.path.getsize(p) / 1e6:.1f} MB, watertight {bool((cnt == 2).all())}')
    print('notch (lean deg: mm in front of the pivot, mm above the base underside):',
          {a_: (round(float(-pin_at(a_)[0]), 1), round(float(pin_at(a_)[1]), 1)) for a_ in LEANS})
    low, fwd = [], []
    for lean in LEANS:
        t = lean * D
        pts = [(s - PIV[0], d - PIV[1]) for s in (0.0,) for d in (-3.0, ARM_D)]
        low.append(min(TOP + rs * np.cos(t) - rd * np.sin(t) for rs, rd in pts))
        fwd.append(min(rs * np.sin(t) + rd * np.cos(t) for rs, rd in pts))
    print(f'panel bottom: lowest {min(low):.1f} mm above the base underside (floor plate top {FLOOR_T}); '
          f'furthest forward {-min(fwd):.1f} mm in front of the pivot (base front edge at {-U0:.0f})')
    # clearance needed to hop a notch: lift * cos(lean) must exceed tooth + pin radius
    print('lift check:', all(LIFT * np.cos(a_ * D) > TOOTH + 1.5 for a_ in LEANS))
    preview(os.path.join(out, 'preview.png'))


if __name__ == '__main__':
    main()
