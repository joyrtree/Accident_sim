# 키보드로 몰면서 레이더 값 보기

터미널 4개. 모든 터미널에서 먼저 `conda deactivate` 후 레포 폴더(`cd ~/Japan_presentation_project`)로 간다.

| 터미널 | 명령 | 하는 일 |
|---|---|---|
| 1 | `bash gazebo/sim.sh` | Gazebo + 선배 맵 + 로봇 (켜 둔다) |
| 2 | `source gazebo/common.sh && python3 demo/walkers.py` | 사람 4명이 차 사이로 통로를 계속 건넌다 |
| 3 | `source gazebo/common.sh && python3 demo/radar_view.py` | 레이더가 보는 거리, 속도, TTC, 정지 판단을 실시간 표시 |
| 4 | `source gazebo/common.sh && ros2 run teleop_twist_keyboard teleop_twist_keyboard` | 키보드 조종 (이 창을 클릭한 상태에서 `i` 전진, `,` 후진, `j` `l` 회전, `k` 정지, `z` 속도 낮춤) |

`teleop_twist_keyboard`가 없다고 나오면 `sudo apt install ros-humble-teleop-twist-keyboard`.
키보드 조종 기본 속도(0.5 m/s)는 로봇에게 빠르다. `z`를 몇 번 눌러 0.3 m/s 근처로 낮춘다.

레이더 표시: 초록은 여유, 노랑은 TTC 5초 이내, 빨강은 TTC 2.5초 이내(우리 규칙이면 멈춰야 하는 순간).
"실제"는 Gazebo 광선 센서가 잰 진짜 최단 거리, "레이더"는 그것을 LD2410처럼 0.75 m 단위·10 Hz로 바꾼 값이다. 실물 로봇에는 LiDAR가 없다. 광선 센서는 Gazebo에 레이더가 없어서 거리 기하만 흉내 내는 용도다.
기록은 `results/drive_log_*.csv`에 남는다.

해 볼 것: 사람이 차 사이에서 나올 때 천천히(0.2 m/s) 다가가 본다. 사람이 거의 옆에 올 때까지 레이더가 못 잡는 순간이 보이면, 그게 발표의 시야각 결과다.

## 로봇이 안 움직이면

1. 터미널 4에서 `source gazebo/common.sh`를 했는지 확인한다. 안 하면 다른 ROS 도메인으로 명령이 가서 로봇이 못 받는다.
2. `ros2 topic echo /ground_truth/odom --once`가 나오는지 본다.
3. Gazebo 터미널 로그에 `ign gazebo`나 `--force-version 6`이 보이면 이 PC의 Gazebo가 구버전(Fortress)이다. 선배 로봇의 구동 플러그인은 Harmonic용이라 Fortress에서는 로봇이 움직이지 않는다. Harmonic을 설치해야 한다 (루트 README 참고).
