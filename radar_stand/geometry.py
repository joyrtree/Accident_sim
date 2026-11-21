#!/usr/bin/env python3
"""Geometry-only prediction for radar mounting height and tilt (no Gazebo, no occlusion, no RF).

  python3 radar_stand/geometry.py [--beta 30]

For a radar at height h, tilted up by theta, with vertical half beam beta, a person of height H standing
d metres in front is inside the beam if the beam's height band at d overlaps the person:

  band(d) = [h + d tan(theta - beta), h + d tan(theta + beta)]  overlaps  [0, H]

Because a standing person reaches the ground and h < H, the person is almost always "inside" the beam.
What changes with height and tilt is (1) how much of the body is inside the beam (a proxy for how
strong the echo is) and (2) from what distance the ground is inside the beam (clutter).
The ground enters the beam at d_ground = h / tan(beta - theta) when theta < beta.
Writes results/radar_geom_pred.csv. Compare with radar_stand/sweep.py (Gazebo) and the real stand test.
"""
import argparse
import csv
import math
import os

HEIGHTS = [0.15, 0.30, 0.50]
TILTS = [0, 10, 20, 30]
PEOPLE = [('adult', 1.7), ('child', 1.0)]
MAX_RANGE = 5.0
DISTS = [0.5, 1.0, 2.0, 3.0, 4.0]


def visible_range(h, theta, beta, H, step=0.01):
    """(nearest, farthest) distance where the person overlaps the beam, within MAX_RANGE."""
    lo_a, hi_a = math.radians(theta - beta), math.radians(theta + beta)
    ds = [i * step for i in range(1, int(MAX_RANGE / step) + 1)]
    seen = [d for d in ds if h + d * math.tan(lo_a) < H and h + d * math.tan(min(hi_a, math.radians(89.9))) > 0.0]
    return (min(seen), max(seen)) if seen else (None, None)


def body_in_beam(h, theta, beta, H, d):
    """Fraction of the person's height [0..1] inside the beam at distance d."""
    lo = h + d * math.tan(math.radians(theta - beta))
    hi = h + d * math.tan(math.radians(min(theta + beta, 89.9)))
    return max(0.0, min(hi, H) - max(lo, 0.0)) / H


def ground_distance(h, theta, beta):
    return h / math.tan(math.radians(beta - theta)) if theta < beta else float('inf')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--beta', type=float, default=30.0, help='vertical half beam [deg]; take it from the LD2410 datasheet')
    a = ap.parse_args()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results', 'radar_geom_pred.csv')
    rows = []
    for h in HEIGHTS:
        for t in TILTS:
            g = ground_distance(h, t, a.beta)
            for name, H in PEOPLE:
                row = {'height_m': h, 'tilt_up_deg': t, 'beta_deg': a.beta, 'person': name,
                       'ground_in_beam_from_m': 'never' if math.isinf(g) else round(g, 2)}
                for d in DISTS:
                    row['body_in_beam_%gm' % d] = round(body_in_beam(h, t, a.beta, H, d), 2)
                rows.append(row)
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print('saved', out)


if __name__ == '__main__':
    main()
