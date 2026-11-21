#!/usr/bin/env python3
"""Live radar readout while you drive: what the LD2410-like radar would report, and the brake decision.

  python3 demo/radar_view.py

Takes the Gazebo ray sensor on the senior's robot (/scan, needs use_lidar:=true; the real robot has no LiDAR,
the ray sensor only stands in for the radar's geometry) and applies the same radar model as the study:
nearest object within +-60 deg, rounded to 0.75 m, updated 10 times a second, nothing beyond 5 m.
Prints one line per update; logs everything to results/drive_log_<time>.csv.
"""
import csv
import math
import os
import sys
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'aeb'))
from aeb_core import RadarModel, cone_distance, ttc  # noqa: E402

HALF_FOV, TTC_TH = math.radians(60.0), 2.5
RED, YEL, GRN, OFF = '\033[41;97m', '\033[43;30m', '\033[32m', '\033[0m'



def main():
    rclpy.init()
    node = rclpy.create_node('radar_view')
    st = {'beam': None, 'v': 0.0}
    radar = RadarModel(resolution=0.75, rate_hz=10.0, max_range=5.0)

    def on_scan(m):
        st['beam'] = cone_distance(m.ranges, m.angle_min, m.angle_increment, HALF_FOV, m.range_min, m.range_max)

    def on_odom(m):
        st['v'] = m.twist.twist.linear.x

    node.create_subscription(LaserScan, '/scan', on_scan, qos_profile_sensor_data)
    node.create_subscription(Odometry, '/ground_truth/odom', on_odom, qos_profile_sensor_data)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'drive_log_%s.csv' % time.strftime('%m%d_%H%M%S'))
    f = open(path, 'w', newline='')
    w = csv.writer(f)
    w.writerow(['t', 'true_nearest_m', 'radar_m', 'speed_mps', 'ttc_s', 'brake'])
    t0 = time.time()
    print('레이더 모델: 좌우 60도, 0.75 m 단위, 10 Hz, 최대 5 m. 기록: %s' % path)

    def tick():
        if st['beam'] is None:
            print('\r/scan 기다리는 중 (Gazebo를 use_lidar:=true 로 켰는지 확인)', end='', flush=True)
            return
        t = time.time() - t0
        r = radar.update(t, st['beam'])
        v = st['v']
        c = ttc(r, v)
        brake = c < TTC_TH
        col = RED if brake else (YEL if c < 2 * TTC_TH else GRN)
        rs = '없음 ' if math.isinf(r) else '%4.2f m' % r
        cs = '  -  ' if math.isinf(c) else '%4.1f s' % c
        bar = '' if math.isinf(r) else '#' * int(round((5.0 - min(r, 5.0)) / 0.25))
        print('\r%s 레이더 %s | 실제 %5.2f m | 속도 %+4.2f m/s | TTC %s %s %s %-20s' % (
            col, rs, min(st['beam'], 99.0), v, cs, '정지해야 함!' if brake else '           ', OFF, bar),
              end='', flush=True)
        w.writerow(['%.2f' % t, '%.3f' % st['beam'], '' if math.isinf(r) else '%.2f' % r, '%.3f' % v,
                    '' if math.isinf(c) else '%.2f' % c, int(brake)])

    node.create_timer(0.1, tick)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        f.close()
        print('\n기록 저장: %s' % path)


if __name__ == '__main__':
    main()
