#!/usr/bin/env python3
"""Radar mounting height and tilt, in Gazebo: a fixed "radar stand" and a person, same protocol as the real stand test.

  python3 radar_stand/sweep.py                  # 3 heights x 4 tilts x 2 people x 2 scenarios, about 20 min
  python3 radar_stand/sweep.py --quick          # one configuration, to check that everything works
  python3 radar_stand/sweep.py --beta 30        # vertical half beam [deg]; take it from the LD2410 datasheet

Needs Gazebo running (bash gazebo/sim.sh). The robot is parked out of the way; nothing drives.

Gazebo has no radar sensor. The stand carries a ray sensor (gpu_lidar) shaped like the radar beam:
+-60 deg sideways, +-beta up and down, up to 6 m. It is only a geometry probe; the robot itself has no LiDAR.
What it can tell: whether the beam reaches the person past the parked cars, how much of the body is in the beam,
and from what distance the ground is in the beam. What it cannot tell: how the real LD2410 treats ground echo,
which depends on its per-gate energy thresholds. That part is the real stand test (radar_stand/REAL_TEST.md).

Scenarios (person moved step by step and held still, so the result does not depend on Gazebo's speed):
  approach : person walks straight at the stand along the aisle, 5.5 m -> 0.3 m
  dart_out : stand 2 m short of a gap between parked cars; person walks out of the gap across the aisle
Outputs: results/radar_stand_frames.csv (every step), results/radar_stand_summary.csv (one row per configuration)

NOT YET RUN ON A REAL GAZEBO SETUP.
"""
import argparse
import csv
import math
import os
import shutil
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gazebo'))
import gzcli  # noqa: E402

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2

WORLD = 'paldal_parking_night'
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
AISLE_Y, GAP_X, GAP_Y = 50.2, -27.0, 52.4          # same gap as the dart-out study
APPROACH_X = -45.0                                  # stand position for the approach scenario (open aisle)
HEIGHTS, TILTS = [0.15, 0.30, 0.50], [0, 10, 20, 30]
PEOPLE = [('adult', 1.7, 0.22), ('child', 1.0, 0.15)]   # name, height, body radius
PARK = (-60.0, 58.0)                                # where unused models wait
GROUND_Z, MIN_HITS = 0.10, 3


def cli():
    for exe, pkg in (('gz', 'gz.msgs'), ('ign', 'ignition.msgs')):
        if shutil.which(exe):
            out = subprocess.run([exe, 'service', '-l'], capture_output=True, text=True).stdout
            if '/world/%s/set_pose' % WORLD in out:
                return exe, pkg
    sys.exit('set_pose 서비스를 찾지 못했습니다. bash gazebo/sim.sh 가 켜져 있는지 확인하세요.')


EXE, PKG = None, None


def set_pose(name, x, y, z, pitch=0.0):
    z += gzcli.ground(x, y)                    # all heights in this script are above the local ground
    req = ('name: "%s" position {x: %f y: %f z: %f} orientation {x: 0 y: %f z: 0 w: %f}'
           % (name, x, y, z, math.sin(pitch / 2), math.cos(pitch / 2)))
    subprocess.run([EXE, 'service', '-s', '/world/%s/set_pose' % WORLD, '--reqtype', PKG + '.Pose',
                    '--reptype', PKG + '.Boolean', '--timeout', '2000', '--req', req],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def create(name, sdf, x, y, z):
    subprocess.run(['ros2', 'run', 'ros_gz_sim', 'create', '-world', WORLD, '-name', name, '-string', sdf,
                    '-x', str(x), '-y', str(y), '-z', str(z)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def probe_sdf(beta_deg):
    b = math.radians(beta_deg)
    rows = max(16, int(round(2 * beta_deg / 2.0)) + 1)          # about one row per 2 degrees
    return ("<sdf version='1.9'><model name='radar_probe'><link name='l'><gravity>false</gravity>"
            "<visual name='v'><geometry><box><size>0.05 0.05 0.03</size></box></geometry>"
            "<material><ambient>0.1 0.6 1 1</ambient><diffuse>0.1 0.6 1 1</diffuse></material></visual>"
            "<sensor name='radar_probe' type='gpu_lidar'><topic>/radar_probe/scan</topic><update_rate>10</update_rate>"
            "<always_on>1</always_on><visualize>false</visualize><lidar><scan>"
            "<horizontal><samples>121</samples><resolution>1</resolution><min_angle>-1.0472</min_angle><max_angle>1.0472</max_angle></horizontal>"
            "<vertical><samples>%d</samples><resolution>1</resolution><min_angle>%f</min_angle><max_angle>%f</max_angle></vertical>"
            "</scan><range><min>0.05</min><max>6.0</max><resolution>0.01</resolution></range></lidar></sensor>"
            "</link></model></sdf>" % (rows, -b, b))


def person_sdf(name, H, r):
    return ("<sdf version='1.9'><model name='%s'><link name='l'><gravity>false</gravity>"
            "<visual name='body'><pose>0 0 %f 0 0 0</pose><geometry><cylinder><radius>%f</radius><length>%f</length></cylinder></geometry>"
            "<material><ambient>0.85 0.2 0.15 1</ambient><diffuse>0.85 0.2 0.15 1</diffuse></material></visual>"
            "</link></model></sdf>" % (name, H / 2, r, H))


def read_xyz(msg):
    """x, y, z float32 points from a PointCloud2 (skips non-finite points)."""
    off = {f.name: f.offset for f in msg.fields}
    ox, oy, oz, step, data = off['x'], off['y'], off['z'], msg.point_step, bytes(msg.data)
    fmt = '>f' if msg.is_bigendian else '<f'
    for i in range(0, len(data) - step + 1, step):
        x, y, z = (struct.unpack_from(fmt, data, i + o)[0] for o in (ox, oy, oz))
        if math.isfinite(x) and math.isfinite(y) and math.isfinite(z):
            yield x, y, z


class Cloud:
    def __init__(self, node):
        self.msg, self.stamp = None, 0.0
        node.create_subscription(PointCloud2, '/radar_probe/scan/points', self.cb, qos_profile_sensor_data)

    def cb(self, m):
        self.msg, self.stamp = m, time.time()


def measure(node, cloud, stand, tilt, person_xy, H, r):
    """Hits on the person, nearest person hit, nearest ground hit, nearest other hit (all ranges from the sensor)."""
    t_req = time.time()
    while cloud.stamp < t_req + 0.25:                     # wait for a scan taken after the move
        rclpy.spin_once(node, timeout_sec=0.05)
        if time.time() - t_req > 5.0:
            return None
    sx, sy, sz = stand
    c, s = math.cos(-tilt), math.sin(-tilt)              # model pitch = -tilt (positive tilt looks up)
    hits, near_p, near_g, near_o = 0, math.inf, math.inf, math.inf
    for x, y, z in read_xyz(cloud.msg):
        rng = math.sqrt(x * x + y * y + z * z)
        wx, wz = sx + x * c + z * s, sz - x * s + z * c
        wy = sy + y
        if wz < GROUND_Z:
            near_g = min(near_g, rng)
        elif math.hypot(wx - person_xy[0], wy - person_xy[1]) < r + 0.10 and wz < H + 0.10:
            hits += 1
            near_p = min(near_p, rng)
        else:
            near_o = min(near_o, rng)
    return hits, near_p, near_g, near_o


def main():
    global EXE, PKG
    ap = argparse.ArgumentParser()
    ap.add_argument('--beta', type=float, default=30.0)
    ap.add_argument('--quick', action='store_true')
    a = ap.parse_args()
    EXE, PKG = cli()
    heights, tilts, people = (([0.30], [10], PEOPLE[:1]) if a.quick else (HEIGHTS, TILTS, PEOPLE))

    bridge = subprocess.Popen(['ros2', 'run', 'ros_gz_bridge', 'parameter_bridge',
                               '/radar_probe/scan/points@sensor_msgs/msg/PointCloud2[%s.PointCloudPacked' % PKG],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    set_pose('patrol_bot', PARK[0], PARK[1], 0.1)
    create('radar_probe', probe_sdf(a.beta), PARK[0], PARK[1] + 3, 1.0)
    for name, H, r in PEOPLE:
        create('stand_' + name, person_sdf('stand_' + name, H, r), PARK[0], PARK[1] + 6, 0.0)
    rclpy.init()
    node = rclpy.create_node('radar_stand_sweep')
    cloud = Cloud(node)
    time.sleep(2.0)

    os.makedirs(os.path.join(REPO, 'results'), exist_ok=True)
    ff = open(os.path.join(REPO, 'results', 'radar_stand_frames.csv'), 'w', newline='')
    fw = csv.writer(ff)
    fw.writerow(['scenario', 'height_m', 'tilt_up_deg', 'beta_deg', 'person', 'person_dist_m', 'person_lateral_m',
                 'hits_on_person', 'nearest_person_m', 'nearest_ground_m', 'nearest_other_m'])
    summary = []
    for h in heights:
        for tilt_deg in tilts:
            tilt = math.radians(tilt_deg)
            for name, H, r in people:
                model = 'stand_' + name
                for other, _, _ in PEOPLE:
                    if other != name:
                        set_pose('stand_' + other, PARK[0], PARK[1] + 6, 0.0)
                print('height %.2f m, tilt %d deg, %s' % (h, tilt_deg, name), flush=True)
                # approach: straight at the stand along the open aisle
                stand = (APPROACH_X, AISLE_Y, h)
                set_pose('radar_probe', *stand, pitch=-tilt)
                seen = []
                ground = math.inf
                for k in range(53):
                    d = 5.5 - 0.1 * k
                    p = (APPROACH_X + d, AISLE_Y)
                    set_pose(model, p[0], p[1], 0.0)
                    m = measure(node, cloud, stand, tilt, p, H, r)
                    if m is None:
                        sys.exit('/radar_probe/scan/points 가 안 들어옵니다. Gazebo 월드에 Sensors 시스템이 있는지 확인하세요.')
                    fw.writerow(['approach', h, tilt_deg, a.beta, name, round(d, 2), 0.0, m[0],
                                 round(m[1], 3), round(m[2], 3), round(m[3], 3)])
                    ground = min(ground, m[2])
                    if m[0] >= MIN_HITS:
                        seen.append(d)
                # dart_out: stand 2 m short of the gap; person walks out of the gap across the aisle
                stand = (GAP_X - 2.0, AISLE_Y, h)
                set_pose('radar_probe', *stand, pitch=-tilt)
                first = None
                for k in range(45):
                    y = GAP_Y + 0.6 - 0.1 * k
                    set_pose(model, GAP_X, y, 0.0)
                    m = measure(node, cloud, stand, tilt, (GAP_X, y), H, r)
                    fw.writerow(['dart_out', h, tilt_deg, a.beta, name, 2.0, round(y - AISLE_Y, 2), m[0],
                                 round(m[1], 3), round(m[2], 3), round(m[3], 3)])
                    if first is None and m[0] >= MIN_HITS:
                        first = y - AISLE_Y
                set_pose(model, PARK[0], PARK[1] + 6, 0.0)
                summary.append({'height_m': h, 'tilt_up_deg': tilt_deg, 'beta_deg': a.beta, 'person': name,
                                'approach_far_m': round(max(seen), 2) if seen else '',
                                'approach_near_m': round(min(seen), 2) if seen else '',
                                'ground_in_beam_from_m': '' if math.isinf(ground) else round(ground, 2),
                                'dart_out_first_seen_lateral_m': '' if first is None else round(first, 2),
                                'dart_out_time_before_lane_centre_s_at_1mps': '' if first is None else round(first / 1.0, 2)})
                ff.flush()
    ff.close()
    path = os.path.join(REPO, 'results', 'radar_stand_summary.csv')
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    for s in summary:
        print(s)
    print('saved', path)
    set_pose('radar_probe', PARK[0], PARK[1] + 3, 1.0)
    bridge.terminate()
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
