# Japan_presentation_project

2026 Future Vehicle Global Leadership Program (나고야, 11/25~28) 팀 세미나 발표 준비 레포.
Automotive Design & Development Digital Innovation Expo 2팀.

## 주제

**드론으로 만든 디지털 트윈에서, 실차보다 먼저 사고 상황을 검증한다.**

우리 스터디의 야간 순찰 로봇([s1_patrol_robot](https://github.com/ornithopter-hb/s1_patrol_robot))은 아직 센서 배선 단계다.
그래서 드론 측량으로 만든 아주대 팔달관 주차장 가상 맵 위에서, 로봇에 달린 24GHz 레이더(HLK-LD2410)의 특성을 넣은
자동 긴급제동(AEB)을 먼저 설계하고 사고 상황으로 검증했다.

| 단계 | 질문 | 코드 | 결과 |
|---|---|---|---|
| 1. 기준값 설계 | 제동 기준(TTC)을 몇 초로 잡아야 하나 | `sim2d/run_sim.py` | 0.5 m/s 에서 2.0~4.0초, 채택 2.5초 |
| 2. 사고 상황 검증 | 주차 차량 사이에서 보행자가 튀어나오면 | `sim2d/dart_out.py` | 56개 상황 중 충돌 3건, 0.5 m/s 이하에서는 0건 |
| 3. 3D 확인 (예정) | Gazebo에서도 같은 결과가 나오나 | `gazebo/` | 동방 PC에서 실행 예정 |

## 결과

두 단계 모두 **2D 시뮬레이션**이다. 팔달관 주차장 지도(드론 측량 기반 점유 지도 + 주차 차량 배치)를 가져와,
ROS 노드와 같은 AEB·레이더 모델 코드(`aeb/aeb_core.py`)로 돌렸다. Gazebo나 실차 주행 결과가 아니다.

### 1단계: 정지 장애물로 제동 기준 정하기 (770회)

![chart](presentation/figures/chart_radar.png)

- 로봇은 TTC(거리 ÷ 속도)가 기준보다 작아지면 제동한다.
- 기준이 너무 낮으면: 레이더가 거리를 0.75 m 단위로만 알려줘서 늦게 선다 (주황·빨강).
- 기준이 너무 높으면: ±60° 넓은 빔에 통로 옆 주차 차량이 먼저 잡혀 엉뚱한 곳에서 선다 (보라).
- 순항 속도 0.5 m/s 의 사용 가능 구간은 2.0~4.0초. 0.4~0.8 m/s 전체에서 통하는 2.5초를 채택했다.

| 정상 정지 (기준 3.0초) | 오제동 (기준 7.0초) |
|---|---|
| ![ok](presentation/figures/scene_ok.png) | ![false](presentation/figures/scene_false.png) |

### 2단계: 사고 상황 - 주차 차량 사이 보행자 돌출 (56개 상황 × 센서 2종)

![grid](presentation/figures/dart_grid.png)

- 보행자(1.4 m/s)가 주차 차량 사이에서 통로로 나온다. 로봇 속도 7가지 × 튀어나오는 순간의 거리 8가지.
- 우리 레이더: 충돌 3건, 모두 0.6 m/s 이상 + 1.0 m 앞 돌출. **0.5 m/s 이하에서는 충돌 0건.**
- 정면만 보는 센서: 충돌 5건. 넓은 빔은 오제동의 원인이지만, 옆에서 나오는 사람을 더 일찍 본다.
- 설계 결론: 제동 기준 2.5초 + 주차 차량 옆 통로 속도 0.5 m/s 이하.
- 회색 점은 보행자가 먼저 지나가서 제동 없이 충돌도 없었던 경우다.

### 가정과 한계

- 레이더 사양(±60°, 0.75 m 단위, 5 m)은 LD2410C 매뉴얼 값. 갱신 10 Hz 는 가정이다.
- 레이더가 빔 안에서 가장 가까운 물체 하나의 거리만 알려준다고 가정했다.
- 명령 지연 0.1초, 보행자 속도 1.4 m/s 는 가정. 가속 한계 1.0 m/s² 는 팀 시뮬레이션 설정값.
- 점 하나가 직진하는 운동학 모델이다. 미끄러짐, 센서 잡음, 경사는 없다.
- `radar/log_radar.py` 로 실제 레이더를 재면 위 가정값을 실측값으로 바꿀 수 있다.

## 동방 PC에서 Gazebo로 돌리기

스크립트는 팀 레포의 launch 파일과 토픽 이름에 맞춰 작성했지만 **아직 실제 Gazebo에서 한 번도 돌려보지 않았다.**
첫 실행은 눈으로 확인하면서 한다. Gazebo Harmonic + ROS 2 Humble 이 필요하다 (팀 레포 `scripts/install_gazebo_harmonic.sh`).

```bash
# 0. 한 번만: 팀 레포 빌드
export S1_ROOT=~/projects/s1_patrol_robot/autonomous_driving_simulation     # 실제 경로로
cd $S1_ROOT/patrol_ws && source env.sh && colcon build --symlink-install

# 터미널 1: 시뮬레이션 (가상 LiDAR 켜기. 실차에는 없고, 주변 형상의 정답값으로만 쓴다)
source <이 레포>/gazebo/common.sh
ros2 launch patrol_gazebo sim.launch.py use_lidar:=true world:=paldal_parking_night_dusk.sdf

# 터미널 2: 1단계 - 정지 장애물, 기준 2.0 / 2.5 / 3.0 / 7.0초
bash gazebo/run_static.sh 0.5 "2.0 2.5 3.0 7.0"

# 2단계 - 보행자 돌출 (터미널 2에서 로봇 리셋 후 AEB 노드, 터미널 3에서 보행자)
source gazebo/common.sh && reset_robot
python3 aeb/aeb_node.py --ros-args -p use_sim_time:=true -p odom_topic:=/ground_truth/odom -p v_set:=0.5 -p ttc_th:=2.5
python3 gazebo/dart_out_gz.py --d-start 1.5        # 터미널 3 (common.sh 를 source 한 뒤)
```

확인할 것과 캡처할 것:

1. 맵이 뜨고 로봇이 통로 가운데에 서 있는지 → **캡처 1: 디지털 트윈 전경**
2. `ros2 topic hz /scan` 이 10 Hz 근처인지 (가상 LiDAR 는 GPU 렌더링이 필요하다)
3. 기준 2.5초에서 빨간 상자 앞에 서는지 → **캡처 2: 정지 장면**, `results/aeb_runs.csv` 의 `stop_gap` 을 2D 결과(0.5 m/s·3.0초에서 0.90 m)와 비교
4. 기준 7.0초에서 출발 직후 서 버리는지 → **캡처 3: 오제동 장면**
5. 보행자 상자가 통로를 건널 때 로봇이 서는지 → **캡처 4: 사고 상황**

Gazebo 결과가 2D 결과와 다르게 나오면 그대로 기록한다. 캡처에는 "Gazebo 시뮬레이션"이라고 적는다.

오토레이스 맵(Gazebo Classic, 터틀봇3)에서도 `-p odom_topic:=/odom -p sim:=autorace` 로 같은 AEB 노드가 돈다.

## 다시 만들기

```bash
python3 -m pytest -q tests            # 오프라인 테스트
python3 sim2d/run_sim.py              # 1단계 (약 9분)
python3 sim2d/dart_out.py             # 2단계 (약 30초)
python3 presentation/figures/make_figs.py && python3 presentation/figures/make_figs_dart.py   # 발표용 그림 (경로는 파일 상단에서 수정)
python3 radar/log_radar.py --seconds 30 --out radar_walk.csv    # 로봇의 Pi 에서: 실제 레이더 갱신 주기·거리 단위 측정
python3 analysis/bag_brake.py normal_0.db3                      # 선택: 터틀봇 bag 에서 소형 로봇 제동 특성 참고값
```

## 표기 원칙

- 실물로 한 것: 레이더·IMU 배선, 레이더 데이터 수신(`read_sensors.py`). 여기까지만 "실물"이라고 쓴다.
- 시뮬레이션 결과에는 "2D 시뮬레이션" 또는 "Gazebo 시뮬레이션"이라고 적는다. 실차 주행·제동 실험은 하지 않았다.
- 실차 센서는 레이더다. LiDAR 라고 쓰지 않는다.
- 드론 측량, 주차장 디지털 트윈, 로봇 시뮬레이션은 스터디의 작업물이다. 발표 자료에 제작자를 적는다.
- 부스 답변과 인터뷰는 현장에서 실제로 들은 내용만 싣는다.

## 폴더

```
aeb/            AEB 로직·레이더 모델(aeb_core.py, ROS 무관)과 ROS 2 노드(aeb_node.py)
sim2d/          주차장 지도 위 2D 시뮬레이션: 1단계 run_sim.py, 2단계 dart_out.py
gazebo/         동방 PC 용 Gazebo 실행 스크립트 (미검증)
radar/          실제 LD2410 프레임 파서와 로거
analysis/       정지거리 모델, 설계 차트, bag 제동 분석
presentation/   목차, 발표용 그림
results/        시뮬레이션 결과 (CSV, JSON, PNG)
tests/          오프라인 테스트
```
