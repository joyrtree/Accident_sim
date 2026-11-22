#!/usr/bin/env python3
"""Bracket that holds front_panel.stl leaning back 15 deg (75 deg from the floor) -> hardware/front_bracket.stl

  python3 hardware/front_bracket.py [--h 0.4]

Print two, lying on the side (the 10 mm thickness is the print height), no supports. One goes behind each side
edge of the panel (its bolt holes are 70 mm apart sideways and 90 mm apart along the panel).

  panel -> bracket, lower hole : M3 x 12 screwed straight into the 2.8 mm pilot hole (no nut)
  panel -> bracket, upper hole : M3 x 16 through the 3.4 mm hole, nut inside the frame
  bracket -> floor plate       : two M3 holes 26 mm apart, nut inside the frame

Units mm. u = back along the floor, w = up, z = thickness.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_panel as fp  # noqa: E402

LEAN = 15.0                       # panel leans back by this much
B = dict(run=60.0, top_u=55.0, slope=112.0, wall=8.0, thick=10.0,
         seat=6.0,                # the panel's bottom edge rests this far up the slope, on a small lip
         panel_holes=(5.0, 95.0), # hole positions along the panel, from its bottom edge
         floor_holes=(22.0, 48.0))


def build(h):
    b = B
    mx = lambda *a: np.maximum.reduce(np.broadcast_arrays(*a))
    mn = lambda *a: np.minimum.reduce(np.broadcast_arrays(*a))
    a = np.radians(90.0 - LEAN)
    e = np.array([np.cos(a), np.sin(a)])                    # up along the panel's back face
    top_w = b['slope'] * e[1]
    u = np.arange(-8, b['run'] + 4 + h / 2, h, dtype=np.float32)[:, None, None]
    w = np.arange(-3, top_w + 4 + h / 2, h, dtype=np.float32)[None, :, None]
    z = np.arange(-2, b['thick'] + 2 + h / 2, h, dtype=np.float32)[None, None, :]
    front = -e[1] * u + e[0] * w                            # distance in front of the slope (positive = panel side)
    along = e[0] * u + e[1] * w                             # distance up the slope
    d = np.array([b['top_u'] - b['run'], top_w])
    d /= np.linalg.norm(d)
    back = d[1] * (u - b['run']) - d[0] * w
    poly = mx(-w, front, w - top_w, back)
    frame = mn(mx(poly, -(poly + b['wall'])),
               mx(-w, front - 4.0, -front - 1.0, along - (b['seat'] - 0.4)))     # lip under the panel's bottom edge
    solid = mx(frame, -z, z - b['thick'])
    zc = b['thick'] / 2
    cuts = []
    for s, r, depth in ((b['seat'] + b['panel_holes'][0], 1.4, 10.0), (b['seat'] + b['panel_holes'][1], 1.7, 9.0)):
        cuts.append(mx(np.sqrt((along - s) ** 2 + (z - zc) ** 2) - r, front - 1.0, -front - depth))
    for u0 in b['floor_holes']:
        cuts.append(mx(np.sqrt((u - u0) ** 2 + (z - zc) ** 2) - 1.7, w - b['wall'] - 1.0))
    f = mx(solid, -mn(*cuts)).astype(np.float32)
    v, faces, _, _ = fp.measure.marching_cubes(f, 0.0, spacing=(h, h, h))
    v = (v + np.array([u.ravel()[0], w.ravel()[0], z.ravel()[0]], dtype=np.float32)).astype(np.float32)
    if fp.signed_volume(v, faces) < 0:
        faces = faces[:, ::-1]
    return v, faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--h', type=float, default=0.4)
    a = ap.parse_args()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'front_bracket.stl')
    v, f = build(a.h)
    fp.write_stl(out, v, f)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    print(f'{out}: {len(f)} triangles, {os.path.getsize(out) / 1e6:.1f} MB')
    print('size [mm]:', np.round(v.max(0) - v.min(0), 1), ' volume [cm3]:', round(fp.signed_volume(v, f) / 1000, 1),
          ' watertight:', bool((counts == 2).all()))


if __name__ == '__main__':
    main()
