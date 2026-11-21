#!/usr/bin/env bash
# 터미널 3 (선택): 레이더 시야각을 RViz 로 본다. 로봇 위에서 내려다본 그림, 앞쪽(+x)이 오른쪽.
#   회색 점: LiDAR 전체 / 주황 점: 레이더 빔(±θ, 최대 거리 안) / 초록 부채꼴: ±θ / 빨간 호: 레이더가 보고한 거리
# 주황·초록·빨강은 run_case.sh 가 도는 동안(aeb_node 가 켜져 있을 때)만 나온다.
source "$(dirname "$0")/common.sh" || exit 1
exec rviz2 -d "$REPO/gazebo/radar.rviz" --ros-args -p use_sim_time:=true
