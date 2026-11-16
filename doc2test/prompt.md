# 추출 프롬프트

아래 문장을 대화형 LLM에 그대로 붙이고, 이어서 `corpus/`와 `notes/`의 카드 전문을 붙인다.
답으로 받은 JSON을 `extracted.json`에 저장한다. `python3 doc2test/make_prompt.py`가 이 과정을 한 번에 출력한다.

---

너는 자율주행 검증 엔지니어의 조수다. 아래 근거 카드만 읽고, 주차장 통로를 달리는 저속 로봇의
"차 사이에서 보행자가 나오는 상황" 시뮬레이션에 넣을 입력값을 뽑아라.

규칙
1. 카드에 적힌 값만 쓴다. 카드에 없는 값은 `source`를 `"none"`, `quote`를 `""`로 두고 네가 넣은 값이 가정임을 `label`에 적는다.
2. 값마다 근거 문장을 카드에서 글자 그대로 복사해 `quote`에 넣는다. 고쳐 쓰지 않는다.
3. `quote` 안에 그 숫자가 들어 있어야 한다.
4. 단위는 카드에 적힌 그대로 둔다. 환산하지 않는다.
5. 아래 형식의 JSON만 출력한다.

```json
{"extractor": "모델 이름, 날짜",
 "items": [
  {"param": "ped_speed", "label": "누구의 어떤 속도인지", "value": 0, "unit": "km/h 또는 m/s", "source": "카드 id", "quote": "근거 문장"}
 ]}
```

뽑을 항목
- `ped_speed`: 보행자 속도. 카드에 있는 서로 다른 값을 모두 (느린 보행자부터 달리는 사람까지)
- `timing`: 보행자가 나오는 시점을 정하는 규칙
- `occlusion`: 보행자가 가려져 있는지
- `radar_res`, `radar_half_fov`, `radar_max`: 레이더 사양
- `accel_limit`, `speed_max`: 로봇 사양
- `brake_delay`, `radar_rate`, `ped_radius`: 카드에 있으면 뽑고, 없으면 규칙 1을 따른다
