#!/usr/bin/env python3
"""Drive the patrol robot with the keyboard while the radar brake rule of the study runs on top.

  bash demo/drive.sh        (puts the walking people in first)

Keys:  w / s (or up / down)   speed +0.1 / -0.1 m/s, reverse allowed; the robot keeps going until you change it
       a / d (or left / right) turn          space  stop          b  brake rule on / off          q  quit

What it shows (this is the study, live):
  radar  what an LD2410-class radar would report: nearest thing within +-60 deg, 0.75 m steps, 10 Hz, 5 m max
  true   the real nearest distance inside that beam (Gazebo ray sensor; the real robot has no LiDAR)
  TTC    radar distance / speed. Under 2.5 s the brake rule stops the robot ("AEB") until you press w again.
  CONTACT  something is closer than 0.15 m straight ahead while the robot moves: the rule was too late.
Try 0.2 m/s and 0.6 m/s past the people: at low speed they come from the side, outside the beam.

All timing uses simulation time, so it stays correct when Gazebo runs slower than real time (club PC: 0.4-0.5x).
With `bash gazebo/radar_view.sh` open in another terminal, RViz shows the beam and what the radar reports.

If the robot does not react to /cmd_vel within 2 s (drive plugin missing on this Gazebo version), the script
moves the robot model directly with set_pose instead ("[direct]"). Log: results/drive_log_<time>.csv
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
from aeb_core import RadarModel, cone_distance, front_distance, ttc  # noqa: E402
import gzcli  # noqa: E402

HALF_FOV, TTC_TH, V_MAX, W_STEP = math.radians(60.0), 2.5, 0.8, 0.4
HALF_WIDTH, FRONT_OFFSET, CONTACT_GAP = 0.15, 0.10, 0.15
SPAWN = (-34.3, 50.2, 0.0)
RED, YEL, GRN, OFF = '\033[41;97m', '\033[43;30m', '\033[32m', '\033[0m'
KEYS = {'w': 'w', 'W': 'w', 'ㅈ': 'w', '\x1b[A': 'w', 's': 's', 'S': 's', 'ㄴ': 's', '\x1b[B': 's',
        'a': 'a', 'A': 'a', 'ㅁ': 'a', '\x1b[D': 'a', 'd': 'd', 'D': 'd', 'ㅇ': 'd', '\x1b[C': 'd',
        ' ': ' ', 'q': 'q', 'Q': 'q', 'ㅂ': 'q', 'b': 'b', 'B': 'b', 'ㅠ': 'b'}


def read_keys(fd):
    """Pending key presses as a list of w/s/a/d/space/b/q (accepts capitals, arrow keys and Korean-layout keys)."""
    out = []
    while select.select([fd], [], [], 0)[0]:
        text = os.read(fd, 64).decode('utf-8', 'ignore')
        if not text:
            break
        i = 0
        while i < len(text):
            tok = text[i:i + 3] if text.startswith('\x1b[', i) else text[i]
            i += len(tok)
            if tok in KEYS:
                out.append(KEYS[tok])
    return out


def radar_viz(node):
    """Publisher for gazebo/radar_view.sh (RViz): scan points inside the beam, beam outline, reported range.
    Returns None when visualization_msgs is not available."""
    try:
        from geometry_msgs.msg import Point
        from visualization_msgs.msg import Marker
    except Exception:
        return None
    scan_pub = node.create_publisher(LaserScan, '/aeb/radar_scan', 10)
    fov_pub = node.create_publisher(Marker, '/aeb/radar_fov', 10)

    def publish(msg, half_fov, max_range, sensed):
        cut = LaserScan(header=msg.header, angle_min=msg.angle_min, angle_max=msg.angle_max,
                        angle_increment=msg.angle_increment, time_increment=msg.time_increment,
                        scan_time=msg.scan_time, range_min=msg.range_min, range_max=msg.range_max)
        cut.ranges = [r if abs(math.atan2(math.sin(a), math.cos(a))) <= half_fov and r <= max_range else float('inf')
                      for r, a in ((r, msg.angle_min + i * msg.angle_increment) for i, r in enumerate(msg.ranges))]
        scan_pub.publish(cut)
        for mid, rng, rgb in ((0, max_range, (0.2, 0.9, 0.2)), (1, sensed, (1.0, 0.15, 0.1))):
            m = Marker(type=Marker.LINE_STRIP, id=mid, ns='radar')
            m.header.frame_id = msg.header.frame_id
            m.header.stamp = node.get_clock().now().to_msg()
            m.scale.x = 0.03
            m.color.r, m.color.g, m.color.b, m.color.a = (*rgb, 1.0)
            m.pose.orientation.w = 1.0
            if math.isfinite(rng):
                pts = [(rng * math.cos(a), rng * math.sin(a))
                       for a in (-half_fov + k * 2 * half_fov / 30 for k in range(31))]
                if mid == 0:
                    pts = [(0.0, 0.0)] + pts + [(0.0, 0.0)]
                m.points = [Point(x=x, y=y, z=0.0) for x, y in pts]
            else:
                m.action = Marker.DELETE
            fov_pub.publish(m)
    return publish


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def main(max_seconds=None):
    rclpy.init()
    node = gzcli.sim_node('drive_demo')
    sim = gzcli.sim_clock(node)

    def clock():                                  # simulation time once /clock arrives, wall time before that
        t = sim()
        return t if t > 0 else time.time()

    viz = radar_viz(node)
    pub = node.create_publisher(Twist, '/cmd_vel', 10)
    st = {'beam': None, 'front': None, 'odom': None, 'scan': None}

    def on_scan(m):
        st['scan'] = m
        st['beam'] = cone_distance(m.ranges, m.angle_min, m.angle_increment, HALF_FOV, m.range_min, m.range_max)
        st['front'] = front_distance(m.ranges, m.angle_min, m.angle_increment, HALF_WIDTH, FRONT_OFFSET,
                                     m.range_min, m.range_max)

    def on_odom(m):
        p = m.pose.pose
        st['odom'] = (p.position.x, p.position.y, yaw_of(p.orientation), m.twist.twist.linear.x)

    node.create_subscription(LaserScan, '/scan', on_scan, qos_profile_sensor_data)
    node.create_subscription(Odometry, '/ground_truth/odom', on_odom, qos_profile_sensor_data)
    radar = RadarModel(resolution=0.75, rate_hz=10.0, max_range=5.0)
    out = os.path.join(HERE, '..', 'results')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'drive_log_%s.csv' % time.strftime('%m%d_%H%M%S'))
    f = open(path, 'w', newline='')
    log = csv.writer(f)
    log.writerow(['t', 'mode', 'x', 'y', 'cmd_v', 'speed_mps', 'true_beam_m', 'radar_m', 'front_gap_m', 'ttc_s',
                  'aeb_on', 'aeb_stop', 'contact'])

    v = w = 0.0
    aeb_on, aeb_note, n_aeb, n_contact, in_contact = True, '', 0, 0, False
    kinematic, pose = False, None
    cmd_time, ref, confirmed, checking = 0.0, None, False, False
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    print('이 창을 클릭하고:  w/s 속도   a/d 회전   space 정지   b 제동규칙 켜기/끄기   q 종료   (화살표 키도 됨)')
    print('ROS_DOMAIN_ID=%s' % os.environ.get('ROS_DOMAIN_ID', '0'))
    t0 = last = clock()
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.0)
            for k in read_keys(fd):
                if k == 'w': v, aeb_note = min(V_MAX, round(v + 0.1, 2)), ''
                elif k == 's': v, aeb_note = max(-V_MAX, round(v - 0.1, 2)), ''
                elif k == 'a': w = min(1.6, round(w + W_STEP, 2))
                elif k == 'd': w = max(-1.6, round(w - W_STEP, 2))
                elif k == ' ': v = w = 0.0
                elif k == 'b': aeb_on = not aeb_on
                elif k == 'q': raise KeyboardInterrupt
            wall = time.time()
            now = clock()
            dt, last = max(0.0, min(now - last, 0.5)), now      # simulation seconds since the last pass
            t = now - t0
            od = st['odom']
            speed = v if kinematic else (od[3] if od else 0.0)

            # the study's brake rule on the radar reading
            r = c = float('inf')
            if st['beam'] is not None:
                r = radar.update(t, st['beam'])
                c = ttc(r, speed)
            danger = c < TTC_TH
            aeb_stop = False
            if danger and aeb_on and v > 0.0:
                v, aeb_stop, aeb_note, n_aeb = 0.0, True, ' AEB stop (w = go)', n_aeb + 1
            contact = st['front'] is not None and st['front'] < CONTACT_GAP and abs(speed) > 0.05
            if contact and not in_contact:
                n_contact += 1
            in_contact = contact

            if not kinematic:
                m = Twist()
                m.linear.x, m.angular.z = float(v), float(w)
                pub.publish(m)
                if abs(v) > 0.05 and not confirmed:           # is the robot actually responding?
                    if not checking:
                        checking, ref, cmd_time = True, (od[:2] if od else None), 0.0
                    if ref is None and od is not None:
                        ref = od[:2]
                    cmd_time += dt
                    if od is not None and ref is not None and math.hypot(od[0] - ref[0], od[1] - ref[1]) > 0.03:
                        confirmed = True
                    elif cmd_time > 2.0:               # no odometry at all also counts as "not responding"
                        kinematic, pose = True, (list(od[:3]) if od else list(SPAWN))
                        print('\n로봇이 /cmd_vel 에 반응하지 않아 직접 이동 모드로 바꿉니다.')
                elif abs(v) <= 0.05:
                    checking = False
                xy = od[:2] if od else (float('nan'), float('nan'))
            else:
                if v != 0.0 or w != 0.0:
                    pose[2] += w * dt
                    pose[0] += v * math.cos(pose[2]) * dt
                    pose[1] += v * math.sin(pose[2]) * dt
                    gzcli.set_pose('patrol_bot', pose[0], pose[1], gzcli.ground(pose[0], pose[1]) + 0.05,
                                   yaw=pose[2], wait=False)
                xy = pose[:2]

            if st['beam'] is None:
                line = ' /scan 없음'
            else:
                col = RED if (danger or contact) else (YEL if c < 2 * TTC_TH else GRN)
                line = '%s radar %s true %4.2fm TTC %s%s%s' % (
                    col, ' none ' if math.isinf(r) else '%4.2fm' % r, min(st['beam'], 99.0),
                    '  - ' if math.isinf(c) else '%4.1fs' % c,
                    ' CONTACT' if contact else (' STOP!' if danger else ''), OFF)
            print('\033[2K\rv%+.1f w%+.1f|%+.2f|%s%s%s%s' % (
                v, w, speed, line, aeb_note, '' if aeb_on else ' [rule off]', ' [direct]' if kinematic else ''),
                end='', flush=True)
            log.writerow(['%.2f' % t, 'direct' if kinematic else 'cmd_vel', '%.2f' % xy[0], '%.2f' % xy[1], '%.1f' % v,
                          '%.3f' % speed, '' if st['beam'] is None else '%.3f' % st['beam'],
                          '' if math.isinf(r) else '%.2f' % r, '' if st['front'] is None else '%.3f' % st['front'],
                          '' if math.isinf(c) else '%.2f' % c, int(aeb_on), int(aeb_stop), int(contact)])
            if max_seconds is not None and t > max_seconds:
                break
            if viz and st['scan'] is not None:
                viz(st['scan'], HALF_FOV, radar.max_range, r)
            time.sleep(max(0.0, 0.1 - (time.time() - wall)))
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        pub.publish(Twist())
        f.close()
        print('\n제동 규칙이 세운 횟수 %d, 접촉 %d. 기록: %s' % (n_aeb, n_contact, path))
    return {'aeb': n_aeb, 'contact': n_contact, 'direct': kinematic, 'log': path}


if __name__ == '__main__':
    main()
