# 레이더를 어느 높이에, 몇 도 들어서 달까

순찰 로봇에는 LiDAR가 없고 레이더(HLK-LD2410) 하나다. 그 레이더의 장착 높이와 위로 드는 각도를 정한다.

## 세 단계

1. **기하학 예측** (`geometry.py`, Gazebo 필요 없음, 1초)
2. **Gazebo** (`sweep.py`, 약 20분): 선배 맵에 레이더 받침과 사람을 놓고, 빔이 주차된 차를 넘어 사람에게 닿는지 본다
3. **실물** (`REAL_TEST.md`, 약 1시간): 실제 LD2410을 같은 조건으로 잰다

## 실행 (동방 PC)

```bash
conda deactivate
cd ~/Japan_presentation_project
python3 radar_stand/geometry.py --beta 30

# 터미널 1
bash gazebo/sim.sh
# 터미널 2
source gazebo/common.sh
python3 radar_stand/sweep.py --quick --beta 30     # 1가지만, 1분: 먼저 이걸로 확인
python3 radar_stand/sweep.py --beta 30             # 전부, 약 20분

git add results && git commit -m "radar stand runs" && git push
```

`--beta`는 레이더 빔의 위아래 반각이다. **LD2410 설명서에서 확인해 넣는다.** 30은 임시값이다.

## Gazebo가 할 수 있는 것과 없는 것

Gazebo에는 레이더 센서가 없다. 받침에 레이더 빔 모양(좌우 ±60도, 위아래 ±beta, 6 m)의 광선 센서를 달아 **기하만** 본다.

- 할 수 있는 것: 빔이 주차된 차에 가려지는지, 사람 몸이 빔에 얼마나 들어오는지, 몇 m부터 바닥이 빔에 들어오는지
- 할 수 없는 것: 실제 LD2410이 바닥 반사를 표적으로 내는지. 이건 레이더의 거리 구간별 반사 세기 문턱값에 달려 있어 실물로만 알 수 있다

## 기하학 예측이 이미 말하는 것 (beta 30도 가정)

서 있는 사람은 발이 바닥에 닿아 있고 레이더보다 키가 크다. 그래서 1 m 넘게 떨어지면 높이·각도와 상관없이 몸 대부분이 빔 안에 들어온다. 높이와 각도가 바꾸는 건 두 가지다.

| 높이 | 고개 | 바닥이 빔에 들어오는 거리 | 어린이(1.0 m) 몸이 빔에 든 비율, 1 m 거리 |
|---|---|---|---|
| 0.15 m | 0도 | 0.26 m | 73% |
| 0.30 m | 10도 | 0.82 m | 100% |
| 0.50 m | 20도 | 2.84 m | 68% |
| 아무 높이 | 30도 | 안 들어옴 | 50~85% (다리가 빠짐) |

고개를 빔 반각만큼 들면 바닥은 안 보이지만 레이더 높이 아래의 몸(다리)이 빠진다. 바닥 반사가 실제로 문제인지가 실물 시험의 핵심이다.

## 출력

- `results/radar_geom_pred.csv`, `results/radar_stand_summary.csv`, `results/radar_stand_frames.csv`, `results/real_stand.csv`

`sweep.py`는 실제 Gazebo에서 실행해 본 적이 없다. `--quick`부터 돌리고, 사람 모형과 파란 상자(레이더 받침)가 통로에 보이는지 Gazebo 창에서 확인한다.

## Slider page

`radar_stand/slider.html` opens in any browser (no Gazebo, no install). Sliders for radar height, upward tilt, person distance and vertical half beam; it draws the side view and shows where the ground enters the beam and how much of an adult / child is inside it. Same geometry as `geometry.py`, plus the 5 m range limit.
