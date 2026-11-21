# Shared settings for the Gazebo runs. Source this file; do not execute it.
# 아나콘다 파이썬이 ROS 빌드·실행을 가로채지 않게 PATH 에서 뺀다 (ROS Humble 은 /usr/bin/python3 기준)
if [ -n "$CONDA_PREFIX" ] || echo "$PATH" | grep -qi conda; then
  PATH="$(echo "$PATH" | tr ':' '\n' | grep -vi conda | paste -sd ':' -)"; export PATH
  unset CONDA_PREFIX CONDA_DEFAULT_ENV CONDA_PYTHON_EXE CONDA_SHLVL PYTHONHOME
  hash -r
fi
# S1_ROOT must point at the team repo's autonomous_driving_simulation folder.
_here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -z "$S1_ROOT" ]; then                      # setup.sh 가 받은 곳을 먼저 찾고, 없으면 예전 위치
  if [ -d "$_here/third_party/s1_patrol_robot/autonomous_driving_simulation" ]; then
    S1_ROOT="$_here/third_party/s1_patrol_robot/autonomous_driving_simulation"
  else
    S1_ROOT="$HOME/projects/s1_patrol_robot/autonomous_driving_simulation"
  fi
fi
if [ ! -f "$S1_ROOT/patrol_ws/env.sh" ]; then
  echo "선배 시뮬레이션을 찾지 못했습니다 ($S1_ROOT). 레포 맨 위에서 bash setup.sh 를 먼저 실행하세요." >&2
  return 1 2>/dev/null || exit 1
fi
source "$S1_ROOT/patrol_ws/env.sh"            # ROS_DOMAIN_ID=42, GZ_PARTITION=patrol_sim, ROS + workspace
export S1_ROOT
# Gazebo Fortress(ign gazebo 6)는 ign 명령과 ignition.msgs, Garden 이후는 gz 명령과 gz.msgs 를 쓴다.
# Fortress PC 의 /usr/bin/gz 는 Gazebo Classic 것이라 gz service/topic 이 없다. ign 이 있으면 ign 을 쓴다.
if command -v ign >/dev/null 2>&1; then GZ_CLI=ign; GZ_MSGS=ignition.msgs; else GZ_CLI=gz; GZ_MSGS=gz.msgs; fi
export GZ_CLI GZ_MSGS
REPO="$_here"
WORLD=paldal_parking_night                      # <world name> in every paldal_parking_night*.sdf
SPAWN_X=-34.3; SPAWN_Y=50.2                     # team spawn point: centre of the middle east-west aisle

gz_set_pose() {   # name x y z yaw
  python3 - "$@" <<'PY'
import math, os, subprocess, sys
name, x, y, z, yaw = sys.argv[1], *map(float, sys.argv[2:6])
req = ('name: "%s" position {x: %f y: %f z: %f} orientation {x: 0 y: 0 z: %f w: %f}'
       % (name, x, y, z, math.sin(yaw / 2), math.cos(yaw / 2)))
cli, msgs = os.environ['GZ_CLI'], os.environ['GZ_MSGS']
subprocess.run([cli, 'service', '-s', '/world/paldal_parking_night/set_pose', '--reqtype', msgs + '.Pose',
                '--reptype', msgs + '.Boolean', '--timeout', '3000', '--req', req], check=False)
PY
}

terrain_z() {     # x y  -> ground height from the team's terrain model (0 if unavailable)
  python3 - "$1" "$2" <<'PY'
import os, sys
from pathlib import Path
scene = Path(os.environ['S1_ROOT']) / 'scene'
sys.path.insert(0, str(scene))
try:
    import yaml
    from builder.terrain import Terrain
    d = scene / 'paldal_parking'
    t = Terrain.load(d, yaml.safe_load((d / 'scene.yaml').read_text()).get('terrain'))
    print('%.3f' % t.z(float(sys.argv[1]), float(sys.argv[2])))
except Exception as e:
    print('0.0'); print('terrain unavailable: %s' % e, file=sys.stderr)
PY
}

reset_robot() {   # put the robot back on the spawn point, facing east, and wait for it to settle
  gz_set_pose patrol_bot "$SPAWN_X" "$SPAWN_Y" "$(python3 -c "print($(terrain_z $SPAWN_X $SPAWN_Y) + 0.05)")" 0.0
  sleep 2
}

spawn_box() {     # name x y size_xy height  (dynamic, so it settles on the terrain)
  local z; z=$(python3 -c "print($(terrain_z "$2" "$3") + $5 / 2 + 0.05)")
  ros2 run ros_gz_sim create -world "$WORLD" -name "$1" -x "$2" -y "$3" -z "$z" -string \
"<sdf version='1.9'><model name='$1'><link name='l'><inertial><mass>20</mass></inertial>\
<collision name='c'><geometry><box><size>$4 $4 $5</size></box></geometry></collision>\
<visual name='v'><geometry><box><size>$4 $4 $5</size></box></geometry>\
<material><ambient>0.85 0.2 0.2 1</ambient><diffuse>0.85 0.2 0.2 1</diffuse><emissive>0.3 0.05 0.05 1</emissive></material></visual>\
</link></model></sdf>"
}
