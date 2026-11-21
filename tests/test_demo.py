"""Run the keyboard demo loop against a fake ROS and a fake terminal, so plain coding mistakes are caught here.
This does not prove it works in Gazebo: topics, plugins and rendering can only be checked on the real setup."""
import math
import os
import pty
import sys
import threading
import time
import types
import xml.dom.minidom

ROOT = os.path.join(os.path.dirname(__file__), '..')
for d in ('demo', 'gazebo', 'aeb'):
    sys.path.insert(0, os.path.join(ROOT, d))


class _NS(types.SimpleNamespace):
    pass


class _Twist:
    def __init__(self):
        self.linear, self.angular = _NS(x=0.0), _NS(z=0.0)


class _Node:
    def __init__(self):
        self.subs, self.sent = {}, []

    def create_publisher(self, typ, topic, q):
        return _NS(publish=self.sent.append)

    def create_subscription(self, typ, topic, cb, q):
        self.subs[topic] = cb

    def get_clock(self):                      # stands in for simulation time
        return _NS(now=lambda: _NS(nanoseconds=int(time.time() * 1e9), to_msg=lambda: None))


def _fake_ros(node):
    ros = types.ModuleType('rclpy')
    ros.init, ros.ok = (lambda: None), (lambda: True)
    ros.create_node = lambda name, parameter_overrides=None: node
    ros.parameter = _NS(Parameter=lambda name, value=None: (name, value))
    ros.spin_once = lambda n, timeout_sec=0.0: None
    mods = {'rclpy': ros, 'rclpy.parameter': ros.parameter, 'rclpy.qos': _NS(qos_profile_sensor_data=None),
            'geometry_msgs': _NS(), 'geometry_msgs.msg': _NS(Twist=_Twist),
            'nav_msgs': _NS(), 'nav_msgs.msg': _NS(Odometry=object),
            'sensor_msgs': _NS(), 'sensor_msgs.msg': _NS(LaserScan=object)}
    sys.modules.update(mods)


def _scan(dist_ahead):
    n = 121
    ranges = [float('inf')] * n
    ranges[n // 2] = dist_ahead
    return _NS(header=_NS(frame_id='scan'), time_increment=0.0, scan_time=0.1, angle_max=math.pi / 3, ranges=ranges, angle_min=-math.pi / 3, angle_increment=(2 * math.pi / 3) / (n - 1), range_min=0.05, range_max=10.0)


def test_key_parser_accepts_capitals_arrows_and_korean_layout():
    _fake_ros(_Node())
    import drive
    r, w = os.pipe()
    os.write(w, 'wWㅈ\x1b[Aa\x1b[Dxㅇ bq'.encode())
    assert drive.read_keys(r) == ['w', 'w', 'w', 'w', 'a', 'a', 'd', ' ', 'b', 'q']


def test_drive_loop_brakes_on_radar_and_falls_back_to_direct_mode(monkeypatch, tmp_path):
    node = _Node()
    _fake_ros(node)
    import importlib
    import drive
    import gzcli
    importlib.reload(drive)                            # bind to this test's fake ROS
    moves = []
    monkeypatch.setattr(gzcli, 'set_pose', lambda *a, **k: moves.append(a))
    monkeypatch.setattr(gzcli, 'ground', lambda x, y: -0.5)
    monkeypatch.setattr(drive, 'HERE', str(tmp_path))
    master, slave = pty.openpty()
    monkeypatch.setattr(sys, 'stdin', os.fdopen(slave, 'r'))

    def script():
        time.sleep(0.3)
        node.subs['/scan'](_scan(4.6))                 # something 4.6 m ahead: radar reads 4.5 m
        os.write(master, b'www')                       # 0.3 m/s, robot never answers -> direct mode after 2 s
        time.sleep(2.8)
        node.subs['/scan'](_scan(0.6))                 # now 0.6 m ahead: TTC = 0.75/0.3 = 2.5 -> not yet; push speed
        os.write(master, b'w')                         # 0.4 m/s -> TTC 1.9 s -> brake rule stops
        time.sleep(0.8)
        os.write(master, b'q')

    threading.Thread(target=script, daemon=True).start()
    res = drive.main(max_seconds=8)
    assert res['direct'] is True                       # fell back because odometry never moved
    assert len(moves) > 5                              # and actually moved the model
    assert res['aeb'] >= 1                             # the brake rule fired
    assert node.sent[-1].linear.x == 0.0               # last command is a stop
    assert os.path.getsize(res['log']) > 200


def test_actor_and_fallback_models_are_well_formed(monkeypatch):
    import gzcli
    monkeypatch.setattr(gzcli, 'ground', lambda x, y: -0.5)
    import walkers
    for i, p in enumerate(walkers.PEOPLE, 1):
        sdf = walkers.actor_sdf('actor_%d' % i, *p)
        doc = xml.dom.minidom.parseString(sdf)
        times = [float(t.firstChild.data) for t in doc.getElementsByTagName('time')]
        assert times == sorted(times) and len(times) == 5
        assert '"' not in sdf                          # must survive being wrapped in a double-quoted request
    xml.dom.minidom.parseString(walkers.GLIDER.format(n='w'))
