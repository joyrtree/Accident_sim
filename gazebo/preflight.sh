#!/usr/bin/env bash
# Run once before the cases, with the sim already up. Prints what the other scripts depend on.
source "$(dirname "$0")/common.sh" || exit 1
echo "--- topics the AEB node needs (/scan, /ground_truth/odom, /cmd_vel) ---"
ros2 topic list | grep -E '^/scan$|^/ground_truth/odom$|^/cmd_vel$' || echo "없음: sim.launch.py 를 use_lidar:=true 로 띄웠는지 확인"
echo "--- /scan 각도 범위: 설계 B, C는 좌우 85도(±1.48 rad) 이상이어야 함 ---"
timeout 5 ros2 topic echo /scan --once --field angle_min 2>/dev/null; timeout 5 ros2 topic echo /scan --once --field angle_max 2>/dev/null
echo "--- Gazebo 명령: $GZ_CLI ($GZ_MSGS) ---"
echo "--- set_pose 서비스 (보행자 상자를 옮길 때 씀) ---"
$GZ_CLI service -l | grep "/world/$WORLD/set_pose" || echo "없음: 월드 이름이 $WORLD 가 맞는지 확인"
echo "--- 실시간 배율(RTF): 보행자와 로봇 모두 시뮬레이션 시간을 쓰므로 1.0 미만이어도 결과는 같고 느리게 돌 뿐 ---"
timeout 3 $GZ_CLI topic -e -t "/world/$WORLD/stats" -n 1 2>/dev/null | grep real_time_factor || echo "확인 못 함: Gazebo 창 아래쪽 RTF 값을 눈으로 확인"
