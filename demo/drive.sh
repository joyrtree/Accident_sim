#!/usr/bin/env bash
# 한 줄 데모: 사람 4명이 통로를 건너고, 키보드로 로봇을 몰면서 레이더 값을 본다.
# 먼저 다른 터미널에서 bash gazebo/sim.sh 로 Gazebo를 켜 둔다.
source "$(dirname "$0")/../gazebo/common.sh" || exit 1
cd "$REPO"
python3 demo/walkers.py >/dev/null 2>&1 &
W=$!
trap 'kill $W 2>/dev/null' EXIT
python3 demo/drive.py
