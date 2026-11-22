#!/usr/bin/env python3
"""Three-page design report (PDF) and the zip bundle.

  python3 hardware/make_report.py   -> hardware/dist/front_sensor_mount_report.pdf, hardware/dist/front_sensor_mount.zip
"""
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rack_stand as rs  # noqa: E402
from make_guide import panel_svg, CAM_SVG  # noqa: E402

DIST = os.path.join(HERE, 'dist')


def html():
    rows = ''.join(f'<tr><td>{a}°</td><td>{-rs.pin_at(a)[0]:.1f}</td><td>{rs.pin_at(a)[1]:.1f}</td>'
                   f'<td>{15 + a}°</td><td>{10 + a}°</td><td>{a}°</td></tr>' for a in rs.LEANS)
    return f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>앞단 센서판과 거치대 설계 보고서</title>
<style>
@page {{ size: A4; margin: 12mm 13mm; }}
body {{ font-family: "Noto Sans CJK KR", sans-serif; font-size: 9.2pt; line-height: 1.48; color: #1b232c; }}
h1 {{ font-size: 17pt; margin: 0 0 1mm; }} .sub {{ color: #5d6b78; margin: 0 0 3mm; font-size: 8.6pt; }}
h2 {{ font-size: 11.5pt; margin: 4mm 0 1.2mm; padding-bottom: 0.6mm; border-bottom: 1.3px solid #0f7f8c; break-after: avoid; }}
h3 {{ font-size: 9.6pt; margin: 2.2mm 0 0.6mm; break-after: avoid; }}
p {{ margin: 1mm 0; }} ul, ol {{ margin: 0.6mm 0 1.2mm; padding-left: 5mm; }} li {{ margin: 0.2mm 0; }}
table {{ border-collapse: collapse; width: 100%; margin: 1.2mm 0 2mm; font-size: 8.4pt; break-inside: avoid; }}
th, td {{ border: 0.6px solid #c5ccd3; padding: 0.9mm 1.6mm; text-align: left; vertical-align: top; }}
th {{ background: #eef2f5; font-weight: 600; }}
.fig {{ display: block; width: 100%; }} .lab {{ font-family: "Noto Sans CJK KR", sans-serif; font-size: 13px; fill: #1b232c; }}
.cap {{ font-size: 7.8pt; color: #5d6b78; margin: 0.4mm 0 1.5mm; }}
.note {{ background: #fff6e5; border-left: 3px solid #d9822b; padding: 1.2mm 2.5mm; margin: 1.5mm 0; break-inside: avoid; }}
.ok {{ background: #eaf6f0; border-left: 3px solid #2c7a4b; padding: 1.2mm 2.5mm; margin: 1.5mm 0; break-inside: avoid; }}
math {{ font-size: 10.5pt; }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; align-items: start; }}
.pb {{ break-before: page; }}
</style></head><body>

<h1>앞단 센서판과 거치대 설계 보고서</h1>
<p class="sub">순찰 로봇 앞단 (레이더 · 카메라 · 초음파) · 조예린 · 2026-11-22 · 단위 mm</p>
<div class="ok"><b>요약.</b> 앞판 1장에 센서 3개를 달고(출력 완료), 톱니 홈에 걸쳐 각도를 0~30° 사이 5° 단위로 바꾸는 거치대를 설계했습니다.
센서 배치와 각도는 2D 주행 시뮬레이션(1,818건)과 빔 형상 계산 결과를 근거로 정했습니다. 실물 측정은 아직 하지 않았습니다.</div>

<h2>1. 구성품과 실측값</h2>
<div class="two"><div>
<table><tr><th>부품 (파일)</th><th>수량</th><th>상태</th><th>크기</th></tr>
<tr><td>앞판 (front_panel.stl)</td><td>1</td><td>출력 완료</td><td>80 × 100 × 19</td></tr>
<tr><td>거치대 받침 (rack_base.stl)</td><td>1</td><td>출력 필요</td><td>94 × 69 × 115</td></tr>
<tr><td>팔 (rack_arm.stl)</td><td>2</td><td>출력 필요</td><td>100 × 18 × 10</td></tr></table>
</div><div>
<table><tr><th>센서</th><th>모델</th><th>실측 (측정 기록지)</th></tr>
<tr><td>레이더</td><td>HLK-LD2410C</td><td>21.91 × 15.93</td></tr>
<tr><td>카메라</td><td>NoIR 5MP YR-030 (LED 2개 포함)</td><td>73.59 × 24.09 × 26.14</td></tr>
<tr><td>초음파</td><td>HC-SR04</td><td>45.02 × 20.00 × 14.89</td></tr></table>
</div></div>
<p class="cap">실측이 아닌 값: 초음파 원통 지름 16 · 간격 26 (시판 브래킷 규격), 카메라 나사 간격 가로 약 21 · 세로 약 13 (정면 사진에서 읽음, ±1), 레이더 감지 각도 ±60° (설명서).</p>

<h2>2. 설계 근거: 시뮬레이션과 계산 결과</h2>
<table><tr><th>근거</th><th>방법</th><th>상태</th></tr>
<tr><td>2D 주행 시뮬레이션</td><td>주차된 차 사이에서 사람이 나오는 상황 1,818건 계산</td><td>완료</td></tr>
<tr><td>빔 형상 계산</td><td>센서 높이·고개 각도·빔 폭으로 사람과 바닥이 빔에 드는 범위 계산. 높이·각도 조합을 슬라이더로 바꿔 가며 볼 수 있게 구현 (radar_stand/slider.html)</td><td>완료</td></tr>
<tr><td>Gazebo 3D</td><td>선배 맵에서 키보드 주행, 걷는 사람, 레이더 판독 실행</td><td>실행 확인</td></tr>
<tr><td>실물 측정</td><td>실제 레이더로 바닥 반사와 감지 거리 측정</td><td>예정</td></tr></table>

<div class="two"><div>
<h3>2-1. 2D 주행 시뮬레이션</h3>
<table><tr><th>설계</th><th>내용</th><th>정면 충돌 속도 조합 (35개 중)</th></tr>
<tr><td>A</td><td>전방 레이더 ±60°, 남은 시간 2.5초 규칙</td><td>26</td></tr>
<tr><td>B</td><td>옆을 보는 센서 추가 (가정)</td><td>14</td></tr>
<tr><td>C</td><td>B + 1.5 m 안이면 정지</td><td>2</td></tr></table>
<p>충돌 코스의 사람은 보이는 각도가 일정합니다:
<math><mi>tan</mi><mi>θ</mi><mo>=</mo><msub><mi>v</mi><mi>p</mi></msub><mo>/</mo><msub><mi>v</mi><mi>r</mi></msub></math>.
±60° 레이더에는 <math><msub><mi>v</mi><mi>r</mi></msub><mo>&gt;</mo><mn>0.58</mn><msub><mi>v</mi><mi>p</mi></msub></math>일 때만 들어옵니다. 로봇이 느릴수록 사람이 빔 밖에 있습니다.</p>
</div><div>
<h3>2-2. 빔 형상 계산 (레이더 높이 0.15 m, 사람 165 cm)</h3>
<table><tr><th rowspan="2">레이더 각도</th><th colspan="2">세로 빔 ±30° (가정)</th><th colspan="2">±60° (설명서)</th></tr>
<tr><th>바닥이 빔에 드는 거리</th><th>1.5 m에서 몸이 빔에 든 비율</th><th>바닥</th><th>비율</th></tr>
<tr><td>0°</td><td>0.26 m</td><td>62%</td><td>0.09 m</td><td>100%</td></tr>
<tr><td>10° (앞판)</td><td>0.41 m</td><td>85%</td><td>0.13 m</td><td>100%</td></tr>
<tr><td>25° (거치대 15°)</td><td>1.71 m</td><td>99%</td><td>0.21 m</td><td>100%</td></tr></table>
<p>카메라(세로 ±24° 가정): 15°면 머리가 1.8 m부터, 30°면 1.1 m부터 찍힙니다. 초음파(약 ±15°): 15°까지는 1 m 앞 바닥 높이까지 보고, 30°면 0.42 m 아래를 못 봅니다.</p>
</div></div>

<table><tr><th>결과</th><th>설계에 반영한 것</th></tr>
<tr><td>충돌 원인이 좌우 시야각</td><td>레이더 좌우 ±60°를 가리지 않게 맨 위 가운데에 두고, 받침을 12.5 높여 카메라 렌즈·LED 통(26 돌출)을 빔 밖(약 71°, 68° 방향)으로 뺌</td></tr>
<tr><td>"1.5 m 안이면 정지"가 충돌 조합을 14 → 2로 줄임</td><td>1.5 m에서 사람이 빔에 드는지를 각도 기준으로 삼음. 어느 각도든 62~100%라 사람 감지는 각도에 좌우되지 않음</td></tr>
<tr><td>각도가 바꾸는 것은 바닥이 빔에 드는 거리. 세로 빔 폭에 따라 결론이 달라져 계산으로 못 정함</td><td>각도를 고정하지 않고 거치대로 바꿀 수 있게 함. 실물로 재면서 맞추기 위함</td></tr>
<tr><td>초음파는 30°에서 낮은 물체를 놓침</td><td>앞판에서 초음파 0°, 거치대 권장 각도 15° 이하</td></tr>
<tr><td>옆 센서는 가정이었음</td><td>이 앞판은 전방만 봄. 옆에서 나오는 사람 감지는 남은 문제</td></tr></table>

<h2>3. 앞판 배치와 센서 고정</h2>
<div class="two"><div>{panel_svg()}<p class="cap">앞에서 본 앞판. 주황은 앞으로 솟은 받침, 흰색은 뚫린 구멍.</p></div>
<div><img class="fig" src="../front_panel_preview.png"><p class="cap">앞판 3D (앞, 옆, 뒤).</p>
{CAM_SVG}<p class="cap">카메라 거치를 위에서 본 단면. 렌즈와 LED 통은 판을 뚫지 않고 앞으로 나옴.</p></div></div>
<table><tr><th>센서</th><th>위치 · 각도</th><th>고정 방법</th><th>이렇게 정한 이유</th></tr>
<tr><td>레이더</td><td>맨 위, 위로 10°</td><td>홈(22.7 × 16.7, 깊이 1.4)에 끼우고 양면테이프. 점퍼선은 받침의 뚫린 구멍으로 판 뒤로</td><td>바닥·바퀴·모터에서 가장 멀어 바닥 반사와 진동 오인식이 적음. 주 센서라 가장 좋은 자리</td></tr>
<tr><td>카메라</td><td>가운데, 위로 15°</td><td>기존 짧은 나사 4개와 너트를 빼고, LED 기판과 겹친 채 M2 × 10~12 나사로 받침 홈(폭 1.8)에 박음. 케이블은 아래 긴 구멍으로</td><td>폭 73.59로 가장 넓어 판 폭(80)을 정함. 정면으로 달면 가까운 사람은 다리만 찍힘</td></tr>
<tr><td>초음파</td><td>맨 아래, 0°</td><td>기판을 판 뒤에 두고 원통 2개를 구멍(Ø16.6)으로 내밈. 헐거우면 글루건. Echo 핀은 5 V라 저항으로 낮춤</td><td>낮은 장애물용. 빔이 좁아 기울이면 낮은 물체와 정면 벽을 놓침</td></tr></table>
<p>세 센서를 가운데 세로줄에 둔 것은 카메라에 보인 사람과 레이더가 잰 거리가 같은 방향이 되게 하기 위해서입니다. 카메라 조건식: 높이 <i>h</i>, 각도 <i>θ</i>, 세로 화각 절반 <i>α</i>일 때 거리 <i>d</i>에서 키 <i>H</i>의 머리가 찍히려면
<math><mi>θ</mi><mo>≥</mo><mi>arctan</mi><mo>(</mo><mfrac><mrow><mi>H</mi><mo>−</mo><mi>h</mi></mrow><mi>d</mi></mfrac><mo>)</mo><mo>−</mo><mi>α</mi></math>.</p>

<h2 class="pb">4. 거치대</h2>
<img class="fig" src="../rack/preview.png">
<p class="cap">15°로 걸친 앞·뒤 모습과 0°, 15°, 30° 옆모습 (옆모습은 왼쪽이 앞).</p>
<div class="two"><div>
<ul><li><b>위쪽 고정</b>: 양옆 기둥 꼭대기의 축에 앞판이 매달립니다. 축 구멍은 세로로 7 길쭉합니다.</li>
<li><b>아래 턱</b>: 톱니 홈 7개가 앞으로 갈수록 높아집니다. 앞판 아래쪽 핀을 홈에 걸칩니다.</li>
<li><b>팔</b>: 앞판 볼트 구멍 4개에 붙어 축 구멍과 핀 구멍을 만듭니다.</li>
<li>홈 위치 (축에서 핀까지 <i>L</i> = 80, 축 높이 98):
<math><mi>x</mi><mo>=</mo><mi>L</mi><mi>sin</mi><mi>θ</mi><mo>,</mo><mspace width="0.6em"/><mi>z</mi><mo>=</mo><mn>98</mn><mo>−</mo><mi>L</mi><mi>cos</mi><mi>θ</mi></math>.
아래를 앞으로 밀면 위로도 뜨기 때문에 홈이 계단처럼 올라갑니다.</li></ul>
<p><b>각도 바꾸기</b>: 아래 핀 너트를 풀고 → 앞판을 7 들어 → 원하는 홈에 내려놓고 → 너트를 다시 조입니다. 조이지 않으면 주행 중 빠질 수 있습니다.</p>
<div class="ok"><b>권장: 15° 홈.</b> 카메라가 30°를 봅니다. 20° 이상은 초음파가 낮은 물체를 놓치기 시작합니다.</div>
</div><div>
<table><tr><th>홈</th><th>축보다 앞으로</th><th>바닥에서 높이</th><th>카메라</th><th>레이더</th><th>초음파</th></tr>{rows}</table>
</div></div>

<h2>5. 조립과 출력</h2>
<div class="two"><div>
<table><tr><th>어디</th><th>볼트</th><th>수량</th></tr>
<tr><td>카메라 → 앞판 받침</td><td>M2 × 10~12 나사 (너트 없음)</td><td>4</td></tr>
<tr><td>앞판 → 팔</td><td>M3 × 12, 팔의 Ø2.8 구멍에 박음</td><td>4</td></tr>
<tr><td>위쪽 축</td><td>M3 × 20 + 너트 (살짝만 조임)</td><td>2</td></tr>
<tr><td>아래 핀</td><td>M3 × 20 + 와셔 + 너트</td><td>2</td></tr>
<tr><td>받침 → 바닥판</td><td>M3 + 너트, 가로 70 · 앞뒤 56</td><td>4</td></tr></table>
</div><div>
<ol><li>받침을 로봇 바닥판에 고정</li><li>팔 2개를 앞판 뒤 양옆에 고정 (돌기가 바깥)</li>
<li>앞판을 기둥 사이에 넣고 위쪽 축 볼트 체결</li><li>아래 핀을 원하는 홈에 앉힘</li>
<li>센서 장착: 초음파 → 레이더 → 카메라</li></ol>
<p class="cap">팔을 센서보다 먼저 답니다. 카메라를 달면 LED 기판이 위쪽 볼트를 가립니다.<br>
출력: 받침은 바닥판을 아래로, 팔은 눕혀서 돌기가 위로. 서포트 없음, 레이어 0.2, 벽 3줄, PLA.</p>
</div></div>

<h2>6. 확인한 것과 남은 것</h2>
<div class="two"><div class="ok"><b>확인함 (계산)</b><ul>
<li>모든 STL이 닫힌 한 덩어리</li><li>앞판 볼트 구멍 Ø3.4, 간격 70 × 90이 팔 구멍과 일치</li>
<li>레이더 홈 한쪽 여유 약 0.4, 초음파 구멍 한쪽 여유 0.3</li>
<li>모든 홈에서 7 들면 핀이 톱니를 넘음</li><li>앞판 아래와 받침 바닥 사이 최소 3.6</li></ul></div>
<div class="note"><b>남은 것</b><ul>
<li>거치대와 팔을 출력해 끼워 보기 (팔 1개 먼저 권장)</li><li>카메라 나사 가로 간격 21, 초음파 원통 간격 26 실측</li>
<li>카메라 실제 화각, 레이더 세로 빔 폭</li><li>실제 레이더의 바닥 반사 측정 → 거치대 각도 확정</li>
<li>받침 높이 115가 2층 판과 간섭하는지</li><li>옆에서 나오는 사람 감지</li></ul></div></div>
</body></html>'''


def main():
    os.makedirs(DIST, exist_ok=True)
    hp = os.path.join(DIST, 'report.html')
    open(hp, 'w', encoding='utf-8').write(html())
    pdf = os.path.join(DIST, 'front_sensor_mount_report.pdf')
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={pdf}', 'file://' + hp], check=True, capture_output=True)
    z = os.path.join(DIST, 'front_sensor_mount.zip')
    items = [(pdf, 'front_sensor_mount_report.pdf'),
             ('front_panel.stl', '1_print_these/front_panel.stl'), ('rack/rack_base.stl', '1_print_these/rack_base.stl'),
             ('rack/rack_arm.stl', '1_print_these/rack_arm.stl'),
             ('yoke/yoke_base.stl', '2_alternatives/yoke/yoke_base.stl'), ('yoke/yoke_arm.stl', '2_alternatives/yoke/yoke_arm.stl'),
             ('yoke/preview.png', '2_alternatives/yoke/preview.png'),
             ('front_bracket.stl', '2_alternatives/fixed_75deg/front_bracket.stl'),
             ('front_assembly_preview.png', '2_alternatives/fixed_75deg/preview.png'),
             ('../radar_stand/slider.html', '3_source/radar_angle_slider.html')]
    items += [(f'stand/{n}', f'2_alternatives/pin_slot_kickstand/{n}') for n in sorted(os.listdir(os.path.join(HERE, 'stand')))]
    items += [(n, f'3_source/{n}') for n in ('front_panel.py', 'rack_stand.py', 'yoke_stand.py', 'tilt_stand.py', 'front_bracket.py')]
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for src, arc in items:
            zf.write(src if os.path.isabs(src) else os.path.join(HERE, src), arc)
    print(pdf, round(os.path.getsize(pdf) / 1e6, 2), 'MB')
    print(z, round(os.path.getsize(z) / 1e6, 1), 'MB,', len(items), 'files')


if __name__ == '__main__':
    main()
