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

ground = gzcli.ground
KEYS = {'w': 'w', 'W': 'w', 'ㅈ': 'w', '\x1b[A': 'w', 's': 's', 'S': 's', 'ㄴ': 's', '\x1b[B': 's',
        'a': 'a', 'A': 'a', 'ㅁ': 'a', '\x1b[D': 'a', 'd': 'd', 'D': 'd', 'ㅇ': 'd', '\x1b[C': 'd',
        ' ': ' ', 'q': 'q', 'Q': 'q', 'ㅂ': 'q'}


def read_keys(fd):
    """Pending key presses as a list of w/s/a/d/space/q (accepts capitals, arrow keys and Korean-layout keys)."""
    out = []
    while select.select([fd], [], [], 0)[0]:
        text = os.read(fd, 64).decode('utf-8', 'ignore')
        i = 0
        while i < len(text):
            tok = text[i:i + 3] if text.startswith('\x1b[', i) else text[i]
            i += len(tok)
            if tok in KEYS:
                out.append(KEYS[tok])
    return out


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
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    print('이 창을 클릭하고:  w/s(또는 위/아래 화살표) 속도   a/d(또는 좌/우) 회전   space 정지   q 종료')
    print('ROS_DOMAIN_ID=%s' % os.environ.get('ROS_DOMAIN_ID', '0'))
    t0 = last = time.time()
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.0)
            for k in read_keys(fd):
                if k == 'w': v = min(V_MAX, round(v + 0.1, 2))
                elif k == 's': v = max(-V_MAX, round(v - 0.1, 2))
                elif k == 'a': w = min(1.6, round(w + W_STEP, 2))
                elif k == 'd': w = max(-1.6, round(w - W_STEP, 2))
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
                line = ' /scan 없음'
                r = c = float('inf'); brake = False
            else:
                r = radar.update(t, st['beam'])
                c = ttc(r, speed)
                brake = c < TTC_TH
                col = RED if brake else (YEL if c < 2 * TTC_TH else GRN)
                line = '%s radar %s true %4.2fm TTC %s %s%s' % (
                    col, ' none ' if math.isinf(r) else '%4.2fm' % r, min(st['beam'], 99.0),
                    '  - ' if math.isinf(c) else '%4.1fs' % c, 'STOP!' if brake else '', OFF)
            # one short line (under 80 columns) so it overwrites itself instead of scrolling
            print('\033[2K\rcmd v%+.1f w%+.1f | v %+.2f |%s%s' % (v, w, speed, line, ' [direct]' if kinematic else ''),
                  end='', flush=True)
            log.writerow(['%.2f' % t, 'kinematic' if kinematic else 'cmd_vel', '%.2f' % xy[0], '%.2f' % xy[1],
                          '' if st['beam'] is None else '%.3f' % st['beam'], '' if math.isinf(r) else '%.2f' % r,
                          '%.3f' % speed, '' if math.isinf(c) else '%.2f' % c, int(brake)])
            time.sleep(max(0.0, 0.1 - (time.time() - now)))
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        pub.publish(Twist())
        f.close()
        print('\n기록 저장: %s' % path)


if __name__ == '__main__':
    main()
