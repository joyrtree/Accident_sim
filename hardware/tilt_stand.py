#!/usr/bin/env python3
"""Three angle-adjustable stands for the printed front panel (front_panel.stl, 80 x 100 x 3, M3 holes 70 x 90 apart).

  python3 hardware/tilt_stand.py [--h 0.4]     -> hardware/stand/*.stl and hardware/stand/preview.png

All three share one arm (stand_arm.stl) that bolts behind each side edge of the panel and swings on an M3 pivot bolt.
They differ in how the angle is locked:

  A  pin holes   base_A_pin.stl    pin through one of 5 holes: lean 0-40 deg in 10 deg steps, 5/15/25 with arm hole B
  B  arc slot    base_B_slot.stl   bolt in a curved slot: any lean from 0 to 40 deg, tightened with a nut
  C  kickstand   base_C_rail.stl + strut_C.stl   strut drops into one of 5 notches: about 0/10/20/30/40 deg, no tools

Print two of every part; mirror one base in the slicer (left / right). Everything prints flat without supports:
arm with its bosses facing up, bases with the big flat side down (the foot stands up as a wall), strut with its boss up.

Side-view coordinates: u = back along the floor, w = up. Arm coordinates: s = up along the panel from its bottom edge,
d = distance behind the panel's back face. Lean = how far the panel tips back from vertical.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_panel as fp  # noqa: E402

D = np.pi / 180
PIV = (12.0, 22.0)        # pivot on the arm (s, d)
R = 40.0                  # pivot to locking hole
PW = 20.0                 # pivot height above the floor
ARM_T, BOSS, BASE_T, FOOT_T, FOOT_W = 8.0, 2.0, 5.0, 4.0, 18.0
HOLE_A = (PIV[0] + R, PIV[1])                                           # locking hole A on the arm
HOLE_B = (PIV[0] + R * np.cos(15 * D), PIV[1] - R * np.sin(15 * D))     # hole B, 15 deg away -> the in-between angles
STRUT_L, NOTCH_W = 48.0, 22.0
LEANS = (0, 10, 20, 30, 40)

mx = lambda *a: np.maximum.reduce(np.broadcast_arrays(*a))
mn = lambda *a: np.minimum.reduce(np.broadcast_arrays(*a))


def grid(lo, hi, h):
    ax = [np.arange(lo[i], hi[i] + h / 2, h, dtype=np.float32) for i in range(3)]
    return ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :]


def mesh(f, h, lo):
    v, faces, _, _ = fp.measure.marching_cubes(np.array(f, dtype=np.float32), 0.0, spacing=(h, h, h))
    v = (v + np.array(lo, dtype=np.float32)).astype(np.float32)
    if fp.signed_volume(v, faces) < 0:
        faces = faces[:, ::-1]
    return v, faces


def box2(a, b, a0, a1, b0, b1):
    return mx(a0 - a, a - a1, b0 - b, b - b1)


def disc(a, b, c, r):
    return np.sqrt((a - c[0]) ** 2 + (b - c[1]) ** 2) - r


def lock_point(lean):
    """Where arm hole A sits in the side view at this lean."""
    return (R * np.sin(lean * D), PW + R * np.cos(lean * D))


def notch_u(lean):
    a = lock_point(lean)
    return a[0] + np.sqrt(STRUT_L ** 2 - (a[1] - NOTCH_W) ** 2)


def arm(h):
    lo, hi = (-3, -3, -2), (103, 36, ARM_T + BOSS + 2)
    s, d, x = grid(lo, hi, h)
    prof = mn(box2(s, d, 0, 100, 0, 12), box2(s, d, 2, 24, 0, 31), box2(s, d, 42, 62, 0, 30))
    solid = mx(prof, -x, x - ARM_T)
    bosses = mx(mn(disc(s, d, PIV, 6), disc(s, d, HOLE_A, 6), disc(s, d, HOLE_B, 6)), -x, x - ARM_T - BOSS)
    cuts = mn(disc(s, d, PIV, 1.7), disc(s, d, HOLE_A, 1.7), disc(s, d, HOLE_B, 1.7),
              *[mx(np.sqrt((s - sp) ** 2 + (x - ARM_T / 2) ** 2) - 1.4, d - 10.0) for sp in (5.0, 95.0)])
    return mesh(mx(mn(solid, bosses), -cuts), h, lo)


def _foot(u, w, x, u0, u1, holes):
    foot = mx(box2(u, w, u0, u1, 0, FOOT_T), -x, x - FOOT_W)
    cut = mn(*[mx(np.sqrt((u - uh) ** 2 + (x - 12.0) ** 2) - 1.7, w - FOOT_T - 1) for uh in holes])
    return foot, cut


def _sector(u, w, rmax, a0, a1):
    pu, pw = u, w - PW
    return mx(np.sqrt(pu ** 2 + pw ** 2) - rmax, -(pu * np.cos(a0 * D) - pw * np.sin(a0 * D)),
              pu * np.cos(a1 * D) - pw * np.sin(a1 * D))


def base_sector(h, kind):
    lo, hi = (-11, -3, -2), (50, 71, FOOT_W + 2)
    u, w, x = grid(lo, hi, h)
    prof = mn(box2(u, w, -8, 47, 0, PW), _sector(u, w, 47, -10, 50), disc(u, w, (0, PW), 8))
    foot, foot_cut = _foot(u, w, x, -8, 47, (4.0, 38.0))
    solid = mn(mx(prof, -x, x - BASE_T), foot)
    cuts = [disc(u, w, (0, PW), 1.7), foot_cut]
    if kind == 'pin':
        cuts += [disc(u, w, lock_point(a), 1.7) for a in LEANS]
    else:
        r = np.sqrt(u ** 2 + (w - PW) ** 2)
        cuts.append(mx(np.abs(r - R) - 1.7, _sector(u, w, 99, LEANS[0], LEANS[-1])))
        cuts += [disc(u, w, lock_point(a), 1.7) for a in (LEANS[0], LEANS[-1])]
        cuts += [disc(u, w, (47 * np.sin(a * D), PW + 47 * np.cos(a * D)), 1.1) for a in LEANS]   # tick notches
    return mesh(mx(solid, -mn(*cuts)), h, lo)


def base_rail(h):
    lo, hi = (-11, -3, -2), (75, 30, FOOT_W + 2)
    u, w, x = grid(lo, hi, h)
    prof = box2(u, w, -8, 72, 0, 26)
    foot, foot_cut = _foot(u, w, x, -8, 72, (10.0, 62.0))
    solid = mn(mx(prof, -x, x - BASE_T), foot)
    cuts = [disc(u, w, (0, PW), 1.7), foot_cut]
    for a in LEANS:
        un = notch_u(a)
        cuts.append(mx(mn(disc(u, w, (un, NOTCH_W), 1.8), mx(np.abs(u - un) - 1.8, NOTCH_W - w)), x - BASE_T - 1))
    return mesh(mx(solid, -mn(*cuts)), h, lo)


def strut(h):
    gap = 5.5                                           # boss fills the plane the base sits in
    lo, hi = (-8, -8, -2), (STRUT_L + 8, 8, BASE_T + gap + 2)
    a, c, x = grid(lo, hi, h)
    t = np.clip(a, 0, STRUT_L)
    cap = np.sqrt((a - t) ** 2 + c ** 2) - 5.0
    solid = mn(mx(cap, -x, x - BASE_T), mx(disc(a, c, (0, 0), 5.0), -x, x - BASE_T - gap))
    cuts = mn(disc(a, c, (0, 0), 1.7), disc(a, c, (STRUT_L, 0), 1.7))
    return mesh(mx(solid, -cuts), h, lo)


PARTS = {'stand_arm': arm, 'base_A_pin': lambda h: base_sector(h, 'pin'), 'base_B_slot': lambda h: base_sector(h, 'slot'),
         'base_C_rail': base_rail, 'strut_C': strut}


def preview(path, lean=20):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    h = 0.8
    pv, pf = fp.build(h)
    m = {k: f(h) for k, f in PARTS.items()}
    t = lean * D
    X0 = 31.0

    def from_arm(s, d, x):
        rs, rd = s - PIV[0], d - PIV[1]
        return np.c_[x, rs * np.sin(t) + rd * np.cos(t), PW + rs * np.cos(t) - rd * np.sin(t)]

    panel = from_arm(pv[:, 1], -pv[:, 2], pv[:, 0])
    armw = from_arm(m['stand_arm'][0][:, 0], m['stand_arm'][0][:, 1], X0 + m['stand_arm'][0][:, 2])
    xb = X0 + ARM_T + BOSS

    def base(v):
        return np.c_[xb + v[:, 2], v[:, 0], v[:, 1]]

    top, bot = lock_point(lean), (notch_u(lean), NOTCH_W)
    ang = np.arctan2(bot[1] - top[1], bot[0] - top[0])
    sv = m['strut_C'][0]
    strutw = np.c_[xb + BASE_T + 0.5 + BASE_T - sv[:, 2], top[0] + sv[:, 0] * np.cos(ang) - sv[:, 1] * np.sin(ang),
                   top[1] + sv[:, 0] * np.sin(ang) + sv[:, 1] * np.cos(ang)]
    mir = lambda v: v * np.array([-1, 1, 1])
    orange, teal, grey, red = (0.93, 0.55, 0.20), (0.18, 0.60, 0.65), (0.50, 0.58, 0.66), (0.80, 0.25, 0.28)
    designs = [
        ('A  pin holes', [(base(m['base_A_pin'][0]), m['base_A_pin'][1], grey)]),
        ('B  arc slot', [(base(m['base_B_slot'][0]), m['base_B_slot'][1], grey)]),
        ('C  kickstand', [(base(m['base_C_rail'][0]), m['base_C_rail'][1], grey), (strutw, m['strut_C'][1], red)]),
    ]
    fig = plt.figure(figsize=(17, 11))
    for col, (name, extra) in enumerate(designs):
        parts = [(panel, pf, orange), (armw, m['stand_arm'][1], teal), (mir(armw), m['stand_arm'][1], teal)]
        for v, f, c in extra:
            parts += [(v, f, c), (mir(v), f, c)]
        for row, (el, az) in enumerate([(16, -35), (1, 0)]):
            ax = fig.add_subplot(2, 3, row * 3 + col + 1, projection='3d')
            L = np.array([np.cos(el * D) * np.cos((az - 25) * D), np.cos(el * D) * np.sin((az - 25) * D), np.sin(el * D) + 0.5])
            L /= np.linalg.norm(L)
            for v, f, c in parts:
                tri = v[f]
                n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
                sh = 0.35 + 0.65 * np.clip(np.abs(n @ L), 0, 1)
                ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[c[0] * sh, c[1] * sh, c[2] * sh, np.ones(len(sh))],
                                                     edgecolors='none'))
            ax.set_xlim(-62, 62); ax.set_ylim(-45, 79); ax.set_zlim(0, 124)
            ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_axis_off()
            ax.set_title(f'{name}  (lean {lean} deg)' if row == 0 else 'side, front is left')
    plt.tight_layout()
    plt.savefig(path, dpi=100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--h', type=float, default=0.4)
    a = ap.parse_args()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stand')
    os.makedirs(out, exist_ok=True)
    for name, f in PARTS.items():
        v, faces = f(a.h)
        p = os.path.join(out, name + '.stl')
        fp.write_stl(p, v, faces)
        e = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        _, cnt = np.unique(e, axis=0, return_counts=True)
        print(f'{name}: size {np.round(v.max(0) - v.min(0), 1)} mm, {fp.signed_volume(v, faces) / 1000:.1f} cm3, '
              f'{len(faces)} tris, {os.path.getsize(p) / 1e6:.1f} MB, watertight {bool((cnt == 2).all())}')
    print('notch positions behind the pivot [mm]:', [round(float(notch_u(x)), 1) for x in LEANS])
    preview(os.path.join(out, 'preview.png'))


if __name__ == '__main__':
    main()
