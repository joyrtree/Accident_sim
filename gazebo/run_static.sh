#!/usr/bin/env bash
# Stage 1 in Gazebo: static obstacle in the aisle, several TTC thresholds.
# Terminal 1 first:  source gazebo/common.sh && ros2 launch patrol_gazebo sim.launch.py use_lidar:=true world:=paldal_parking_night_dusk.sdf
# Terminal 2:        bash gazebo/run_static.sh [speed=0.5] [thresholds="2.0 2.5 3.0 7.0"]
# NOT YET RUN ON A REAL GAZEBO SETUP - written against the team's launch files; check the first run by eye.
source "$(dirname "$0")/common.sh" || exit 1
V=${1:-0.5}; THS=${2:-"2.0 2.5 3.0 7.0"}
spawn_box aeb_box "$(python3 -c "print($SPAWN_X + 12.0 + 0.10 + 0.25)")" "$SPAWN_Y" 0.5 0.6
sleep 3
for TH in $THS; do
  echo "=== v=$V ttc_th=$TH ==="
  reset_robot
  python3 "$REPO/aeb/aeb_node.py" --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar \
    -p odom_topic:=/ground_truth/odom -p v_set:="$V" -p ttc_th:="$TH" \
    -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p radar_half_fov_deg:=60.0 \
    -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0
done
echo "결과: $REPO/results/aeb_runs.csv  (2D 결과와 비교: stop_gap, result)"
