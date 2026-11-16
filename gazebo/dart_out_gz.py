#!/usr/bin/env python3
"""Pedestrian dart-out in Gazebo: move a pedestrian-sized box across the aisle when the robot gets close.

Run AFTER `source gazebo/common.sh`, with the sim up (use_lidar:=true) and the AEB node started
in another terminal. Exact command pairs for the boundary cases are in gazebo/CASES.md.

  python3 gazebo/dart_out_gz.py --ped-speed 1.0 --v-robot 0.5 --head-on --design A --case 3
  python3 gazebo/dart_out_gz.py --ped-speed 1.4 --d-start 1.5          # start by distance instead

--head-on starts the pedestrian so that it meets the robot head-on if the robot never brakes
(d_start = v_robot * L / ped_speed, the timing rule used in doc2test/run_scenarios.py).

The "pedestrian" is a red 0.5 x 0.5 x 1.6 m box, teleported about 10 times a second with the world's
set_pose service, so its motion looks stepped. The result (closest approach, front or side contact,
robot speed at that moment) is appended to results/gz_dart_runs.csv.

NOT YET RUN ON A REAL GAZEBO SETUP. Watch the first run by eye before trusting the CSV.
"""
import argparse
import csv
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import rclpy
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data

WORLD = 'paldal_parking_night'
CROSS_X, PED_Y0, AISLE_Y = -27.0, 52.4, 50.2      # same numbers as sim2d/dart_out.py
FRONT_OFFSET, HEIGHT, SIZE = 0.10, 1.6, 0.5
ROBOT_REAR, ROBOT_FRONT, ROBOT_HALF_W = 0.20, 0.10, 0.10
PED_RADIUS = SIZE / 2
REPO = Path(__file__).resolve().parent.parent

try:
    scene = Path(os.environ['S1_ROOT']) / 'scene'
    sys.path.insert(0, str(scene))
    import yaml
    from builder.terrain import Terrain
    _d = scene / 'paldal_parking'
    TERRAIN = Terrain.load(_d, yaml.safe_load((_d / 'scene.yaml').read_text()).get('terrain'))
except Exception as e:                                # flat ground if the terrain model is missing
    print('terrain unavailable, assuming flat: %s' % e)
    TERRAIN = None


def ground(x, y):
    return TERRAIN.z(x, y) if TERRAIN is not None else 0.0


def set_pose(name, x, y):
    req = 'name: "%s" position {x: %f y: %f z: %f}' % (name, x, y, ground(x, y) + HEIGHT / 2 + 0.02)
    subprocess.run(['gz', 'service', '-s', '/world/%s/set_pose' % WORLD, '--reqtype', 'gz.msgs.Pose',
                    '--reptype', 'gz.msgs.Boolean', '--timeout', '1000', '--req', req],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def spawn(name):
    sdf = ("<sdf version='1.9'><model name='%s'><link name='l'><gravity>false</gravity>"
           "<collision name='c'><geometry><box><size>%g %g %g</size></box></geometry></collision>"
           "<visual name='v'><geometry><box><size>%g %g %g</size></box></geometry>"
           "<material><ambient>0.9 0.2 0.2 1</ambient><diffuse>0.9 0.2 0.2 1</diffuse>"
           "<emissive>0.3 0.05 0.05 1</emissive></material></visual></link></model></sdf>"
           % (name, SIZE, SIZE, HEIGHT, SIZE, SIZE, HEIGHT))
    subprocess.run(['ros2', 'run', 'ros_gz_sim', 'create', '-world', WORLD, '-name', name, '-string', sdf,
                    '-x', str(CROSS_X), '-y', str(PED_Y0), '-z', str(ground(CROSS_X, PED_Y0) + HEIGHT / 2 + 0.02)],
                   check=False)


def separation(rx, ry, px, py):
    """Gap between the pedestrian disc and the robot body, and which face is nearest."""
    cx = min(max(px, rx - ROBOT_REAR), rx + ROBOT_FRONT)
    cy = min(max(py, ry - ROBOT_HALF_W), ry + ROBOT_HALF_W)
    return math.hypot(px - cx, py - cy) - PED_RADIUS, ('front' if px >= rx + ROBOT_FRONT else 'side')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ped-speed', type=float, default=1.4)
    ap.add_argument('--d-start', type=float, default=1.5)
    ap.add_argument('--v-robot', type=float, default=None, help='robot cruise speed; needed for --head-on')
    ap.add_argument('--head-on', action='store_true', help='set d_start from the head-on timing rule')
    ap.add_argument('--design', default='', help='label only (A, B, C)')
    ap.add_argument('--case', default='', help='label only (row number in gazebo/CASES.md)')
    ap.add_argument('--odom-topic', default='/ground_truth/odom')
    ap.add_argument('--name', default='ped_box')
    a = ap.parse_args()
    if a.head_on:
        if a.v_robot is None:
            sys.exit('--head-on needs --v-robot')
        a.d_start = a.v_robot * (PED_Y0 - AISLE_Y) / a.ped_speed
    spawn(a.name)
    rclpy.init()
    node = rclpy.create_node('dart_out_gz')
    pos = {}

    def on_odom(m):
        pos.update(x=m.pose.pose.position.x, y=m.pose.pose.position.y, v=m.twist.twist.linear.x)

    node.create_subscription(Odometry, a.odom_topic, on_odom, qos_profile_sensor_data)
    print('waiting for the robot to come within %.2f m of x=%.1f ...' % (a.d_start, CROSS_X))
    while rclpy.ok():
        rclpy.spin_once(node, timeout_sec=0.05)
        if 'x' in pos and CROSS_X - (pos['x'] + FRONT_OFFSET) <= a.d_start:
            break
    t0, y = time.time(), PED_Y0
    best = {'sep': float('inf'), 'face': '', 'v': 0.0}
    print('pedestrian starts')
    while rclpy.ok() and y > AISLE_Y - 3.0:
        y = PED_Y0 - a.ped_speed * (time.time() - t0)     # wall clock: assumes real-time factor ~1
        set_pose(a.name, CROSS_X, y)
        rclpy.spin_once(node, timeout_sec=0.0)
        sep, face = separation(pos['x'], pos.get('y', AISLE_Y), CROSS_X, y)
        if sep < best['sep']:
            best = {'sep': sep, 'face': face, 'v': abs(pos.get('v', 0.0))}
    hit = best['sep'] <= 0.0 and best['v'] > 0.02
    row = {'case': a.case, 'design': a.design, 'ped_speed': a.ped_speed, 'v_robot': a.v_robot, 'd_start': round(a.d_start, 3),
           'min_sep_m': round(best['sep'], 3), 'nearest_face': best['face'], 'robot_speed_then': round(best['v'], 3),
           'outcome': ('collision_' + best['face']) if hit else 'no_collision'}
    out = REPO / 'results' / 'gz_dart_runs.csv'
    new = not out.exists()
    with open(out, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)
    print(row)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
