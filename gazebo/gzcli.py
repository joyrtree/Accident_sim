"""Gazebo command-line helper that works on Harmonic (`gz`, gz.msgs) and Fortress (`ign`, ignition.msgs)."""
import math
import shutil
import subprocess

WORLD = 'paldal_parking_night'
_cached = None


def detect(world=WORLD):
    """Return (exe, msg_package) for the running simulation, or (None, None) if no set_pose service is found."""
    global _cached
    if _cached:
        return _cached
    # ign first: on a Fortress PC /usr/bin/gz is Gazebo Classic's tool and has no `service` (found on the club PC)
    for exe, pkg in (('ign', 'ignition.msgs'), ('gz', 'gz.msgs')):
        if shutil.which(exe):
            try:
                out = subprocess.run([exe, 'service', '-l'], capture_output=True, text=True, timeout=10).stdout
            except Exception:
                continue
            if '/world/%s/set_pose' % world in out:
                _cached = (exe, pkg)
                return _cached
    return None, None


def set_pose(name, x, y, z, yaw=0.0, pitch=0.0, wait=True, world=WORLD):
    exe, pkg = detect(world)
    if exe is None:
        raise RuntimeError('set_pose 서비스를 찾지 못했습니다. bash gazebo/sim.sh 가 켜져 있는지 확인하세요.')
    cy, sy, cp, sp = math.cos(yaw / 2), math.sin(yaw / 2), math.cos(pitch / 2), math.sin(pitch / 2)
    req = ('name: "%s" position {x: %f y: %f z: %f} orientation {x: %f y: %f z: %f w: %f}'
           % (name, x, y, z, -sy * sp, cy * sp, sy * cp, cy * cp))
    cmd = [exe, 'service', '-s', '/world/%s/set_pose' % world, '--reqtype', pkg + '.Pose',
           '--reptype', pkg + '.Boolean', '--timeout', '1000', '--req', req]
    if wait:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


_terrain = None


def ground(x, y):
    """Ground height [m] at (x, y) from the senior's terrain model (the lot sits about 0.5 m below z = 0)."""
    global _terrain
    if _terrain is None:
        try:
            import os, sys
            from pathlib import Path
            here = Path(__file__).resolve().parent.parent
            root = os.environ.get('S1_ROOT') or str(here / 'third_party' / 's1_patrol_robot' / 'autonomous_driving_simulation')
            scene = Path(root) / 'scene'
            sys.path.insert(0, str(scene))
            import yaml
            from builder.terrain import Terrain
            d = scene / 'paldal_parking'
            t = Terrain.load(d, yaml.safe_load((d / 'scene.yaml').read_text()).get('terrain'))
            _terrain = t.z
        except Exception as e:
            print('지형 모델을 못 읽어 통로 평균 높이(-0.5 m)를 씁니다: %s' % e)
            _terrain = lambda x, y: -0.5
    return _terrain(x, y)


def _call(service, reqtype, req, timeout=5000, world=WORLD):
    exe, pkg = detect(world)
    if exe is None:
        raise RuntimeError('Gazebo 서비스를 찾지 못했습니다. bash gazebo/sim.sh 가 켜져 있는지 확인하세요.')
    r = subprocess.run([exe, 'service', '-s', '/world/%s/%s' % (world, service), '--reqtype', '%s.%s' % (pkg, reqtype),
                        '--reptype', pkg + '.Boolean', '--timeout', str(timeout), '--req', req],
                       capture_output=True, text=True)
    return 'true' in r.stdout.lower()


def create(sdf, name, world=WORLD):
    """Spawn a model or actor from an SDF string (use single quotes inside the SDF). True if Gazebo accepted it."""
    return _call('create', 'EntityFactory', 'sdf: "%s" name: "%s" allow_renaming: false' % (sdf.replace('"', "'"), name))


def remove(name, kind='MODEL', world=WORLD):
    return _call('remove', 'Entity', 'name: "%s" type: %s' % (name, kind), timeout=2000)


def sim_clock(node):
    """Function returning simulation time [s] for a node created with use_sim_time (0.0 until /clock arrives)."""
    return lambda: node.get_clock().now().nanoseconds * 1e-9


def sim_node(name):
    """ROS node on simulation time. The club PC runs at a real-time factor of 0.4-0.5, so anything that must keep
    pace with the robot or the people (who move on sim time) has to use this clock, not the wall clock."""
    import rclpy
    import rclpy.parameter
    return rclpy.create_node(name, parameter_overrides=[rclpy.parameter.Parameter('use_sim_time', value=True)])
