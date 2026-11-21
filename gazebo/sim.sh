#!/usr/bin/env bash
# 터미널 1: 선배 맵 + 순찰 로봇 + 가상 LiDAR 로 Gazebo 띄우기. 이 터미널은 켜 둔다.
source "$(dirname "$0")/common.sh" || exit 1
exec ros2 launch patrol_gazebo sim.launch.py use_lidar:=true world:=paldal_parking_night_dusk.sdf
