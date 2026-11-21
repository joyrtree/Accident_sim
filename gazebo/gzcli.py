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
    for exe, pkg in (('gz', 'gz.msgs'), ('ign', 'ignition.msgs')):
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
