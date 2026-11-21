# 실물 레이더 높이·각도 시험

Gazebo는 레이더 빔의 기하만 흉내 낸다. 실제 LD2410이 바닥 반사를 어떻게 거르는지는 실물로만 알 수 있다.
Gazebo 시험(`sweep.py`)과 **같은 조건**으로 잰다.

## 준비

- 레이더(HLK-LD2410)와 USB-시리얼 연결, `radar/log_radar.py`가 돌아가는 PC
- 높이를 바꿀 받침(책, 상자, 삼각대), 각도를 맞출 수 있는 것(스마트폰 각도계 앱)
- 줄자, 바닥에 1 m 간격 테이프 표시 (0.5, 1, 2, 3, 4, 5 m)
- 사람 두 명 이상. 키가 작은 사람이 있으면 "어린이" 대신으로 기록

## 조건 (12가지)

높이 0.15, 0.30, 0.50 m × 고개 0, 10, 20, 30도 (위로 든 각도)

## 조건마다 (약 5분)

1. **빈 상태 30초**: 앞에 아무도 없이 기록한다. 헛감지(표적 있음)가 나오면 바닥이나 주변 반사다.
2. **다가오기**: 5 m 지점에서 정면으로 천천히 걸어와 0.5 m에서 멈춘다. 처음 잡힌 거리, 놓친 거리를 적는다.
3. **옆에서 나오기**: 레이더 2 m 앞, 옆 1.5 m에서 정면 쪽으로 걸어 들어온다. 처음 잡힌 순간 옆으로 몇 m였는지 적는다.

기록은 `results/real_stand.csv`에 한 줄씩:

```
height_m,tilt_up_deg,person,empty_false_detect,approach_first_m,approach_lost_m,side_first_lateral_m,note
0.30,10,adult,no,4.5,0.6,0.9,
```

`radar/log_radar.py`의 출력 파일도 같이 `results/`에 넣는다.

## 비교

- `results/radar_geom_pred.csv`: 기하학 예측 (Gazebo도 실물도 아님)
- `results/radar_stand_summary.csv`: Gazebo
- `results/real_stand.csv`: 실물

세 개가 다른 곳이 발표의 "간극"이다.
