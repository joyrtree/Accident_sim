#!/usr/bin/env python3
"""Pedestrian dart-out in Gazebo: a person-shaped model crosses the aisle when the vehicle gets close.

Run AFTER `source gazebo/common.sh`, with the sim up and the AEB node started in another terminal.
Command pairs: gazebo/CAR.md (car model) and gazebo/CASES.md (the senior's patrol robot).

  python3 gazebo/dart_out_gz.py --vehicle car --ped-speed 1.39 --v-robot 4.17 --head-on --case 3
  python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.0 --v-robot 0.5 --head-on --design A --case 1

--head-on starts the pedestrian so that it reaches the lane centre just as the vehicle's front gets
there if the vehicle never brakes (d_start = v * L / ped_speed, as in doc2test/run_scenarios.py).

The pedestrian is a simple figure (body cylinder + head) unless --ped-sdf points at a model file such
as a Fuel person mesh. It is teleported about 10 times a second with the world's set_pose service, so it
glides rather than walks. The result (closest approach, front or side, vehicle speed at that moment)
is appended to results/gz_dart_runs.csv.

NOT YET RUN ON A REAL GAZEBO SETUP. Watch the first run by eye before trusting the CSV.
"""
import argparse
import csv
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import rclpy
import rclpy.parameter
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data

WORLD = 'paldal_parking_night'
CROSS_X, PED_Y0, AISLE_Y = -27.0, 52.4, 50.2      # gap between two parked cars; same numbers as sim2d/dart_out.py
HEIGHT, PED_RADIUS = 1.7, 0.25
# body extents measured from the model origin, and the odometry topic, per vehicle
VEHICLES = {'robot': dict(rear=0.20, front=0.10, half_w=0.10, odom='/ground_truth/odom'),
            'car': dict(rear=2.20, front=2.20, half_w=0.90, odom='/model/aeb_car/odometry')}
REPO = Path(__file__).resolve().parent.parent
# Fortress (ign gazebo 6): ign + ignition.msgs.  Garden and later: gz + gz.msgs.  common.sh sets both.
GZ_CLI = os.environ.get('GZ_CLI') or ('ign' if shutil.which('ign') else 'gz')
GZ_MSGS = os.environ.get('GZ_MSGS') or ('ignition.msgs' if GZ_CLI == 'ign' else 'gz.msgs')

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


def set_pose(name, x, y, z_offset):
    req = 'name: "%s" position {x: %f y: %f z: %f}' % (name, x, y, ground(x, y) + z_offset)
    subprocess.run([GZ_CLI, 'service', '-s', '/world/%s/set_pose' % WORLD, '--reqtype', GZ_MSGS + '.Pose',
                    '--reptype', GZ_MSGS + '.Boolean', '--timeout', '1000', '--req', req],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


SIMPLE_PERSON = (
    "<sdf version='1.9'><model name='%s'><link name='l'><gravity>false</gravity>"
    "<collision name='c'><pose>0 0 0.75 0 0 0</pose><geometry><cylinder><radius>0.25</radius><length>1.5</length></cylinder></geometry></collision>"
    "<visual name='legs'><pose>0 0 0.42 0 0 0</pose><geometry><cylinder><radius>0.17</radius><length>0.84</length></cylinder></geometry>"
    "<material><ambient>0.12 0.14 0.3 1</ambient><diffuse>0.12 0.14 0.3 1</diffuse></material></visual>"
    "<visual name='torso'><pose>0 0 1.14 0 0 0</pose><geometry><cylinder><radius>0.22</radius><length>0.6</length></cylinder></geometry>"
    "<material><ambient>0.85 0.2 0.15 1</ambient><diffuse>0.85 0.2 0.15 1</diffuse><emissive>0.25 0.05 0.04 1</emissive></material></visual>"
    "<visual name='head'><pose>0 0 1.58 0 0 0</pose><geometry><sphere><radius>0.12</radius></sphere></geometry>"
    "<material><ambient>0.9 0.72 0.6 1</ambient><diffuse>0.9 0.72 0.6 1</diffuse></material></visual>"
    "</link></model></sdf>")


def spawn(name, ped_sdf):
    cmd = ['ros2', 'run', 'ros_gz_sim', 'create', '-world', WORLD, '-name', name,
           '-x', str(CROSS_X), '-y', str(PED_Y0), '-z', str(ground(CROSS_X, PED_Y0) + 0.02)]
    cmd += ['-file', ped_sdf] if ped_sdf else ['-string', SIMPLE_PERSON % name]
    subprocess.run(cmd, check=False)


def separation(v, rx, ry, px, py):
    """Gap between the pedestrian disc and the vehicle body, and which face is nearest."""
    cx = min(max(px, rx - v['rear']), rx + v['front'])
    cy = min(max(py, ry - v['half_w']), ry + v['half_w'])
    return math.hypot(px - cx, py - cy) - PED_RADIUS, ('front' if px >= rx + v['front'] else 'side')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vehicle', choices=sorted(VEHICLES), default='car')
    ap.add_argument('--ped-speed', type=float, default=1.39)
    ap.add_argument('--d-start', type=float, default=5.0, help='vehicle front to crossing point when the pedestrian starts')
    ap.add_argument('--v-robot', type=float, default=None, help='vehicle cruise speed [m/s]; needed for --head-on')
    ap.add_argument('--head-on', action='store_true', help='set d_start from the head-on timing rule')
    ap.add_argument('--ped-sdf', default='', help='model.sdf of a person mesh (e.g. downloaded from Fuel)')
    ap.add_argument('--design', default='', help='label only')
    ap.add_argument('--case', default='', help='label only (row number in CAR.md / CASES.md)')
    ap.add_argument('--odom-topic', default='')
    ap.add_argument('--name', default='pedestrian')
    a = ap.parse_args()
    veh = VEHICLES[a.vehicle]
    if a.head_on:
        if a.v_robot is None:
            sys.exit('--head-on needs --v-robot')
        a.d_start = a.v_robot * (PED_Y0 - AISLE_Y) / a.ped_speed
    spawn(a.name, a.ped_sdf)
    time.sleep(1.0)
    set_pose(a.name, CROSS_X, PED_Y0, 0.02)      # a pedestrian left over from the previous run goes back to its start
    rclpy.init()
    # sim time (/clock): the pedestrian keeps its speed relative to the robot even when the real-time factor is below 1
    node = rclpy.create_node('dart_out_gz', parameter_overrides=[rclpy.parameter.Parameter('use_sim_time', value=True)])
    now = lambda: node.get_clock().now().nanoseconds * 1e-9
    pos = {}

    def on_odom(m):
        pos.update(x=m.pose.pose.position.x, y=m.pose.pose.position.y, v=m.twist.twist.linear.x)

    node.create_subscription(Odometry, a.odom_topic or veh['odom'], on_odom, qos_profile_sensor_data)
    print('waiting for the %s front to come within %.2f m of x=%.1f ...' % (a.vehicle, a.d_start, CROSS_X))
    while rclpy.ok():
        rclpy.spin_once(node, timeout_sec=0.05)
        if 'x' in pos and now() > 0 and CROSS_X - (pos['x'] + veh['front']) <= a.d_start:
            break
    t0, y = now(), PED_Y0
    best = {'sep': float('inf'), 'face': '', 'v': 0.0}
    print('pedestrian starts')
    while rclpy.ok() and y > AISLE_Y - 3.0:
        rclpy.spin_once(node, timeout_sec=0.0)
        y = PED_Y0 - a.ped_speed * (now() - t0)           # sim time
        set_pose(a.name, CROSS_X, y, 0.02)
        sep, face = separation(veh, pos['x'], pos.get('y', AISLE_Y), CROSS_X, y)
        if sep < best['sep']:
            best = {'sep': sep, 'face': face, 'v': abs(pos.get('v', 0.0))}
    hit = best['sep'] <= 0.0 and best['v'] > 0.05
    row = {'vehicle': a.vehicle, 'case': a.case, 'design': a.design, 'ped_speed': a.ped_speed, 'v_set': a.v_robot,
           'd_start': round(a.d_start, 3), 'min_sep_m': round(best['sep'], 3), 'nearest_face': best['face'],
           'vehicle_speed_then': round(best['v'], 3), 'outcome': ('collision_' + best['face']) if hit else 'no_collision'}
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
