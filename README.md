# Japan_presentation_project

2026 Future Vehicle Global Leadership Program (나고야, 11/25~28) 팀 세미나 발표 준비 레포.
Automotive Design & Development Digital Innovation Expo 2팀.

## 주제

**실측 → 보정 → 가상 설계 → 환산**: 소형 로봇의 실제 제동 응답을 재서 시뮬레이터에 넣고,
가상 환경에서 자동 긴급제동(AEB)의 TTC 임계값을 설계한다. 박람회의 MBD·가상 검증 흐름을 축소해서 직접 해 본 것.

| 단계 | 하는 일 | 코드 | 결과물 |
|---|---|---|---|
| 1. 실측 | 터틀봇 주행 bag(`/cmd_vel`, `/odom`)에서 제동 지연·감속도 측정 | `analysis/bag_brake.py` | `results/brake_response.png`, `brake_summary.json` |
| 2. 설계 | 정지거리 모델로 (속도 × TTC 임계값) 설계 차트 작성 | `analysis/sweep_plot.py`, `analysis/model.py` | `results/aeb_design_chart.png` |
| 3. 가상 검증 | Gazebo에서 AEB 노드를 돌려 설계 차트 위에 검증점 찍기 | `aeb/aeb_node.py` | `results/aeb_runs.csv`, 캡처 |
| 4. 환산 | 로봇 ↔ 실차 축척 환산 | `analysis/model.py` | 발표용 숫자 |

## 실행

### 1. bag 분석 (ROS 설치 불필요)
```bash
python3 analysis/bag_brake.py /path/to/normal_0.db3 /path/to/reverse_0.db3
```
정지 명령(`/cmd_vel` → 0) 구간을 찾아 지연·감속도를 계산한다. 마지막 줄에 시뮬레이션에 넣을 값이 나온다.

### 2. 설계 차트
```bash
python3 analysis/sweep_plot.py --margin 0.05          # 1번 결과를 자동으로 읽음
python3 analysis/sweep_plot.py --delay 0.25 --decel 0.4   # bag 없이 값 직접 지정
```

### 3. Gazebo 검증
AEB 노드는 빌드 없이 스크립트로 실행한다. 직진하다가 전방 통로 안 장애물에 대해 TTC < `ttc_th` 이면 제동하고,
한 번 돌 때마다 `results/aeb_runs.csv` 에 한 줄을 남긴다.

**A. 아주대 팔달관 주차장 맵** (선배 제작, Gazebo Harmonic + Humble, 실제 크기)
```bash
# 터미널 1
source ~/projects/s1_patrol_robot/autonomous_driving_simulation/patrol_ws/env.sh
ros2 launch patrol_gazebo sim.launch.py use_lidar:=true world:=paldal_parking_night_dusk.sdf
# Gazebo 창에서 통로 앞쪽 5~8 m 지점에 상자(박스) 하나 놓기

# 터미널 2 (같은 env.sh 를 source)
python3 aeb/aeb_node.py --ros-args -p sim:=paldal -p odom_topic:=/ground_truth/odom \
  -p v_set:=0.5 -p ttc_th:=2.0 -p half_width:=0.15 -p front_offset:=0.10 \
  -p brake_delay:=<1번 결과> -p a_brake:=<1번 결과>
```

**B. 오토레이스 맵** (Gazebo Classic, 터틀봇3 버거)
```bash
ros2 launch autorace_gazebo autorace.launch.py
python3 aeb/aeb_node.py --ros-args -p sim:=autorace -p odom_topic:=/odom \
  -p v_set:=0.10 -p ttc_th:=2.0 -p half_width:=0.10 -p front_offset:=0.07
```

`ttc_th` 를 3~4개 값으로 바꿔 가며 돌린 뒤 2번을 다시 실행하면 차트에 검증점이 찍힌다.
주요 파라미터: `v_set` 속도, `ttc_th` 임계값, `a_brake` 감속도(0이면 즉시 0 명령), `brake_delay` 추가 지연,
`half_width` 통로 반폭, `front_offset` LiDAR~앞범퍼 거리, `d_min` 최소 거리 제동.

### 4. 환산
```bash
python3 analysis/model.py
```

### 테스트
```bash
python3 -m pytest -q tests
```

## 표기 원칙

- Gazebo 결과는 캡처와 그래프에 **"Gazebo 시뮬레이션"** 이라고 적는다. 실차 AEB 실험은 하지 않았다.
- 실제 로봇 데이터는 bag의 `/cmd_vel`, `/odom` 뿐이다 (수동 주행, LiDAR 없음).
- 실차 숫자는 "실차 환산 시"라고 밝힌다.
- 팔달관 주차장 맵은 [ornithopter-hb/s1_patrol_robot](https://github.com/ornithopter-hb/s1_patrol_robot) (`Jaeung` 브랜치)의
  작업물이다. 발표 자료에 출처를 적고, 쓰기 전에 제작자에게 허락을 받는다.
- 부스 답변은 현장에서 실제로 들은 내용만 싣는다.

## 폴더

```
aeb/            AEB 로직(aeb_core.py, ROS 무관)과 ROS 2 노드(aeb_node.py)
analysis/       bag 제동 분석, 정지거리 모델·축척 환산, 설계 차트
tests/          오프라인 테스트
results/        실행 결과 (CSV, PNG)
presentation/   목차, 가설, 부스 질문
```
