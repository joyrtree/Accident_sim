# 만들기 전에 검증한다

2026 Future Vehicle Global Leadership Program, Automotive Design & Development Digital Innovation Expo 2팀의 팀 세미나 준비 저장소.

**한 줄**: 설계·개발 DX展이 말하는 "만들기 전에 시뮬레이션으로 검증해 개발 기간을 줄인다"를, 우리 순찰 로봇에 먼저 해 보고 박람회에 간다.

**대상**: 스터디에서 만드는 야간 순찰 로봇. 거리 센서는 레이더(HLK-LD2410) 하나이고 LiDAR는 없다. 샷시는 설계 중이다.
**상황**: 주차장 통로를 가는 로봇 앞으로, 주차된 차 사이에서 사람이 나온다.

**결과물은 [`DESIGN_DECISIONS.md`](DESIGN_DECISIONS.md)다.** 샷시를 출력하기 전에 시뮬레이션으로 정한 설계, 그 근거, 시뮬레이션만으로는 정하지 못해 재야 하는 값이 거기 있다.

## 이야기 순서와 폴더

| 단계 | 하는 일 | 폴더 | 상태 |
|---|---|---|---|
| 1. 계산 | 사고 상황 1,818건을 계산해 설계의 결함을 찾는다 | `sim2d/`, `aeb/`, `doc2test/` | 완료 |
| 2. 설계 변경 | 센서 배치, 제동 규칙을 바꾸고 다시 계산한다 | `doc2test/designs.json` | 완료 |
| 3. 레이더 높이·각도 | 샷시에 고정하기 전에 정한다: 기하학 예측 → Gazebo → 실물 | `radar_stand/` | 예측만 완료 |
| 4. 3D로 보기 | 선배의 주차장 맵에서 키보드로 몰며 레이더와 제동 규칙을 본다 | `demo/` | 동방 PC에서 확인 중 |
| 5. 3D로 확인 | 계산의 경계 10건을 Gazebo에서 다시 돌린다 | `gazebo/` | 1건 실행 확인 (동방 PC) |
| 6. 실물로 재기 | 가정으로 둔 값을 실제 레이더와 로봇으로 잰다 | `radar/`, `radar_stand/REAL_TEST.md` | 아직 |
| 7. 박람회 | 시뮬레이션을 어디까지 믿는지 묻고, 들은 답으로 다시 계산한다 | `presentation/fieldkit.md`, `doc2test/notes/` | 11/26~27 |

## 1~2단계 결과 (운동학 계산. 3D 물리나 실물이 아님)

처음에 임의로 정한 56가지는 36가지가 로봇과 사람이 만나지도 않았고, "0.5 m/s 이하는 안전하다"는 결론은 착시였다.
자동차 보행자 충돌 시험의 시점 규칙(제동하지 않으면 정면에서 만남)으로 다시 계산하니 느린 쪽에서 충돌이 났다.
원인은 시야각이다. 충돌 코스의 사람은 보이는 각도가 변하지 않고 $\tan\theta = v_p / v_r$ 이므로, 좌우 60° 레이더에는 $v_r > 0.58\,v_p$ 일 때만 들어온다.

| 설계 | 내용 | 정면 충돌이 난 속도 조합 (35개 중) | 재 보지 않은 값 두 개를 나쁘게 잡으면 |
|---|---|---|---|
| A | 전방 레이더(좌우 60°), 남은 시간 2.5초 규칙 | 26 | 30 |
| B | 옆을 보는 센서 추가 (가정) | 14 | 31 |
| C | B + 1.5 m 안이면 무조건 정지 | 2 | 14 |

재 보지 않은 값은 감속도(1.0 → 0.5 m/s²)와 제동 지연(0.1 → 0.3 s)이다. 설계를 고친 효과가 이 두 값에 달려 있다는 것이 시뮬레이션의 한계이고, 박람회에서 묻는 내용이다.

```bash
python3 -m pytest -q tests                 # 19개
python3 doc2test/check_grounding.py        # 입력값 15개: 문서 근거 12, 가정 3
python3 doc2test/run_scenarios.py          # 1,818건, 약 8분
```

## 동방 PC에서 (Ubuntu 22.04, ROS 2 Humble)

```bash
conda deactivate                            # 터미널마다
git clone https://github.com/joyrtree/Japan_presentation_project.git && cd Japan_presentation_project
bash setup.sh                               # 한 번만: 선배 시뮬레이션을 third_party/ 에 받아 빌드

bash gazebo/sim.sh                          # 터미널 1: Gazebo (켜 둔다)
```

| 하고 싶은 것 | 터미널 2에서 |
|---|---|
| 키보드로 몰면서 레이더와 제동 규칙 보기 | `bash demo/drive.sh` |
| 레이더 빔을 위에서 본 그림으로 보기 (선택) | `bash gazebo/radar_view.sh` |
| 레이더 높이·각도 비교 | `source gazebo/common.sh && python3 radar_stand/sweep.py --quick` |
| 경계 케이스 확인 | `bash gazebo/run_case.sh 1 A`, 전부는 `bash gazebo/run_case.sh all` |
| 결과 올리기 | `git add results && git commit -m "runs" && git push` |

동방 PC에서 알게 된 것:
- Gazebo가 Fortress(`ign gazebo 6`)다. 스크립트는 `ign`이 있으면 `ign`을 쓴다. 그 PC의 `gz`는 Gazebo Classic 것이라 쓰지 못한다.
- 시뮬레이션이 실제 시간의 0.4~0.5배로 돈다. 사람과 로봇의 속도를 맞추려면 모두 시뮬레이션 시간을 써야 해서, 스크립트가 그렇게 한다.
- 아나콘다가 켜져 있으면 ROS가 깨진다. `conda deactivate`를 먼저 한다.

Gazebo에는 레이더 센서가 없다. 로봇의 광선 센서로 실제 거리를 재고 거기에 레이더 모델(좌우 60°, 0.75 m 단위, 10 Hz, 최대 5 m)을 씌운다. Gazebo도 시뮬레이션이며 실물이 아니다.

## 표기 원칙

- 로봇의 센서는 레이더다. LiDAR라고 쓰지 않는다.
- "개발 기간을 몇 % 줄였다"고 쓰지 않는다. 비교할 실물 개발 기록이 없다. "출력하기 전에 설계 변경 몇 건을 찾았다"로 쓴다.
- 계산 결과, Gazebo 결과, 실물 결과를 섞지 않고 각각 무엇인지 적는다.
- 입력값을 문서에서 뽑는 데 LLM(Claude)을 썼다. 프롬프트와 출력은 `doc2test/`에 있다.
- 발표 자료의 "예상" 칸은 현장 답으로 바꾼 뒤에 제출한다.
