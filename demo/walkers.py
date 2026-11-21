#!/usr/bin/env python3
"""People who keep crossing the aisle between parked cars.

  python3 demo/walkers.py            # animated walking people (Gazebo actors); returns once they are spawned
  python3 demo/walkers.py --glide    # fallback: simple figures moved by this script (keeps running, Ctrl-C to stop)
  python3 demo/walkers.py --remove   # take the people out again

Default mode spawns Gazebo actors: a skinned human mesh with a walking animation that follows a looping
trajectory (out of the gap between parked cars, across the aisle, turn, back). The mesh is downloaded once
from Gazebo Fuel (Mingfei/actor, walk.dae), so the PC needs internet the first time; it can take up to a minute
before the people appear. Actors have no collision body: the robot's ray sensor sees them (it renders the
scene), but the robot can drive through them. Speeds come from the source cards (0.7 to 2.2 m/s).
"""
import math
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gazebo'))
import gzcli  # noqa: E402

WORLD = gzcli.WORLD
# All four come out ahead of the robot (it starts at x = -34.3 facing east), next to parked cars on the north side.
# Speeds are the documented ones from the faster half: hurried walk 1.39 (5 km/h) and running 2.22 (8 km/h),
# plus one ordinary walker at 1.0. `--speed 1.5` multiplies them (then they are no longer the documented values).
#          x     y_north y_south speed  start delay [s]
PEOPLE = [(-27.0, 53.0, 47.5, 1.39, 0.0),
          (-24.5, 53.0, 47.5, 2.22, 1.5),
          (-17.0, 53.0, 47.5, 1.00, 0.5),
          (-14.5, 53.0, 47.5, 1.39, 3.0)]
LEFTOVERS = ['walker_1', 'walker_2', 'walker_3', 'walker_4', 'pedestrian', 'ped_box', 'stand_adult', 'stand_child']
PAUSE = 1.0
WALK_DAE = 'https://fuel.gazebosim.org/1.0/Mingfei/models/actor/tip/files/meshes/walk.dae'
K = 1.0                                     # speed multiplier (--speed)
HIP = 1.0                                   # the skin's origin is at hip height


def actor_sdf(name, x, yn, ys, v, delay):
    walk = (yn - ys) / v
    zn, zs = gzcli.ground(x, yn) + HIP, gzcli.ground(x, ys) + HIP
    S, N = -math.pi / 2, math.pi / 2        # facing south / north
    pts = [(0.0, yn, zn, S), (walk, ys, zs, S), (walk + PAUSE, ys, zs, N),
           (2 * walk + PAUSE, yn, zn, N), (2 * walk + 2 * PAUSE, yn, zn, N + math.pi)]
    wps = ''.join("<waypoint><time>%.2f</time><pose>%.2f %.2f %.3f 0 0 %.4f</pose></waypoint>" % (t, x, y, z, yaw)
                  for t, y, z, yaw in pts)
    return ("<sdf version='1.9'><actor name='%s'>"
            "<skin><filename>%s</filename><scale>1.0</scale></skin>"
            "<animation name='walk'><filename>%s</filename><interpolate_x>true</interpolate_x></animation>"
            "<script><loop>true</loop><delay_start>%.1f</delay_start><auto_start>true</auto_start>"
            "<trajectory id='0' type='walk' tension='0.6'>%s</trajectory></script>"
            "</actor></sdf>" % (name, WALK_DAE, WALK_DAE, delay, wps))


GLIDER = ("<sdf version='1.9'><model name='{n}'><link name='l'><gravity>false</gravity>"
          "<collision name='c'><pose>0 0 0.75 0 0 0</pose><geometry><cylinder><radius>0.25</radius><length>1.5</length></cylinder></geometry></collision>"
          "<visual name='legs'><pose>0 0 0.42 0 0 0</pose><geometry><cylinder><radius>0.17</radius><length>0.84</length></cylinder></geometry>"
          "<material><ambient>0.12 0.14 0.3 1</ambient><diffuse>0.12 0.14 0.3 1</diffuse></material></visual>"
          "<visual name='torso'><pose>0 0 1.14 0 0 0</pose><geometry><cylinder><radius>0.22</radius><length>0.6</length></cylinder></geometry>"
          "<material><ambient>0.85 0.2 0.15 1</ambient><diffuse>0.85 0.2 0.15 1</diffuse></material></visual>"
          "<visual name='head'><pose>0 0 1.58 0 0 0</pose><geometry><sphere><radius>0.12</radius></sphere></geometry>"
          "<material><ambient>0.9 0.72 0.6 1</ambient><diffuse>0.9 0.72 0.6 1</diffuse></material></visual>"
          "</link></model></sdf>")


def remove_all():
    """Take out people from earlier runs. Models that cannot be removed are moved far below the ground instead."""
    for i in range(1, 5):
        gzcli.remove('person_%d' % i, 'ACTOR')
        gzcli.remove('actor_%d' % i, 'ACTOR')
    for name in LEFTOVERS:
        if not gzcli.remove(name, 'MODEL'):
            pass
        try:
            gzcli.set_pose(name, -60.0, 70.0, -100.0)      # harmless if the model is already gone
        except Exception:
            pass


def glide():
    for i, (x, yn, ys, v, _) in enumerate(PEOPLE, 1):
        gzcli.create(GLIDER.format(n='glider_%d' % i), 'glider_%d' % i)
    import rclpy
    rclpy.init()
    node = gzcli.sim_node('walkers')
    sim = gzcli.sim_clock(node)
    while sim() <= 0:                          # wait for /clock
        rclpy.spin_once(node, timeout_sec=0.1)
    t0 = sim()
    print('단순 모형 %d명이 움직입니다 (걷는 동작 없음). Ctrl-C로 멈춥니다.' % len(PEOPLE))
    while True:
        rclpy.spin_once(node, timeout_sec=0.0)
        t = sim() - t0                          # simulation time: keeps pace with the robot when Gazebo runs slow
        for i, (x, yn, ys, v, delay) in enumerate(PEOPLE, 1):
            v *= K
            walk = (yn - ys) / v
            s = (t - delay) % (2 * (walk + PAUSE)) if t > delay else 0.0
            y = (yn - v * s if s < walk else ys if s < walk + PAUSE
                 else ys + v * (s - walk - PAUSE) if s < 2 * walk + PAUSE else yn)
            gzcli.set_pose('glider_%d' % i, x, y, gzcli.ground(x, y) + 0.02, wait=False)
        time.sleep(0.1)


def main():
    global K
    if '--speed' in sys.argv:
        K = float(sys.argv[sys.argv.index('--speed') + 1])
        print('사람 속도를 %.1f배로 합니다. 문서에서 뽑은 속도가 아니게 되므로 결과 기록에는 쓰지 않습니다.' % K)
    if gzcli.detect()[0] is None:
        sys.exit('Gazebo를 찾지 못했습니다. 다른 터미널에서 bash gazebo/sim.sh 를 먼저 켜세요.')
    if '--remove' in sys.argv:
        remove_all()
        return
    if '--glide' in sys.argv:
        remove_all()
        try:
            glide()
        except KeyboardInterrupt:
            pass
        return
    remove_all()                              # leftovers from an earlier run
    time.sleep(0.5)
    for i, (x, yn, ys, v, delay) in enumerate(PEOPLE, 1):
        gzcli.create(actor_sdf('person_%d' % i, x, yn, ys, v * K, delay), 'person_%d' % i)
    print('걷는 사람 %d명을 요청했습니다. 처음에는 사람 모델을 내려받느라 1분쯤 걸릴 수 있습니다.' % len(PEOPLE))
    print('2분이 지나도 안 보이면 q 로 끄고: bash demo/drive.sh --glide')


if __name__ == '__main__':
    main()
