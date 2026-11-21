# Gazebo에서 돌릴 경계 10건

2D 계산에서 결과가 바뀌는 경계 칸만 골랐다. 목적은 2D 예측이 3D에서도 맞는지 확인하는 것이다.
**이 폴더의 스크립트는 실제 Gazebo에서 실행해 본 적이 없다.** 첫 실행은 눈으로 보면서 확인하고, 안 맞는 부분은 고쳐서 쓴다.

## Gazebo 안에서 무엇이 무엇인가

- 지도: 선배가 만든 `paldal_parking_night` 월드 그대로.
- 사람: 다리·몸통·머리로 된 사람 모형이다. 스크립트가 1초에 약 10번 위치를 옮긴다. 걷는 동작은 없고 미끄러지듯 움직인다.
- 레이더: Gazebo에 LD2410 레이더는 없다. 시뮬레이션의 가상 LiDAR(`/scan`, `use_lidar:=true`)를 받아 좌우 60도 안에서 가장 가까운 거리만 남기고 0.75 m 단위로 끊어, 레이더처럼 보이게 만든 값이다 (`aeb/aeb_node.py`).
- 설계 C의 측면 센서: 같은 방식으로 각도만 좌우 85도로 넓힌 것이다.

## 순서

```bash
bash setup.sh                  # 한 번만
bash gazebo/sim.sh             # 터미널 1
bash gazebo/preflight.sh       # 터미널 2
bash gazebo/run_case.sh 1 A    # 한 건 (아래 표의 번호, 설계 A 또는 C)
bash gazebo/run_case.sh all    # 20건
```

`run_case.sh`가 로봇을 출발점에 돌려놓고, 사람을 대기시키고, 로봇을 출발시키는 것까지 한다. 아래 '명령' 절은 같은 일을 손으로 할 때의 명령이다.

| # | 사람 (m/s) | 로봇 (m/s) | 2D 예측: 설계 A | 2D 예측: 설계 C | Gazebo A | Gazebo C |
|---|---|---|---|---|---|---|
| 1 | 1.00 | 0.5 | 충돌 | 없음 | | |
| 2 | 1.00 | 0.6 | 없음 | 없음 | | |
| 3 | 0.70 | 0.4 | 충돌 | 없음 | | |
| 4 | 0.70 | 0.5 | 없음 | 없음 | | |
| 5 | 1.39 | 0.7 | 충돌 | 없음 | | |
| 6 | 1.39 | 0.8 | 없음 | 없음 | | |
| 7 | 2.22 | 0.6 | 충돌 | 없음 | | |
| 8 | 2.22 | 0.7 | 충돌 | 충돌 | | |
| 9 | 1.00 | 0.2 | 충돌 | 없음 | | |
| 10 | 1.00 | 0.8 | 없음 | 없음 | | |

예측의 '충돌'은 정면 충돌이다. 결과는 `results/gz_dart_runs.csv`의 `outcome` 열에 쌓인다.

## 명령

### 1. 사람 1.00 m/s, 로봇 0.5 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.5 --head-on --design A --case 1    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.5 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.5 --head-on --design C --case 1    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.5 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 2. 사람 1.00 m/s, 로봇 0.6 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.6 --head-on --design A --case 2    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.6 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.6 --head-on --design C --case 2    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.6 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 3. 사람 0.70 m/s, 로봇 0.4 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 0.70 --v-robot 0.4 --head-on --design A --case 3    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.4 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 0.70 --v-robot 0.4 --head-on --design C --case 3    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.4 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 4. 사람 0.70 m/s, 로봇 0.5 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 0.70 --v-robot 0.5 --head-on --design A --case 4    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.5 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 0.70 --v-robot 0.5 --head-on --design C --case 4    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.5 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 5. 사람 1.39 m/s, 로봇 0.7 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.39 --v-robot 0.7 --head-on --design A --case 5    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.7 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.39 --v-robot 0.7 --head-on --design C --case 5    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.7 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 6. 사람 1.39 m/s, 로봇 0.8 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.39 --v-robot 0.8 --head-on --design A --case 6    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.8 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.39 --v-robot 0.8 --head-on --design C --case 6    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.8 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 7. 사람 2.22 m/s, 로봇 0.6 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 2.22 --v-robot 0.6 --head-on --design A --case 7    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.6 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 2.22 --v-robot 0.6 --head-on --design C --case 7    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.6 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 8. 사람 2.22 m/s, 로봇 0.7 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 2.22 --v-robot 0.7 --head-on --design A --case 8    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.7 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 2.22 --v-robot 0.7 --head-on --design C --case 8    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.7 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 9. 사람 1.00 m/s, 로봇 0.2 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.2 --head-on --design A --case 9    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.2 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.2 --head-on --design C --case 9    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.2 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

### 10. 사람 1.00 m/s, 로봇 0.8 m/s
```bash
# 설계 A
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.8 --head-on --design A --case 10    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.8 -p radar_half_fov_deg:=60.0 -p d_min:=0.0    # 터미널 2
# 설계 C
python3 gazebo/dart_out_gz.py --vehicle robot --ped-speed 1.00 --v-robot 0.8 --head-on --design C --case 10    # 터미널 3
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_paldal -p sensor:=radar -p odom_topic:=/ground_truth/odom -p ttc_th:=2.5 -p radar_hz:=10.0 -p radar_res:=0.75 -p radar_max:=5.0 -p half_width:=0.15 -p front_offset:=0.10 -p max_run_s:=60.0 -p v_set:=0.8 -p radar_half_fov_deg:=85.0 -p d_min:=1.6    # 터미널 2
```

## 처음 돌릴 때 볼 것

1. 사람 모형이 차 사이(x = -27.0, y = 52.4)에 생기는가. 위치가 어긋나면 `dart_out_gz.py`의 `CROSS_X`, `PED_Y0`를 지도에 맞춘다.
2. 로봇이 통로 가운데(y = 50.2)를 동쪽으로 직진하는가.
3. 사람 모형이 움직이기 시작하는 순간이 '정면에서 만나는' 시점처럼 보이는가.
4. Gazebo 실시간 배율이 1.0 근처인가. 낮으면 사람 모형이 실제보다 빨리 건넌다.
5. 설계 C에서 주차된 차 때문에 출발하자마자 멈추지 않는가. 멈추면 `d_min`을 0.0으로 두고 설계 B로 기록한다.
