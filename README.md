# 문서에서 검증까지 (doc2test)

2026 Future Vehicle Global Leadership Program, Automotive Design & Development Digital Innovation Expo 2팀의 팀 세미나 준비 저장소.

**질문**: 문서와 생성 AI로 만든 가상 검증 결과는 실차에서 어디까지 유효한가.

**한 일**: 근거 문서에서 LLM으로 시뮬레이션 입력값을 뽑고, 값마다 붙인 근거 문장이 원문에 있는지 코드로 대조한 뒤, 드론 측량으로 만든 아주대 팔달관 주차장 지도에서 "차 사이로 보행자가 나오는 상황"을 계산했다. 대상은 스터디에서 조립 중인 순찰 로봇(전방 레이더 HLK-LD2410)이다.

## 결과 (2D 운동학 시뮬레이션. Gazebo·실물 실험이 아님)

| | 임의로 정한 격자 (`sim2d/dart_out.py`) | 문서 근거 시나리오 (`doc2test/`) |
|---|---|---|
| 경우의 수 | 56 | 설계마다 303 |
| 로봇과 보행자가 만나지도 않은 경우 | 36 | 75 (설계 A) |
| 충돌 | 3건, 모두 0.6 m/s 이상 | 속도 조합 35개 중 26개에서 정면 충돌 (설계 A) |
| 결론 | "0.5 m/s 이하는 안전" | 그 결론은 격자가 만든 착시. 충돌은 느린 쪽에서 났다 |

원인: 충돌 코스의 보행자는 보이는 각도가 변하지 않는다. $\tan\theta = v_p / v_r$ 이므로 좌우 60° 레이더에는 $v_r > v_p/\tan 60^\circ \approx 0.58\,v_p$ 일 때만 들어온다. 이 식이 계산에서 나온 충돌 경계와 일치한다.

| 설계 | 내용 | 정면 충돌이 난 조합 (35개 중, 기본 입력 / 나쁜 값) | 옆으로 걸어 들어온 접촉 |
|---|---|---|---|
| A | 전방 레이더(좌우 60°), TTC 규칙 | 26 / 30 | 64건 |
| B | 측면 센서를 더해 좌우 85° (가정) | 14 / 31 | 34건 |
| C | B + 레이더가 1.5 m 이하로 읽으면 제동 | 2 / 14 | 22건 |

조합은 보행자 속도 5가지 × 로봇 속도 7가지다. 조합마다 시점을 0.25 m 간격으로 바꿔 가며 실행했고, 한 번이라도 정면 충돌이 나면 그 조합을 충돌로 센다. 실행 건수(303건 중 29건 등)는 시점 간격에 따라 달라지므로 조합 수로 말한다.

"나쁜 값"은 근거 없는 입력 두 개(감속도 1.0→0.5 m/s², 제동 지연 0.1→0.3 s)를 불리하게 잡은 경우다. 설계 수정의 효과가 이 두 값에 달려 있다는 것이 이 실험의 한계이자, 박람회에서 묻는 내용이다.

정면 충돌은 보행자가 로봇 앞머리보다 앞에 있을 때 닿은 경우다. 보행자가 로봇 옆으로 걸어 들어온 접촉(설계 A 64건, C 22건)은 제동으로 막을 수 없어 따로 셌다.

## 실행

```bash
python3 -m pytest -q tests                 # 17개
python3 doc2test/make_prompt.py            # 1) 이 출력을 대화형 LLM에 붙이고, 답을 doc2test/extracted.json 에 저장
python3 doc2test/check_grounding.py        # 2) 근거 대조: 근거 있음 / 가정 / 탈락
python3 doc2test/run_scenarios.py          # 3) 시나리오 실행 (1,818건, 2코어에서 약 8분)
python3 doc2test/plot_compare.py           #    그림 2장
```

## 11/27 밤 재실험 (4인)

1. 각자 부스 메모를 `doc2test/notes/이름.md`로 적는다 (형식은 `doc2test/notes/README.md`).
2. 김형섭: 위 1)~2)를 다시 실행한다. 탈락이 있으면 메모 문장을 고치지 말고 추출을 다시 한다.
3. 홍영기: 근거가 생긴 값으로 `doc2test/assumptions.json`을 고친다. 근거가 없으면 그대로 둔다.
4. 조예린: 3)을 실행한다. 박상형: 그림을 그리고 `results/doc2test_summary.json`의 수치를 발표 자료 11장의 숫자와 대조한다.

실행하지 못했으면 발표 자료 11장의 제목을 "재실험 계획"으로 바꾼다.

## Gazebo로 확인하기 (동방 PC)

사전 계산에서 결과가 바뀌는 경계 10건을 선배의 `paldal_parking_night` 월드에서 선배 로봇(`patrol_bot`)으로 돌려, 예측이 3D에서도 맞는지 본다. 사람 모형이 차 사이에서 나온다. 케이스 표와 2D 예측은 `gazebo/CASES.md`.
**`gazebo/` 의 스크립트는 실제 Gazebo에서 실행해 본 적이 없다.** 1건만 먼저 돌려서 확인한다.

필요한 것: Ubuntu 22.04, ROS 2 Humble. 선배 시뮬레이션은 `setup.sh`가 `third_party/`에 받는다 (75 MB라 이 레포에는 넣지 않았다).

```bash
git clone https://github.com/joyrtree/japan_presentation_project.git
cd japan_presentation_project
bash setup.sh                       # 한 번만: 선배 시뮬 받기, Gazebo 없으면 설치, 빌드

# 터미널 1 (켜 둔다)
bash gazebo/sim.sh

# 터미널 2
bash gazebo/preflight.sh            # 점검. "없음"이 나오면 멈추고 출력을 넘긴다
bash gazebo/run_case.sh 1 A         # 한 건만 먼저. 사람이 차 사이에서 나오고 로봇이 멈추는지 본다
bash gazebo/run_case.sh all         # 문제없으면 20건 (약 20분)

git add results && git commit -m "gazebo runs" && git push
```

넘길 것: `preflight.sh` 출력, 첫 1건의 터미널 출력과 화면 캡처, 20건 뒤의 `results/` 폴더, Gazebo 창 아래 RTF 값, 발표용 캡처나 영상(우분투 `Ctrl+Alt+Shift+R`).

Gazebo에 레이더는 없다. 가상 LiDAR(`use_lidar:=true`)에 레이더 모델(좌우 60°, 0.75 m 단위, 10 Hz)을 씌운 값을 쓴다. Gazebo도 시뮬레이션이며 실물이 아니다.

## 실물로 잴 것

간극을 실제로 재는 부분이다. 로봇이 굴러가지 않아도 1번은 할 수 있다.

1. 레이더 시야각: 레이더를 책상에 두고 `radar/log_radar.py`를 켠 채, 사람이 정면 기준 51° 방향과 79° 방향에서 1~2 m 거리로 걸어온다. 잡히는지와 잡힌 거리를 적는다. 설명서의 좌우 60°가 실제와 같은지 확인하는 시험이다.
2. 감속도와 제동 지연: 로봇이 굴러가면 0.5 m/s에서 정지 명령을 주고 멈출 때까지의 시간과 거리를 잰다. `doc2test/assumptions.json`의 가정을 이 값으로 바꾼다.

## 확장: 차량 크기

같은 방법을 승용차 크기로 옮긴 모델과 정지 조건식의 예측 표가 `gazebo/car/`에 있다. 발표의 본 실험이 아니며 실행해 본 적도 없다. 로봇은 시야각, 차량은 정지 거리가 문제라서 결과를 섞어 쓰지 않는다.

## 구성

- `doc2test/` 근거 카드, 추출 프롬프트와 결과, 근거 대조, 시나리오 실행, 가설 기록(`hypotheses.md`)
- `sim2d/`, `aeb/` 2D 시뮬레이터와 제동 로직 (ROS 없이 실행). `analysis/`, `radar/` 보조 도구.
- `gazebo/` 차량 모델(`car/`), 사람 모형을 건너게 하는 스크립트, 안내서(`CASES.md`). `car/`는 차량 크기 확장. 실제 Gazebo에서 실행해 본 적이 없다.
- `presentation/` 발표 자료 원본(`deck/`), 그림, 현장 질문지(`fieldkit.md`)
- `docs/` 첫 버전(임의 격자 실험)의 README와 개요

## 표기 원칙

- 스터디 로봇의 센서는 레이더다. LiDAR라고 쓰지 않는다.
- 이 저장소의 결과는 모두 2D 시뮬레이션이다. 실물이나 Gazebo 결과로 쓰지 않는다.
- LLM 추출은 Claude(대화형)로 했다. 프롬프트와 출력은 `doc2test/`에 있다.
- 발표 자료의 "예상" 칸은 현장 답으로 바꾼 뒤에 제출한다.
