#!/usr/bin/env python3
"""One-time export of the test area from the team's Paldal parking-lot simulation
(s1_patrol_robot/autonomous_driving_simulation, built from the drone survey) into a small
JSON + PNG that sim2d/run_sim.py can use without Gazebo.

  python3 sim2d/extract_scene.py /path/to/s1_patrol_robot/autonomous_driving_simulation
"""
import json
import os
import re
import sys

import numpy as np
import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
X0, X1, Y0, Y1 = -62.0, -6.0, 40.0, 60.0          # crop around the middle east-west aisle [m]


def main(root):
    maps = os.path.join(root, 'patrol_ws/src/patrol_navigation/maps')
    meta = yaml.safe_load(open(os.path.join(maps, 'paldal_parking.yaml')))
    res, (ox, oy, _) = meta['resolution'], meta['origin']
    grid = np.array(Image.open(os.path.join(maps, meta['image'])))
    h = grid.shape[0]
    c0, c1 = int(round((X0 - ox) / res)), int(round((X1 - ox) / res))
    r0, r1 = h - int(round((Y1 - oy) / res)), h - int(round((Y0 - oy) / res))
    crop = grid[r0:r1, c0:c1]
    Image.fromarray(crop).save(os.path.join(HERE, 'paldal_static.png'))

    sdf = open(os.path.join(root, 'patrol_ws/src/patrol_gazebo/worlds/paldal_parking_night.sdf')).read()
    cars = []
    for name, body in re.findall(r'<model name="(pcar_\d+)">(.*?)</model>', sdf, re.S):
        pose = [float(v) for v in re.search(r'<pose>([^<]*)</pose>', body).group(1).split()]
        size = [float(v) for v in re.search(r'<collision name="hull">.*?<size>([^<]*)</size>', body, re.S)
                .group(1).split()]
        if X0 - 3 <= pose[0] <= X1 + 3 and Y0 - 3 <= pose[1] <= Y1 + 3:
            cars.append({'name': name, 'x': pose[0], 'y': pose[1], 'yaw': pose[5],
                         'length': size[0], 'width': size[1]})
    spawn = yaml.safe_load(open(os.path.join(root, 'patrol_ws/src/patrol_gazebo/config/paldal_parking_spawn.yaml')))
    scene = {'source': 's1_patrol_robot/autonomous_driving_simulation (drone survey 2026-10-25, OSM)',
             'resolution': res, 'x0': X0, 'y0': Y0, 'x1': X1, 'y1': Y1,
             'static_png': 'paldal_static.png', 'occupied_value': 0,
             'spawn': {'x': spawn['x'], 'y': spawn['y'], 'yaw': spawn['yaw']}, 'cars': cars}
    json.dump(scene, open(os.path.join(HERE, 'paldal_scene.json'), 'w'), indent=1)
    print('%d cars, static crop %s' % (len(cars), crop.shape))


if __name__ == '__main__':
    main(sys.argv[1])
