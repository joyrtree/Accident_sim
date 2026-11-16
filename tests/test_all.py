import math
import os
import sqlite3
import struct
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'aeb'))
sys.path.insert(0, os.path.join(ROOT, 'analysis'))

from aeb_core import BRAKE, CRUISE, STOPPED, AebController, front_distance, ttc  # noqa: E402
from bag_brake import find_stop_events, read_topic  # noqa: E402
from model import min_ttc_th, scale_factors, stop_distance, stop_gap  # noqa: E402


def scan_with_wall(x_wall, n=360, angle_min=0.0):
    inc = 2 * math.pi / n
    out = []
    for i in range(n):
        a = angle_min + i * inc
        c = math.cos(a)
        out.append(x_wall / c if c > 0.2 else float('inf'))
    return out, inc


def test_front_distance_both_scan_conventions():
    for amin in (0.0, -math.pi):
        ranges, inc = scan_with_wall(1.0, angle_min=amin)
        assert abs(front_distance(ranges, amin, inc, 0.12, 0.1) - 0.9) < 1e-6


def test_front_distance_ignores_side_objects_and_bad_values():
    n, inc = 360, 2 * math.pi / 360
    ranges = [float('inf')] * n
    ranges[90] = 0.2                    # directly left
    ranges[45] = 0.5                    # y = 0.35, outside corridor
    ranges[0] = float('nan')
    ranges[1] = 0.01                    # below range_min
    assert math.isinf(front_distance(ranges, 0.0, inc, 0.12, 0.0, range_min=0.12))


def test_ttc():
    assert ttc(1.0, 0.5) == 2.0
    assert math.isinf(ttc(1.0, 0.0))


def simulate(v_set, ttc_th, delay, decel, d0=3.0, dt=0.01):
    """Ideal plant: speed tracks command with rate limit `decel`."""
    c = AebController(v_set, ttc_th, a_brake=0.0, brake_delay=delay, a_accel=10.0)
    x, v, t = 0.0, 0.0, 0.0
    while c.state != STOPPED and t < 200:
        cmd = c.step(t, dt, d0 - x, v)
        v = cmd if cmd > v else max(cmd, v - decel * dt)
        x += v * dt
        t += dt
    return c, d0 - x


def test_controller_matches_model():
    v, th, delay, decel = 0.2, 2.0, 0.3, 0.5
    c, gap = simulate(v, th, delay, decel)
    assert c.state == STOPPED
    assert abs(c.d_trigger - v * th) < 0.01
    assert abs(gap - stop_gap(v, th, delay, decel)) < 0.01
    assert c.min_ttc < th


def test_controller_states_and_collision_case():
    c = AebController(0.2, 1.0)
    assert c.state == CRUISE
    c.step(0.0, 0.05, 5.0, 0.0)
    assert c.state == CRUISE and c.v_cmd > 0
    c.step(0.1, 0.05, 0.1, 0.2)
    assert c.state == BRAKE and c.v_cmd == 0.0
    _, gap = simulate(0.2, 0.3, 0.5, 0.2)          # too late: model predicts a hit
    assert gap < 0 and stop_gap(0.2, 0.3, 0.5, 0.2) < 0


def test_model_consistency():
    v, delay, decel, margin = 0.1, 0.25, 0.4, 0.05
    th = min_ttc_th(v, delay, decel, margin, 0.2)
    assert abs(stop_gap(v, th, delay, decel, 0.2) - margin) < 1e-9
    assert abs(stop_distance(0.2, 0.5, 0.2) - 0.2) < 1e-12


def test_scale():
    s = scale_factors(4.5, 50 / 3.6, 0.14, 0.10)
    assert abs(s['time'] - s['length'] / s['speed']) < 1e-12
    assert 0.22 < s['time'] < 0.24
    assert abs(2.0 / s['time'] - 8.64) < 0.05


def cdr_string(s):
    b = s.encode() + b'\0'
    out = struct.pack('<I', len(b)) + b
    return out


def make_odom(vx, frame='odom', child='base_footprint'):
    body = struct.pack('<iI', 1, 2) + cdr_string(frame)
    body += b'\0' * (-len(body) % 4) + cdr_string(child)
    body += b'\0' * (-len(body) % 8)
    body += struct.pack('<7d', *([0.0] * 7)) + struct.pack('<36d', *([0.0] * 36))
    body += struct.pack('<6d', vx, 0, 0, 0, 0, 0.3) + struct.pack('<36d', *([0.0] * 36))
    return b'\x00\x01\x00\x00' + body


def make_twist(vx):
    return b'\x00\x01\x00\x00' + struct.pack('<6d', vx, 0, 0, 0, 0, 0.1)


def test_bag_reader_and_stop_event(tmp_path):
    path = str(tmp_path / 'b.db3')
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE topics(id INTEGER PRIMARY KEY, name TEXT, type TEXT, serialization_format TEXT, offered_qos_profiles TEXT)')
    db.execute('CREATE TABLE messages(id INTEGER PRIMARY KEY, topic_id INTEGER, timestamp INTEGER, data BLOB)')
    db.execute("INSERT INTO topics VALUES (1, '/cmd_vel', 'geometry_msgs/msg/Twist', 'cdr', '')")
    db.execute("INSERT INTO topics VALUES (2, '/odom', 'nav_msgs/msg/Odometry', 'cdr', '')")
    v0, delay, decel, t_stop = 0.10, 0.20, 0.5, 5.0
    t = 0.0
    while t < 9.0:
        cmd = v0 if t < t_stop else 0.0
        db.execute('INSERT INTO messages(topic_id, timestamp, data) VALUES (1, ?, ?)',
                   (int((100 + t) * 1e9), make_twist(cmd)))
        if t < t_stop + delay:
            v = v0
        else:
            v = max(0.0, v0 - decel * (t - t_stop - delay))
        for frame in ('odom', 'odom_long_name'):       # string length must not matter
            pass
        db.execute('INSERT INTO messages(topic_id, timestamp, data) VALUES (2, ?, ?)',
                   (int((100 + t) * 1e9), make_odom(v, 'odom' if int(t) % 2 else 'odom_xx')))
        t += 0.02
    db.commit()
    db.close()

    db = sqlite3.connect(path)
    cmd, odom = read_topic(db, '/cmd_vel'), read_topic(db, '/odom')
    assert read_topic(db, '/scan') == []
    db.close()
    assert abs(cmd[0][1] - v0) < 1e-12 and abs(odom[0][1] - v0) < 1e-12
    events = find_stop_events(cmd, odom)
    assert len(events) == 1
    e = events[0]
    assert abs(e['v0'] - v0) < 1e-6
    assert abs(e['delay'] - (delay + 0.1 * v0 / decel)) < 0.03
    assert abs(e['decel'] - decel) < 0.08
    assert abs(e['dist'] - stop_distance(v0, delay, decel)) < 0.005


def test_cone_sees_side_object_that_corridor_ignores():
    from aeb_core import cone_distance
    n, inc = 360, 2 * math.pi / 360
    for amin in (0.0, -math.pi):
        ranges = [float('inf')] * n
        idx = int(round((math.radians(40) - amin) / inc)) % n      # object 40 deg to the left at 1.5 m
        ranges[idx] = 1.5
        assert math.isinf(front_distance(ranges, amin, inc, 0.15))
        assert abs(cone_distance(ranges, amin, inc, math.radians(60)) - 1.5) < 1e-9
        assert math.isinf(cone_distance(ranges, amin, inc, math.radians(20)))


def test_radar_model_quantizes_and_holds():
    from aeb_core import RadarModel
    r = RadarModel(resolution=0.75, rate_hz=10.0, max_range=6.0)
    assert r.update(0.00, 2.0) == 2.25
    assert r.update(0.05, 1.0) == 2.25            # held until the next radar frame
    assert r.update(0.10, 1.0) == 0.75
    assert math.isinf(r.update(0.20, 7.0))


def test_model_range_error_shifts_design_line():
    base = min_ttc_th(0.5, 0.2, 1.0, 0.1, 0.1)
    assert abs(min_ttc_th(0.5, 0.2, 1.0, 0.1, 0.1, 0.375) - base - 0.375 / 0.5) < 1e-12
    assert abs(stop_gap(0.5, base, 0.2, 1.0, 0.1) - 0.1) < 1e-12


def test_ld2410_parser_handles_split_and_garbage():
    sys.path.insert(0, os.path.join(ROOT, 'radar'))
    from ld2410 import FrameParser, summarize

    def frame(state, mv, st, det):
        d = bytes([0x02, 0xAA]) + struct.pack('<BHBHBH', state, mv, 50, st, 60, det) + b'\x55\x00'
        return b'\xF4\xF3\xF2\xF1' + struct.pack('<H', len(d)) + d + b'\xF8\xF7\xF6\xF5'

    p = FrameParser()
    raw = b'\x00\x11' + frame(1, 300, 0, 300) + frame(2, 0, 225, 225)
    got = p.feed(raw[:9]) + p.feed(raw[9:20]) + p.feed(raw[20:])
    assert [g['state'] for g in got] == [1, 2]
    assert got[0]['moving_cm'] == 300 and got[1]['static_cm'] == 225 and got[1]['detect_cm'] == 225
    s = summarize([(0.0, got[0]), (0.1, got[1]), (0.2, dict(got[1], detect_cm=150))])
    assert abs(s['rate_hz'] - 10.0) < 1e-6 and s['detect_cm']['smallest_step_cm'] == 75
