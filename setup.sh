#!/usr/bin/env bash
# 한 번만 실행: 선배 시뮬레이션을 받아 빌드한다 (Ubuntu 22.04 + ROS 2 Humble).
#   bash setup.sh
# 선배 레포(ornithopter-hb/s1_patrol_robot, Jaeung 브랜치)는 75 MB라 이 레포에 복사하지 않고 third_party/ 에 받는다.
set -e
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIM="$REPO/third_party/s1_patrol_robot"
PIN=51ae9cd    # 이 커밋에서 우리 스크립트의 좌표(월드 이름, 출발점, 통로)를 맞췄다

# 아나콘다 파이썬이 ROS 빌드·실행을 가로채지 않게 PATH 에서 뺀다 (ROS Humble 은 /usr/bin/python3 기준)
if [ -n "$CONDA_PREFIX" ] || echo "$PATH" | grep -qi conda; then
  PATH="$(echo "$PATH" | tr ':' '\n' | grep -vi conda | paste -sd ':' -)"; export PATH
  unset CONDA_PREFIX CONDA_DEFAULT_ENV CONDA_PYTHON_EXE CONDA_SHLVL PYTHONHOME
  hash -r
fi
echo "파이썬: $(command -v python3)"
[ -f /opt/ros/humble/setup.bash ] || { echo "ROS 2 Humble 이 없습니다 (/opt/ros/humble). 먼저 설치하세요."; exit 1; }

echo "[1/4] 선배 시뮬레이션 받기 -> third_party/s1_patrol_robot"
if [ ! -d "$SIM/.git" ]; then
  mkdir -p "$REPO/third_party"
  git clone -b Jaeung https://github.com/ornithopter-hb/s1_patrol_robot.git "$SIM"
fi
git -C "$SIM" fetch -q origin Jaeung || true
git -C "$SIM" checkout -q "$PIN"
echo "    선배 레포 커밋: $(git -C "$SIM" log --oneline -1)"

echo "[2/4] Gazebo Harmonic 확인"
# `gz` 명령이 있어도 Gazebo Classic 이나 Fortress 일 수 있다. 선배 로봇의 구동 플러그인은 Harmonic(gz-sim 8) 전용이다.
if ! gz sim --version 2>/dev/null | grep -q "version 8"; then
  echo "    Gazebo Harmonic(gz-sim 8)이 없습니다. 설치합니다."
  echo "    구버전 ros-humble-ros-gz(Fortress)가 깔려 있으면 설치 스크립트가 멈추고 지울 명령을 알려 줍니다."
  echo "    공용 PC라면 지우기 전에 이 PC를 쓰는 사람에게 확인하세요."
  bash "$SIM/autonomous_driving_simulation/scripts/install_gazebo_harmonic.sh"
fi
gz sim --version | head -1
dpkg -s ros-humble-teleop-twist-keyboard >/dev/null 2>&1 || sudo apt-get install -y ros-humble-teleop-twist-keyboard

echo "[3/4] 파이썬 패키지 확인"
python3 -c "import numpy, yaml, catkin_pkg" 2>/dev/null || sudo apt-get install -y python3-numpy python3-yaml python3-catkin-pkg-modules

echo "[4/4] 선배 워크스페이스 빌드"
cd "$SIM/autonomous_driving_simulation/patrol_ws"
set +u; source env.sh
rm -rf build install log            # 이전에 실패한 빌드 흔적 지우기
colcon build --symlink-install --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
echo
echo "완료. 다음: 터미널 1에서  bash gazebo/sim.sh"
