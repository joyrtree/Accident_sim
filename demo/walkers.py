#!/usr/bin/env python3
"""Pedestrians that keep crossing the aisle between parked cars, for driving around by keyboard.

  python3 demo/walkers.py              # 4 people, Ctrl-C to stop (they stay where they are)

Each person walks from the north row of parked cars across the aisle to the south side and back,
at a speed taken from the source cards (0.7 to 2.2 m/s), with a short pause at each end.
They are moved about 10 times a second with the world's set_pose service, so they glide.
Works with Gazebo Harmonic (`gz`) and falls back to Fortress (`ign`).
"""
import shutil
import subprocess
import sys
import time

WORLD = 'paldal_parking_night'
#        name      x      y_north  y_south  speed  start delay
PEOPLE = [('walker_1', -27.0, 53.0, 47.5, 1.39, 0.0),
          ('walker_2', -33.0, 53.0, 47.5, 1.00, 2.0),
          ('walker_3', -42.0, 53.0, 47.5, 0.70, 4.0),
          ('walker_4', -51.0, 53.0, 47.5, 2.22, 1.0)]
PAUSE = 2.0

PERSON = ("<sdf version='1.9'><model name='{n}'><static>false</static><link name='l'><gravity>false</gravity>"
          "<collision name='c'><pose>0 0 0.75 0 0 0</pose><geometry><cylinder><radius>0.25</radius><length>1.5</length></cylinder></geometry></collision>"
          "<visual name='legs'><pose>0 0 0.42 0 0 0</pose><geometry><cylinder><radius>0.17</radius><length>0.84</length></cylinder></geometry>"
          "<material><ambient>0.12 0.14 0.3 1</ambient><diffuse>0.12 0.14 0.3 1</diffuse></material></visual>"
          "<visual name='torso'><pose>0 0 1.14 0 0 0</pose><geometry><cylinder><radius>0.22</radius><length>0.6</length></cylinder></geometry>"
          "<material><ambient>0.85 0.2 0.15 1</ambient><diffuse>0.85 0.2 0.15 1</diffuse><emissive>0.25 0.05 0.04 1</emissive></material></visual>"
          "<visual name='head'><pose>0 0 1.58 0 0 0</pose><geometry><sphere><radius>0.12</radius></sphere></geometry>"
          "<material><ambient>0.9 0.72 0.6 1</ambient><diffuse>0.9 0.72 0.6 1</diffuse></material></visual>"
          "</link></model></sdf>")


def cli():
    """('gz', 'gz.msgs') on Harmonic, ('ign', 'ignition.msgs') on Fortress."""
    for exe, pkg in (('gz', 'gz.msgs'), ('ign', 'ignition.msgs')):
        if shutil.which(exe):
            out = subprocess.run([exe, 'service', '-l'], capture_output=True, text=True).stdout
            if '/world/%s/set_pose' % WORLD in out:
                return exe, pkg
    sys.exit('set_pose 서비스를 찾지 못했습니다. Gazebo(bash gazebo/sim.sh)가 켜져 있는지 확인하세요.')


def main():
    exe, pkg = cli()
    print('using %s service' % exe)
    for n, x, yn, ys, v, _ in PEOPLE:
        subprocess.run(['ros2', 'run', 'ros_gz_sim', 'create', '-world', WORLD, '-name', n,
                        '-string', PERSON.format(n=n), '-x', str(x), '-y', str(yn), '-z', '0.05'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    t0 = time.time()
    print('사람 %d명이 걷기 시작합니다. Ctrl-C로 멈춥니다.' % len(PEOPLE))
    while True:
        t = time.time() - t0
        for n, x, yn, ys, v, delay in PEOPLE:
            walk = (yn - ys) / v
            cycle = 2 * (walk + PAUSE)
            s = (t - delay) % cycle if t > delay else 0.0
            if s < walk:
                y = yn - v * s
            elif s < walk + PAUSE:
                y = ys
            elif s < 2 * walk + PAUSE:
                y = ys + v * (s - walk - PAUSE)
            else:
                y = yn
            req = 'name: "%s" position {x: %f y: %f z: 0.05}' % (n, x, y)
            subprocess.Popen([exe, 'service', '-s', '/world/%s/set_pose' % WORLD, '--reqtype', pkg + '.Pose',
                              '--reptype', pkg + '.Boolean', '--timeout', '300', '--req', req],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.1)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('멈춤')
