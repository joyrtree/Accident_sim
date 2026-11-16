# 확장: 같은 방법을 차량 크기로 (발표의 본 실험이 아님)

선배의 `paldal_parking_night` 월드에 승용차 크기 차량을 올리고, 주차된 차 사이에서 사람 모형이 나오게 한다.
**이 폴더의 파일은 실제 Gazebo에서 실행해 본 적이 없다.** 첫 실행은 눈으로 보면서 확인하고, 안 맞는 곳은 고쳐서 쓴다.

## 무엇이 들어 있나

- `car/aeb_car.sdf`: 4.4 x 1.8 m 차체, 구동 바퀴 4개, 앞범퍼의 가상 LiDAR(전방 180도, 60 m), 위치 출력. 직진 제동 시험용이라 조향은 없다.
- 사람: `dart_out_gz.py`가 몸통·머리로 된 사람 모형을 만들어 통로를 건너게 한다. 걷는 동작은 없고 미끄러지듯 움직인다. 사람 메시를 쓰려면 `--ped-sdf`에 모델 파일 경로를 준다.
- 센서: Gazebo에 차량용 레이더는 없다. 가상 LiDAR에서 차 폭만큼의 진행 통로 안에 들어온 물체까지의 거리를 쓴다 (`aeb_node.py`의 `sensor:=lidar`).
- 제동 규칙: 로봇 실험과 같다. 거리 ÷ 속도가 2.5초보다 작으면 멈춘다.

## 로봇 실험과 다른 점 (발표에서 섞어 쓰지 않는다)

차는 빠르고 길어서 물리가 다르다. 로봇에서는 시야각이 문제였지만, 차 속도에서는 사람이 보이는 각도가 작아 시야 안에 들어온다. 차에서는 **사람이 진행 통로에 들어온 뒤 남은 거리 안에 멈출 수 있는가**가 문제다.

정면에서 만나도록 시점을 맞췄을 때 멈추는 조건:

$$t_d + \frac{v}{2a} < \frac{h + r}{v_p}$$

$v$ 차 속도, $v_p$ 사람 속도, $a$ 감속도, $t_d$ 제동 지연, $h = 1.05$ m 통로 반폭, $r = 0.25$ m 사람 반지름.

### 식으로 낸 예측 (Gazebo 결과를 옆에 적는다)

마른 노면 가정: $a = 7$ m/s², $t_d = 0.3$ s

| 사람 \\ 차 속도 | 5 km/h | 10 km/h | 15 km/h | 20 km/h |
|---|---|---|---|---|
| 일반 보행자 1.00 m/s | 멈춤 | 멈춤 | 멈춤 | 멈춤 |
| 달려 나온 어린이 1.39 m/s | 멈춤 | 멈춤 | 멈춤 | 멈춤 |
| 달리는 성인 2.22 m/s | 멈춤 | 멈춤 | 충돌 | 충돌 |

젖은 노면 가정: $a = 4$ m/s², $t_d = 0.5$ s

| 사람 \\ 차 속도 | 5 km/h | 10 km/h | 15 km/h | 20 km/h |
|---|---|---|---|---|
| 일반 보행자 1.00 m/s | 멈춤 | 멈춤 | 멈춤 | 멈춤 |
| 달려 나온 어린이 1.39 m/s | 멈춤 | 멈춤 | 충돌 | 충돌 |
| 달리는 성인 2.22 m/s | 충돌 | 충돌 | 충돌 | 충돌 |

감속도와 지연은 가정이다. Gazebo 차량의 실제 감속은 바퀴 마찰과 플러그인 한계로 정해지므로, 예측과 다르면 그 차이가 기록할 결과다.

## 순서

```bash
# 터미널 1: 선배 시뮬레이션
source gazebo/common.sh && ros2 launch patrol_gazebo sim.launch.py use_lidar:=true world:=paldal_parking_night_dusk.sdf

# 터미널 2: 차량 올리기 (선배 로봇은 통로 밖으로 옮긴다) + 토픽 연결
source gazebo/common.sh && bash gazebo/car/spawn_car.sh
```

건마다 터미널 3에서 사람을 먼저 대기시키고, 터미널 4에서 차를 출발시킨다. 끝나면 `bash gazebo/car/spawn_car.sh reset`.

```bash
# 터미널 3: 사람 (차 15 km/h = 4.17 m/s, 달려 나온 어린이 1.39 m/s 예시)
python3 gazebo/dart_out_gz.py --vehicle car --ped-speed 1.39 --v-robot 4.17 --head-on --case 1

# 터미널 4: 차 + 제동 규칙
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p sim:=gazebo_car -p sensor:=lidar \
  -p odom_topic:=/model/aeb_car/odometry -p scan_topic:=/aeb_car/scan -p cmd_topic:=/model/aeb_car/cmd_vel \
  -p v_set:=4.17 -p ttc_th:=2.5 -p a_accel:=2.0 -p a_brake:=7.0 -p brake_delay:=0.3 \
  -p half_width:=1.05 -p front_offset:=0.0 -p max_run_s:=40.0
```

속도 환산: 5 km/h = 1.39, 10 km/h = 2.78, 15 km/h = 4.17, 20 km/h = 5.56 m/s. 결과는 `results/gz_dart_runs.csv`.

## 처음 돌릴 때 볼 것

1. 차가 생기자마자 튀거나 가라앉지 않는가. 그러면 `spawn_car.sh`의 높이(z)를 올린다.
2. `ros2 topic hz /aeb_car/scan` 이 20 Hz 근처로 나오는가. 안 나오면 월드에 센서 시스템이 없는 것이니 `use_lidar:=true`를 확인한다.
3. 차가 통로 가운데(y = 50.2)를 똑바로 가는가. 바퀴 네 개가 모두 구동이라 직진만 한다.
4. 사람 모형이 차 사이(x = -27.0, y = 52.4)에 생기는가. 어긋나면 `dart_out_gz.py`의 `CROSS_X`, `PED_Y0`를 맞춘다.
5. 차가 멈출 때 실제 감속이 얼마인가. `results/aeb_log_*.csv`의 속도 기록으로 계산해 위 가정(7 m/s²)과 비교한다.
6. Gazebo 실시간 배율이 1.0 근처인가. 낮으면 사람이 실제보다 빨리 건넌다.
