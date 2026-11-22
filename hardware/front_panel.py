#!/usr/bin/env python3
"""Front sensor panel (fixed angles) -> hardware/front_panel.stl

  python3 hardware/front_panel.py [--h 0.4]

One printed part. Print it lying on its back (flat face on the bed), no supports.
Top to bottom when mounted: radar (LD2410C, 10 deg up), camera (YR-030: 25 x 24 mm board with two IR lamp boards, 73.59 mm wide in total, 15 deg up),
ultrasonic (HC-SR04, 0 deg). Units mm. x = width, y = up on the robot, z = forward.

The shape is built as a signed distance field and meshed with marching cubes, so edges carry a small
chamfer of about the grid size h.
"""
import argparse
import os
import struct

import numpy as np
from skimage import measure

P = dict(
    W=80.0, H=100.0, T=3.0,            # plate
    bolt_d=3.4, bolt_x=35.0, bolt_y=5.0,  # four M3 holes, 5 mm from the edges
    # radar: LD2410C 22 x 16 mm (measured by the team: 21.91 x 15.93)
    rad_tilt=10.0, rad_y=84.0, rad_pad_w=28.0, rad_pad_h=22.0, rad_base=12.5,   # tall pad: the radar face sits in front of the camera lens and IR lamps so they stay out of its +-60 deg beam
   
    rad_pocket=(22.7, 16.7, 1.4), rad_relief=(19.4, 13.4, 3.4),
    # camera: the four M2 screws that join the IR lamp boards to the camera board (21 mm apart, two rows)
    # are swapped for M2 x 10-12 screws that bite into the slots of the two rails
    cam_tilt=15.0, cam_top=68.0, cam_rail_len=18.0, cam_rail_w=6.0, cam_pitch=21.0, cam_base=3.0,
    cam_slot_w=1.8, cam_slot=(1.0, 17.0), cam_slot_depth=7.0,
    ffc=(18.0, 4.0, 35.0),            # ribbon cable slot: width, height, centre y
    # ultrasonic: HC-SR04, cans 16 mm, 26 mm apart
    us_y=16.0, us_d=16.6, us_pitch=26.0, us_window=(13.0, 18.0),
)


def build(h):
    p = P
    x = np.arange(-p['W'] / 2 - 2, p['W'] / 2 + 2 + h / 2, h, dtype=np.float32)[:, None, None]
    y = np.arange(-2, p['H'] + 2 + h / 2, h, dtype=np.float32)[None, :, None]
    z = np.arange(-2, 24 + h / 2, h, dtype=np.float32)[None, None, :]
    ax = np.abs(x)
    mx = lambda *a: np.maximum.reduce(np.broadcast_arrays(*a))
    mn = lambda *a: np.minimum.reduce(np.broadcast_arrays(*a))

    plate = mx(ax - p['W'] / 2, -y, y - p['H'], -z, z - p['T'])

    # radar wedge: thick at the bottom so the face looks up by rad_tilt
    tr = np.radians(p['rad_tilt'])
    y1 = p['rad_y'] + p['rad_pad_h'] / 2
    y0 = p['rad_y'] - p['rad_pad_h'] / 2
    zr = p['T'] + p['rad_base'] + (y1 - y) * np.tan(tr)
    radar = mx(ax - p['rad_pad_w'] / 2, y0 - y, y - y1, -z, (z - zr) * np.cos(tr))
    rc_z = p['T'] + p['rad_base'] + (y1 - p['rad_y']) * np.tan(tr)       # face centre
    dv = (y - p['rad_y']) * np.cos(tr) - (z - rc_z) * np.sin(tr)
    dn = (y - p['rad_y']) * np.sin(tr) + (z - rc_z) * np.cos(tr)
    pw, ph, pd = p['rad_pocket']
    rw, rh, rd = p['rad_relief']
    cut_radar = mn(
        mx(ax - pw / 2, np.abs(dv) - ph / 2, -pd - dn),                      # board pocket
        mx(ax - rw / 2, np.abs(dv) - rh / 2, -rd - dn),                      # room for parts on the back
        mx(np.sqrt((ax - pw / 2 + 0.3) ** 2 + (np.abs(dv) - ph / 2 + 0.3) ** 2) - 1.0, -pd - dn),  # corner relief so square board corners do not bind
        mx(np.abs(x + 13.0) - 2.5, np.abs(dv) - 7.0, -rd - dn),              # wires / plugs leaving sideways
        mx(np.abs(x + 9.9) - 3.0, np.abs(y - p['rad_y']) - 8.0),             # pins / plugs through to the back
    )

    # camera rails: two wedges under the upper part of the board
    tc = np.radians(p['cam_tilt'])
    yt = p['cam_top']
    zc = p['T'] + p['cam_base'] + (yt - y) * np.tan(tc)
    rails = mx(np.abs(ax - p['cam_pitch'] / 2) - p['cam_rail_w'] / 2, (yt - p['cam_rail_len']) - y, y - yt, -z,
               (z - zc) * np.cos(tc))
    zt = p['T'] + p['cam_base']
    s = -(y - yt) * np.cos(tc) + (z - zt) * np.sin(tc)                       # distance down the face from its top edge
    cn = (y - yt) * np.sin(tc) + (z - zt) * np.cos(tc)
    s0, s1 = p['cam_slot']
    cut_cam = mx(np.abs(ax - p['cam_pitch'] / 2) - p['cam_slot_w'] / 2, np.abs(s - (s0 + s1) / 2) - (s1 - s0) / 2,
                 -p['cam_slot_depth'] - cn)
    fw, fh, fy = p['ffc']
    cut_ffc = mx(ax - fw / 2, np.abs(y - fy) - fh / 2)

    # ultrasonic: two can holes and an opening between them for the crystal
    cut_us = mn(np.sqrt((ax - p['us_pitch'] / 2) ** 2 + (y - p['us_y']) ** 2) - p['us_d'] / 2,
                mx(ax - p['us_window'][0] / 2, np.abs(y - p['us_y']) - p['us_window'][1] / 2))

    bolts = mn(np.sqrt((ax - p['bolt_x']) ** 2 + (y - p['bolt_y']) ** 2),
               np.sqrt((ax - p['bolt_x']) ** 2 + (y - (p['H'] - p['bolt_y'])) ** 2)) - p['bolt_d'] / 2

    solid = mn(plate, radar, rails)
    cuts = mn(cut_radar, cut_cam, cut_ffc, cut_us, bolts)
    f = mx(solid, -cuts).astype(np.float32)
    v, faces, _, _ = measure.marching_cubes(f, 0.0, spacing=(h, h, h))
    v += np.array([x.ravel()[0], y.ravel()[0], z.ravel()[0]], dtype=np.float32)
    return v.astype(np.float32), faces


def signed_volume(v, f):
    a, b, c = v[f[:, 0]].astype(np.float64), v[f[:, 1]].astype(np.float64), v[f[:, 2]].astype(np.float64)
    return float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6.0)


def write_stl(path, v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(f), dtype=[('n', '<f4', 3), ('a', '<f4', 3), ('b', '<f4', 3), ('c', '<f4', 3), ('attr', '<u2')])
    rec['n'], rec['a'], rec['b'], rec['c'] = n, a, b, c
    with open(path, 'wb') as fh:
        fh.write(b'front sensor panel, mm'.ljust(80, b' '))
        fh.write(struct.pack('<I', len(f)))
        fh.write(rec.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--h', type=float, default=0.4, help='grid size [mm]')
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'front_panel.stl'))
    a = ap.parse_args()
    v, f = build(a.h)
    if signed_volume(v, f) < 0:
        f = f[:, ::-1]
    write_stl(a.out, v, f)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    print(f'{a.out}: {len(f)} triangles, {os.path.getsize(a.out) / 1e6:.1f} MB')
    print('size [mm]:', np.round(v.max(0) - v.min(0), 2), ' volume [cm3]:', round(signed_volume(v, f) / 1000, 2))
    print('watertight:', bool((counts == 2).all()))


if __name__ == '__main__':
    main()
