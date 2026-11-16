# Japan_presentation_project

2026 Future Vehicle Global Leadership Program (나고야, 11/25~28) 팀 세미나 발표 준비 레포.
Automotive Design & Development Digital Innovation Expo 2팀.

## 주제

**실물 센서 → 센서 모델 → 가상 설계**: 우리 스터디의 순찰 로봇([s1_patrol_robot](https://github.com/ornithopter-hb/s1_patrol_robot))에 달린
24GHz 레이더(HLK-LD2410)의 실제 특성을 재서 시뮬레이터에 넣고, 실차가 완성되기 전에 아주대 팔달관 주차장 디지털 트윈에서
자동 긴급제동(AEB)의 TTC 임계값을 먼저 설계한다. 박람회의 MBD·가상 검증 흐름을 축소해서 직접 해 본 것.

| 단계 | 하는 일 | 실물/가상 | 코드 | 결과물 |
|---|---|---|---|---|
| 1. 센서 실측 | 실제 레이더의 갱신 주기·거리 단위 측정 | **실물** | `radar/log_radar.py` | `radar_walk.csv`, 측정값 |
| 2. 설계 | 정지거리 모델로 (속도 × TTC 임계값) 설계 차트 | 계산 | `analysis/sweep_plot.py` | `results/aeb_design_chart.png` |
| 3. 가상 검증 | 주차장 디지털 트윈에서 AEB 노드 실행 | **Gazebo** | `aeb/aeb_node.py` | `results/aeb_runs.csv`, 캡처 |
| 4. 제동 실측 (선택) | 터틀봇 bag에서 소형 로봇 제동 지연·감속도 참고값 | 실물(다른 로봇) | `analysis/bag_brake.py` | `results/brake_response.png` |

실차 상태(2026-11-16): 레이더·IMU 배선과 데이터 수신(`read_sensors.py`)까지 확인. 구동·제동은 아직 실차에서 하지 않았다.

## 지금까지 나온 결과 (2026-11-16)

`sim2d/run_sim.py` 로 돌린 **2D 시뮬레이션** 결과다. 팔달관 주차장 지도(드론 측량 기반 점유 지도 + 주차 차량 배치)를
그대로 가져와, ROS 노드와 같은 AEB·레이더 모델 코드로 통로 한가운데 0.5 m 장애물에 접근시켰다. Gazebo나 실차 주행이 아니다.

![design chart](results/sim2d_design_chart.png)
![scene](results/sim2d_scene_runs.png)

- 이상적인 거리 센서라면 TTC 임계값 1.0~1.5 s 부터 어느 속도에서나 여유 0.3 m 를 남기고 선다.
- 레이더 모델(±60°, 0.75 m 단위, 5 m)에서는 쓸 수 있는 임계값 구간이 위아래로 좁아진다.
  - 아래쪽: 거리가 0.75 m 단위로만 보여서 임계값을 더 크게 잡아야 한다 (0.5 m/s 에서 2.0 s 이상).
  - 위쪽: 빔이 넓어 통로 옆 주차 차량(레이더 값 2.25 m)에 먼저 반응한다. 0.5 m/s 에서 4.0 s 를 넘기면 장애물 11 m 앞에서 서 버린다.
- 순항 속도 0.5 m/s 의 사용 가능 구간은 2.0~4.0 s, 최고 속도 0.8 m/s 에서는 1.0~2.5 s. 0.4~0.8 m/s 전체에서 통하는 값은 2.5 s.
- 가정한 값: 레이더 갱신 10 Hz, 명령 지연 0.1 s. 레이더 사양은 LD2410C 매뉴얼 값, 가속 한계 1.0 m/s² 는 팀 시뮬레이션 설정값.
  레이더가 빔 안의 가장 가까운 물체 하나만 알려준다고 본 것도 가정이다. `radar/log_radar.py` 실측으로 바꿔야 한다.

다시 만들기: `python3 sim2d/run_sim.py` (약 9분). 숫자 전체는 `results/sim2d_sweep.csv`, `results/sim2d_summary.json`.

## 실행

### 1. 레이더 실측 (로봇의 라즈베리파이에서)
```bash
python3 radar/log_radar.py --seconds 30 --out radar_walk.csv   # 5 m 앞에서 센서 쪽으로 천천히 걸어오기
```
출력의 `rate_hz`(갱신 주기)와 `smallest_step_cm`(거리 단위)가 아래 단계에 넣을 값이다.
지금 코드의 기본값(10 Hz, 0.75 m, ±60°, 6 m)은 **측정 전 임시값**이다.

### 2. 설계 차트
```bash
python3 analysis/sweep_plot.py --delay 0.2 --decel 1.0 --margin 0.3 --sensor-hz <측정> --range-res <측정 m>
python3 analysis/sweep_plot.py ... --range-res 0        # 이상적인 센서와 비교
```
레이더는 거리를 굵은 단위로 늦게 알려주므로, 같은 여유거리를 남기려면 TTC 임계값을 더 크게 잡아야 한다. 이 차이가 설계 포인트다.

### 3. Gazebo 검증 (아주대 팔달관 주차장, Gazebo Harmonic + Humble)
실차에는 LiDAR가 없다. 시뮬레이션의 가상 LiDAR는 **주변 형상의 정답값**으로만 쓰고, AEB에는 그것을 레이더 모델
(넓은 빔, 굵은 거리 단위, 느린 갱신)에 통과시킨 값만 들어간다.
```bash
# 터미널 1
source ~/projects/s1_patrol_robot/autonomous_driving_simulation/patrol_ws/env.sh
ros2 launch patrol_gazebo sim.launch.py use_lidar:=true world:=paldal_parking_night_dusk.sdf
# Gazebo 창에서 통로 앞쪽 5~8 m 지점에 상자 하나 놓기

# 터미널 2 (같은 env.sh 를 source)
python3 aeb/aeb_node.py --ros-args -p odom_topic:=/ground_truth/odom -p sensor:=radar \
  -p v_set:=0.5 -p ttc_th:=3.0 -p radar_hz:=<측정> -p radar_res:=<측정 m> \
  -p radar_half_fov_deg:=60.0 -p half_width:=0.15 -p front_offset:=0.10
```
`ttc_th` 를 3~4개 값으로 바꿔 가며 돌리고 2번을 다시 실행하면 차트에 검증점이 찍힌다. `sensor:=lidar` 로 돌리면 이상적인 센서 기준선이 된다.
레이더 빔이 넓어서 통로 옆 주차 차량에 먼저 반응해 멀리서 서 버리는 경우(오제동)도 그대로 기록된다. 이것도 결과로 쓴다.

주요 파라미터: `v_set` 속도, `ttc_th` 임계값, `a_brake` 감속도(0이면 즉시 0 명령), `brake_delay` 추가 지연,
`half_width` 충돌 판정용 통로 반폭, `front_offset` 센서~앞범퍼 거리, `radar_max` 레이더 최대 거리.

오토레이스 맵(Gazebo Classic, 터틀봇3)에서도 `-p odom_topic:=/odom -p sim:=autorace` 로 같은 노드가 돈다.

### 4. 터틀봇 bag 제동 분석 (선택, ROS 설치 불필요)
```bash
python3 analysis/bag_brake.py /path/to/normal_0.db3 /path/to/reverse_0.db3
```

### 테스트
```bash
python3 -m pytest -q tests
```

## 표기 원칙

- 실물로 한 것: 레이더·IMU 배선, 레이더 데이터 수신과 특성 측정. 여기까지만 "실물"이라고 쓴다.
- Gazebo 결과는 캡처와 그래프에 **"Gazebo 시뮬레이션"** 이라고 적는다. 실차 주행·제동 실험은 하지 않았다.
- 실차 센서는 레이더다. LiDAR라고 쓰지 않는다 (가상 LiDAR는 시뮬레이션의 정답값 용도).
- 주차장 디지털 트윈과 로봇 시뮬레이션은 스터디 선배의 작업물이다. 발표 자료에 제작자를 적는다.
- 터틀봇 bag은 다른 로봇의 데이터다. 쓰면 "비슷한 크기 로봇의 참고값"이라고 밝힌다.
- 부스 답변은 현장에서 실제로 들은 내용만 싣는다.

## 폴더

```
aeb/            AEB 로직·레이더 모델(aeb_core.py, ROS 무관)과 ROS 2 노드(aeb_node.py)
radar/          실제 LD2410 프레임 파서와 로거
sim2d/          주차장 지도 위 2D AEB 시뮬레이션 (Gazebo 불필요)과 그림
analysis/       정지거리 모델, 설계 차트, bag 제동 분석
tests/          오프라인 테스트
results/        실행 결과 (CSV, PNG)
presentation/   목차, 가설, 부스 질문
```
