#!/usr/bin/env bash
# 터미널 2: 경계 케이스를 돌린다. Gazebo(sim.sh)가 켜져 있어야 한다.
#   bash gazebo/run_case.sh 1 A      # 케이스 1, 설계 A 한 건
#   bash gazebo/run_case.sh all      # 10건 x 설계 A, C = 20건 (약 20분)
# 케이스 표와 2D 예측은 gazebo/CASES.md. 결과는 results/gz_dart_runs.csv, results/aeb_runs.csv, results/aeb_log_*.csv
# NOT YET RUN ON A REAL GAZEBO SETUP.
source "$(dirname "$0")/common.sh" || exit 1
cd "$REPO"

#        case  ped(m/s)  robot(m/s)
CASES=( "1 1.00 0.5" "2 1.00 0.6" "3 0.70 0.4" "4 0.70 0.5" "5 1.39 0.7"
        "6 1.39 0.8" "7 2.22 0.6" "8 2.22 0.7" "9 1.00 0.2" "10 1.00 0.8" )

run_one() {   # case design
  local n=$1 d=$2 vp vr fov dmin
  read -r _ vp vr <<<"${CASES[$((n-1))]}"
  case $d in A) fov=60.0; dmin=0.0 ;; C) fov=85.0; dmin=1.6 ;; *) echo "설계는 A 또는 C"; return 1 ;; esac
  echo "===== 케이스 $n, 설계 $d: 사람 $vp m/s, 로봇 $vr m/s ====="
  reset_robot
  python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed "$vp" --v-robot "$vr" --head-on --design "$d" --case "$n" &
  local ped=$!
  sleep 4                                  # 사람 모형이 생기고 대기 상태가 될 때까지
  python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar \
    -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 \
    -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:="$vr" \
    -p radar_half_fov_deg:="$fov" -p d_min:="$dmin"
  # 로봇이 멈춘 뒤에도 사람이 다 건널 때까지 기다린다 (최대 15초)
  for _ in $(seq 30); do kill -0 $ped 2>/dev/null || break; sleep 0.5; done
  kill $ped 2>/dev/null && echo "사람 스크립트가 끝나지 않아 중단함 (로봇이 교차 지점에 못 왔을 수 있음)"
  ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist '{}' >/dev/null
  echo
}

if [ "$1" = all ]; then
  for n in $(seq 1 10); do run_one "$n" A; run_one "$n" C; done
elif [ -n "$1" ]; then
  run_one "$1" "${2:-A}"
else
  sed -n '3,5p' "$0"; exit 1
fi
reset_robot
echo "결과: results/gz_dart_runs.csv (마지막 줄들)"; tail -n 3 results/gz_dart_runs.csv 2>/dev/null
