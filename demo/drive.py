#!/usr/bin/env python3
"""Drive the patrol robot with the keyboard and watch what the radar would report.

  bash demo/drive.sh        (starts the walking people too)

Keys:  w / s  faster / slower (0.1 m/s steps, reverse allowed)    a / d  turn left / right
       space  stop                                                 q      quit

It first drives through /cmd_vel like the real robot. If the robot does not move after 2 seconds of
commands (for example the drive plugin did not load on this Gazebo version), it switches to moving the
robot model directly with set_pose ("kinematic mode"), so the demo works either way.

Radar line: Gazebo has no radar, so the ray sensor on the robot (/scan) supplies the true nearest distance
within +-60 deg and the LD2410 model turns it into a radar reading (0.75 m steps, 10 Hz, 5 m max).
Red = time-to-collision under 2.5 s: our brake rule would stop here. Log: results/drive_log_<time>.csv
"""
import csv
import math
import os
import select
import sys
import termios
import time
import tty

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'aeb'))
sys.path.insert(0, os.path.join(HERE, '..', 'gazebo'))
from aeb_core import RadarModel, cone_distance, ttc  # noqa: E402
import gzcli  # noqa: E402

HALF_FOV, TTC_TH, V_MAX, W_STEP = math.radians(60.0), 2.5, 0.8, 0.4
SPAWN = (-34.3, 50.2, 0.0)
RED, YEL, GRN, OFF = '\033[41;97m', '\033[43;30m', '\033[32m', '\033[0m'

try:                                             # ground height from the senior's terrain model, if available
    from pathlib import Path
    scene = Path(os.environ['S1_ROOT']) / 'scene'
    sys.path.insert(0, str(scene))
    import yaml
    from builder.terrain import Terrain
    _d = scene / 'paldal_parking'
    _T = Terrain.load(_d, yaml.safe_load((_d / 'scene.yaml').read_text()).get('terrain'))
    def ground(x, y): return _T.z(x, y)
except Exception:
    def ground(x, y): return 0.0


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def main():
    rclpy.init()
    node = rclpy.create_node('drive_demo')
    pub = node.create_publisher(Twist, '/cmd_vel', 10)
    st = {'beam': None, 'odom': None}
    node.create_subscription(LaserScan, '/scan', lambda m: st.__setitem__(
        'beam', cone_distance(m.ranges, m.angle_min, m.angle_increment, HALF_FOV, m.range_min, m.range_max)),
        qos_profile_sensor_data)
    node.create_subscription(Odometry, '/ground_truth/odom', lambda m: st.__setitem__(
        'odom', (m.pose.pose.position.x, m.pose.pose.position.y, yaw_of(m.pose.pose.orientation), m.twist.twist.linear.x)),
        qos_profile_sensor_data)
    radar = RadarModel(resolution=0.75, rate_hz=10.0, max_range=5.0)
    out = os.path.join(HERE, '..', 'results')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'drive_log_%s.csv' % time.strftime('%m%d_%H%M%S'))
    f = open(path, 'w', newline='')
    log = csv.writer(f)
    log.writerow(['t', 'mode', 'x', 'y', 'true_nearest_m', 'radar_m', 'speed_mps', 'ttc_s', 'brake'])

    v = w = 0.0
    kinematic, pose = False, None
    cmd_time, ref = 0.0, None                     # seconds spent commanding motion, pose when that started
    old = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin.fileno())
    print('w/s 속도, a/d 회전, space 정지, q 종료   (ROS_DOMAIN_ID=%s)' % os.environ.get('ROS_DOMAIN_ID', '0'))
    t0 = last = time.time()
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.0)
            while select.select([sys.stdin], [], [], 0)[0]:
                k = sys.stdin.read(1)
                if k == 'w': v = min(V_MAX, round(v + 0.1, 2))
                elif k == 's': v = max(-V_MAX, round(v - 0.1, 2))
                elif k == 'a': w = min(1.6, w + W_STEP)
                elif k == 'd': w = max(-1.6, w - W_STEP)
                elif k == ' ': v = w = 0.0
                elif k == 'q': raise KeyboardInterrupt
            now = time.time()
            dt, last = now - last, now
            od = st['odom']
            if not kinematic:
                m = Twist(); m.linear.x = v; m.angular.z = w
                pub.publish(m)
                if abs(v) > 0.05:                 # is the robot actually responding?
                    if ref is None:
                        ref, cmd_time = (od[:2] if od else None), 0.0
                    cmd_time += dt
                    moved = od is not None and ref is not None and math.hypot(od[0] - ref[0], od[1] - ref[1]) > 0.03
                    if moved:
                        ref, cmd_time = od[:2], -1e9          # confirmed once; stop checking
                    elif cmd_time > 2.0:
                        kinematic, pose = True, list(od[:3]) if od else list(SPAWN)
                        print('\n로봇이 /cmd_vel 에 반응하지 않아 직접 이동 모드로 바꿉니다 (set_pose).')
                else:
                    ref = None if cmd_time >= 0 else ref
                speed = od[3] if od else 0.0
                xy = od[:2] if od else (float('nan'),) * 2
            else:
                pose[2] += w * dt
                pose[0] += v * math.cos(pose[2]) * dt
                pose[1] += v * math.sin(pose[2]) * dt
                gzcli.set_pose('patrol_bot', pose[0], pose[1], ground(pose[0], pose[1]) + 0.05, yaw=pose[2], wait=False)
                speed, xy = v, pose[:2]
            t = now - t0
            if st['beam'] is None:
                line = ' /scan 없음 (Gazebo를 bash gazebo/sim.sh 로 켰는지 확인)'
                r = c = float('inf'); brake = False
            else:
                r = radar.update(t, st['beam'])
                c = ttc(r, speed)
                brake = c < TTC_TH
                col = RED if brake else (YEL if c < 2 * TTC_TH else GRN)
                line = '%s 레이더 %s | 실제 %5.2f m | TTC %s %s%s' % (
                    col, '없음  ' if math.isinf(r) else '%4.2f m' % r, min(st['beam'], 99.0),
                    '  -  ' if math.isinf(c) else '%4.1f s' % c, '정지해야 함!' if brake else '', OFF)
            print('\r명령 %+.1f m/s 회전 %+.1f | 속도 %+.2f |%s%s      ' % (v, w, speed, line, ' [직접 이동]' if kinematic else ''),
                  end='', flush=True)
            log.writerow(['%.2f' % t, 'kinematic' if kinematic else 'cmd_vel', '%.2f' % xy[0], '%.2f' % xy[1],
                          '' if st['beam'] is None else '%.3f' % st['beam'], '' if math.isinf(r) else '%.2f' % r,
                          '%.3f' % speed, '' if math.isinf(c) else '%.2f' % c, int(brake)])
            time.sleep(max(0.0, 0.1 - (time.time() - now)))
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old)
        pub.publish(Twist())
        f.close()
        print('\n기록 저장: %s' % path)


if __name__ == '__main__':
    main()
