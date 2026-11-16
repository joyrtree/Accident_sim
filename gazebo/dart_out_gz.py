#!/usr/bin/env python3
"""Stage 2 in Gazebo: move a pedestrian-sized box across the aisle when the robot gets close.

Run AFTER `source gazebo/common.sh`, with the sim up (use_lidar:=true) and the AEB node started
in another terminal:
  python3 gazebo/dart_out_gz.py --d-start 1.5          # pedestrian steps out when the robot is 1.5 m away

The box is teleported with the world's set_pose service (same call the team's camera_probe.py uses),
about 10 times a second, so its motion looks stepped. NOT YET RUN ON A REAL GAZEBO SETUP.
"""
import argparse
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
PED_SPEED, FRONT_OFFSET, HEIGHT, SIZE = 1.4, 0.10, 1.6, 0.5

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--d-start', type=float, default=1.5)
    ap.add_argument('--odom-topic', default='/ground_truth/odom')
    ap.add_argument('--name', default='ped_box')
    a = ap.parse_args()
    spawn(a.name)
    rclpy.init()
    node = rclpy.create_node('dart_out_gz')
    pos = {}
    node.create_subscription(Odometry, a.odom_topic,
                             lambda m: pos.update(x=m.pose.pose.position.x), qos_profile_sensor_data)
    print('waiting for the robot to come within %.1f m of x=%.1f ...' % (a.d_start, CROSS_X))
    while rclpy.ok():
        rclpy.spin_once(node, timeout_sec=0.05)
        if 'x' in pos and CROSS_X - (pos['x'] + FRONT_OFFSET) <= a.d_start:
            break
    t0, y = time.time(), PED_Y0
    print('pedestrian starts')
    while rclpy.ok() and y > AISLE_Y - 3.0:
        y = PED_Y0 - PED_SPEED * (time.time() - t0)     # wall clock: assumes real-time factor ~1
        set_pose(a.name, CROSS_X, y)
        rclpy.spin_once(node, timeout_sec=0.0)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
