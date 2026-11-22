#!/usr/bin/env python3
"""Build the assembly guide PDF and the zip bundle.

  python3 hardware/make_guide.py   -> hardware/dist/front_sensor_mount_guide.pdf, hardware/dist/front_sensor_mount.zip
"""
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import front_panel as fp  # noqa: E402
import rack_stand as rs  # noqa: E402

DIST = os.path.join(HERE, 'dist')
P = fp.P


def panel_svg():
    k, m = 3.6, 30                      # px per mm, margin
    W, H = P['W'], P['H']
    X = lambda x: m + 90 + (x + W / 2) * k
    Y = lambda y: m + (H - y) * k
    o = [f'<svg viewBox="0 0 {int(2 * m + 180 + W * k + 150)} {int(2 * m + H * k)}" xmlns="http://www.w3.org/2000/svg" class="fig">']
    o.append(f'<rect x="{X(-W / 2)}" y="{Y(H)}" width="{W * k}" height="{H * k}" rx="4" fill="#f6e2cc" stroke="#b5651d" stroke-width="1.5"/>')
    for sx in (-1, 1):
        for by in (P['bolt_y'], H - P['bolt_y']):
            o.append(f'<circle cx="{X(sx * P["bolt_x"])}" cy="{Y(by)}" r="{P["bolt_d"] / 2 * k}" fill="#fff" stroke="#333"/>')
        o.append(f'<circle cx="{X(sx * P["us_pitch"] / 2)}" cy="{Y(P["us_y"])}" r="{P["us_d"] / 2 * k}" fill="#fff" stroke="#333"/>')
        rx = sx * P['cam_pitch'] / 2 - P['cam_rail_w'] / 2
        o.append(f'<rect x="{X(rx)}" y="{Y(P["cam_top"])}" width="{P["cam_rail_w"] * k}" height="{P["cam_rail_len"] * k}" fill="#d9822b" stroke="#333"/>')
        o.append(f'<rect x="{X(sx * P["cam_pitch"] / 2 - 0.9)}" y="{Y(P["cam_top"] - 1)}" width="{1.8 * k}" height="{16 * k}" fill="#fff" stroke="#333" stroke-width="0.6"/>')
    uw, uh = P['us_window']
    o.append(f'<rect x="{X(-uw / 2)}" y="{Y(P["us_y"] + uh / 2)}" width="{uw * k}" height="{uh * k}" fill="#fff" stroke="#333"/>')
    fw, fh, fy = P['ffc']
    o.append(f'<rect x="{X(-fw / 2)}" y="{Y(fy + fh / 2)}" width="{fw * k}" height="{fh * k}" fill="#fff" stroke="#333"/>')
    pw, ph = P['rad_pad_w'], P['rad_pad_h']
    o.append(f'<rect x="{X(-pw / 2)}" y="{Y(P["rad_y"] + ph / 2)}" width="{pw * k}" height="{ph * k}" fill="#d9822b" stroke="#333"/>')
    qw, qh = P['rad_pocket'][:2]
    o.append(f'<rect x="{X(-qw / 2)}" y="{Y(P["rad_y"] + qh / 2)}" width="{qw * k}" height="{qh * k}" fill="#fbf3e8" stroke="#333" stroke-width="0.8"/>')
    o.append(f'<rect x="{X(-12.9)}" y="{Y(P["rad_y"] + 8)}" width="{6 * k}" height="{16 * k}" fill="#fff" stroke="#333" stroke-width="0.6"/>')
    right = X(W / 2) + 16
    for y, t in ((P['rad_y'], '레이더 받침: 높이 84, 위로 10°'), (P['cam_top'] - 9, '카메라 받침 2줄: 높이 50~68, 위로 15°'),
                 (fy, '리본 케이블 구멍 18 × 4'), (P['us_y'], '초음파 구멍 Ø16.6 × 2, 높이 16, 0°')):
        o.append(f'<line x1="{X(W / 2) - 6}" y1="{Y(y)}" x2="{right - 4}" y2="{Y(y)}" stroke="#888" stroke-dasharray="3 3"/>')
        o.append(f'<text x="{right}" y="{Y(y) + 4}" class="lab">{t}</text>')
    o.append(f'<text x="{X(-W / 2) - 8}" y="{Y(H - 5) + 4}" class="lab" text-anchor="end">M3 구멍 Ø3.4</text>')
    o.append(f'<text x="{X(-W / 2) - 8}" y="{Y(5) + 4}" class="lab" text-anchor="end">가로 70 · 세로 90</text>')
    o.append(f'<text x="{X(0)}" y="{Y(0) + 20}" class="lab" text-anchor="middle">폭 80 mm (앞에서 본 모습, 높이 100 mm, 두께 3 mm)</text>')
    o.append('</svg>')
    return '\n'.join(o)


CAM_SVG = '''<svg viewBox="0 0 640 300" xmlns="http://www.w3.org/2000/svg" class="fig">
<text x="126" y="50" class="lab" text-anchor="middle">LED 통</text><text x="250" y="28" class="lab" text-anchor="middle">렌즈</text><text x="374" y="50" class="lab" text-anchor="middle">LED 통</text>
<g fill="#bfe3d6" stroke="#0f6e56">
<rect x="76" y="62" width="100" height="100" rx="6"/><rect x="324" y="62" width="100" height="100" rx="6"/>
<rect x="220" y="58" width="60" height="112" rx="4"/><rect x="212" y="36" width="76" height="30" rx="6"/>
<rect x="66" y="162" width="136" height="8"/><rect x="298" y="162" width="136" height="8"/><rect x="187.5" y="170" width="125" height="8"/></g>
<g fill="#d8d6cf" stroke="#5f5e5a"><rect x="182.5" y="178" width="30" height="15"/><rect x="287.5" y="178" width="30" height="15"/><rect x="50" y="193" width="400" height="15"/></g>
<g fill="#f0997b" stroke="#993c1d"><rect x="190" y="155" width="15" height="7" rx="2"/><rect x="195" y="162" width="5" height="28"/><rect x="295" y="155" width="15" height="7" rx="2"/><rect x="300" y="162" width="5" height="28"/></g>
<line x1="540" y1="190" x2="540" y2="90" stroke="#333" stroke-width="1.5"/><path d="M534 100 L540 86 L546 100" fill="none" stroke="#333" stroke-width="1.5"/>
<text x="540" y="76" class="lab" text-anchor="middle">앞 (로봇이 보는 쪽)</text>
<rect x="50" y="240" width="14" height="14" fill="#d8d6cf" stroke="#5f5e5a"/><text x="72" y="252" class="lab">출력한 앞판과 받침 2줄</text>
<rect x="250" y="240" width="14" height="14" fill="#bfe3d6" stroke="#0f6e56"/><text x="272" y="252" class="lab">카메라 (기판, 렌즈, LED)</text>
<rect x="450" y="240" width="14" height="14" fill="#f0997b" stroke="#993c1d"/><text x="472" y="252" class="lab">M2 나사</text>
</svg>'''


BASIS = """
<h2 class="pb">3. 설계 근거: 시뮬레이션과 계산 결과</h2>
<p>배치와 각도는 감으로 정하지 않고 아래 두 결과를 근거로 정했어요. 무엇으로 확인했고 무엇은 아직인지도 같이 적어요.</p>
<table><tr><th>근거</th><th>방법</th><th>상태</th></tr>
<tr><td>가. 2D 주행 시뮬레이션</td><td>주차된 차 사이에서 사람이 나오는 상황 1,818건을 계산 (sim2d, doc2test)</td><td>완료</td></tr>
<tr><td>나. 빔 형상 계산</td><td>센서 높이·고개 각도·빔 폭으로 사람과 바닥이 빔에 드는 범위를 계산 (radar_stand, slider.html)</td><td>완료</td></tr>
<tr><td>다. Gazebo 3D</td><td>선배 맵에서 키보드 주행, 걷는 사람, 레이더 판독까지 실행</td><td>높이·각도 조합 실험은 아직 안 돌림</td></tr>
<tr><td>라. 실물 측정</td><td>실제 레이더로 바닥 반사와 감지 거리 측정</td><td>아직 안 함</td></tr></table>

<h3>3-1. 2D 주행 시뮬레이션에서 나온 것</h3>
<table><tr><th>설계</th><th>내용</th><th>정면 충돌이 난 속도 조합 (35개 중)</th></tr>
<tr><td>A</td><td>전방 레이더(좌우 ±60°), 남은 시간 2.5초 규칙</td><td>26</td></tr>
<tr><td>B</td><td>옆을 보는 센서 추가 (가정)</td><td>14</td></tr>
<tr><td>C</td><td>B + 1.5 m 안이면 무조건 정지</td><td>2</td></tr></table>
<p>충돌 코스에 있는 사람은 로봇에서 보이는 각도가 변하지 않아요. 사람 속도 <i>v<sub>p</sub></i>, 로봇 속도 <i>v<sub>r</sub></i>일 때:</p>
<div class="eq"><math display="block"><mi>tan</mi><mi>θ</mi><mo>=</mo><mfrac><msub><mi>v</mi><mi>p</mi></msub><msub><mi>v</mi><mi>r</mi></msub></mfrac></math></div>
<p>그래서 좌우 ±60° 레이더에는 <i>v<sub>r</sub></i> &gt; 0.58 <i>v<sub>p</sub></i>일 때만 사람이 들어와요. 로봇이 느릴수록 사람이 빔 밖에 있어요.</p>
<table><tr><th>시뮬레이션 결과</th><th>앞판 설계에 반영한 것</th></tr>
<tr><td>충돌 원인이 좌우 시야각이었음</td><td>레이더의 좌우 ±60°를 하나도 가리지 않게 했어요. 레이더를 맨 위 가운데에 두고, 받침을 12.5 mm 높여 카메라 렌즈와 LED 통을 빔 밖으로 뺐어요.</td></tr>
<tr><td>"1.5 m 안이면 정지" 규칙이 충돌 조합을 14에서 2로 줄임</td><td>1.5 m 거리에서 사람이 빔에 확실히 들어오는지를 각도 선정 기준으로 삼았어요 (3-2).</td></tr>
<tr><td>옆 센서(설계 B, C)는 가정이었음</td><td>이 앞판은 전방만 봐요. 옆에서 나오는 사람 감지는 이 설계로 해결되지 않은 남은 문제예요.</td></tr></table>

<h3>3-2. 빔 형상 계산에서 나온 것</h3>
<p>레이더 높이 0.15 m, 사람 키 165 cm로 계산했어요. 레이더의 세로 빔 폭은 확인이 안 돼서 좁은 경우(±30° 가정)와 설명서 값(±60°) 두 가지로 냈어요.</p>
<table><tr><th rowspan="2">레이더 고개 각도</th><th colspan="3">세로 빔 ±30° (가정)</th><th colspan="3">세로 빔 ±60° (설명서)</th></tr>
<tr><th>바닥이 빔에 드는 거리</th><th>몸 절반이 빔에 드는 거리</th><th>1.5 m에서 몸이 빔에 든 비율</th><th>바닥</th><th>몸 절반</th><th>1.5 m 비율</th></tr>
<tr><td>0°</td><td>0.26 m부터</td><td>1.17 m부터</td><td>62%</td><td>0.09 m</td><td>0.39 m</td><td>100%</td></tr>
<tr><td>10° (앞판에 넣은 값)</td><td>0.41 m부터</td><td>0.81 m부터</td><td>85%</td><td>0.13 m</td><td>0.25 m</td><td>100%</td></tr>
<tr><td>25° (거치대 15° 홈)</td><td>1.71 m부터</td><td>0.55 m부터</td><td>99%</td><td>0.21 m</td><td>0.07 m</td><td>100%</td></tr></table>
<ul><li><b>사람 감지는 어느 각도에서도 돼요.</b> 1.5 m에서 몸의 62~100%가 빔 안이에요. 각도가 사람 감지를 좌우하지는 않아요.</li>
<li><b>각도가 바꾸는 것은 바닥이에요.</b> 빔이 좁다면 고개를 들수록 바닥이 빔에서 멀어져요 (0.26 → 0.41 → 1.71 m). 빔이 설명서대로 넓다면 어느 각도든 바닥이 빔 안이에요.</li>
<li>어느 쪽인지는 계산으로 못 정해요. 그래서 <b>각도를 고정하지 않고 거치대로 바꿀 수 있게</b> 만들었어요. 실물로 재면서 맞추기 위해서예요.</li></ul>
<table><tr><th>센서</th><th>계산 결과</th><th>설계에 반영한 것</th></tr>
<tr><td>카메라 (세로 ±24° 가정)</td><td>15°: 머리가 1.8 m부터 찍힘, 바닥은 0.9 m 앞부터 보임<br>30°: 머리가 1.1 m부터 찍힘, 바닥은 안 보임</td><td>앞판에 15°를 넣고, 거치대로 30°까지 올릴 수 있게 했어요.</td></tr>
<tr><td>초음파 (약 ±15°)</td><td>0°, 15°: 1 m 앞에서 바닥 높이까지 봄<br>30°: 1 m 앞에서 높이 0.42 m 아래를 못 봄</td><td>앞판에서 0°로 두고, 거치대 권장 각도를 15° 이하로 잡았어요.</td></tr></table>
<div class="note"><b>이 계산이 말해 주지 않는 것.</b> 빔 안에 들어왔다고 실제 센서가 잡는다는 뜻은 아니에요. 실제 레이더가 바닥 반사를 사람으로 읽는지, 카메라 화각이 실제로 몇 도인지는 실물로 재야 해요. Gazebo에서 높이·각도 조합을 돌리는 실험(radar_stand/sweep.py)도 만들어만 두고 아직 실행하지 않았어요.</div>
"""


def renumber(body):
    import re
    for n in range(11, 2, -1):
        body = re.sub(r'(<h2(?: class="pb")?>)%d\. ' % n, r'\g<1>%d. ' % (n + 1), body)
    body = re.sub(r'<h3>4-(\d)\.', r'<h3>5-\1.', body)
    return body


def notch_fig(path):
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    v, _ = rs.base(0.4)
    m = np.abs(np.abs(v[:, 2]) - 43.5) < 0.45
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    ax.scatter(v[m][:, 0], v[m][:, 1], s=1.2, c='#333')
    for a in rs.LEANS:
        p = rs.pin_at(a)
        ax.add_patch(plt.Circle(p, 1.5, color='#c8323c'))
        ax.add_patch(plt.Circle((p[0], p[1] + rs.LIFT), 1.5, fill=False, color='#1f6fb5'))
        ax.text(p[0], p[1] - 5.5, f'{a}°', ha='center', fontsize=10)
    ax.add_patch(plt.Circle((0, rs.TOP), 1.5, color='#c8323c'))
    ax.set_aspect('equal'); ax.set_xlim(-58, 20); ax.set_ylim(0, 112); ax.grid(alpha=.25)
    ax.set_xlabel('mm (front is left)'); ax.set_ylabel('mm above the base underside')
    plt.tight_layout(); plt.savefig(path, dpi=130); plt.close(fig)


def _html_raw():
    rows = ''.join(f'<tr><td>{a}°</td><td>{-rs.pin_at(a)[0]:.1f}</td><td>{rs.pin_at(a)[1]:.1f}</td>'
                   f'<td>{15 + a}°</td><td>{10 + a}°</td><td>{a}°</td></tr>' for a in rs.LEANS)
    return f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>앞단 센서판과 거치대 설계 보고서</title>
<style>
@page {{ size: A4; margin: 16mm 15mm 16mm 15mm; }}
body {{ font-family: "Noto Sans CJK KR", sans-serif; font-size: 10.5pt; line-height: 1.6; color: #1b232c; }}
h1 {{ font-size: 21pt; margin: 0 0 2mm; }} .sub {{ color: #5d6b78; margin: 0 0 6mm; }}
h2 {{ font-size: 14pt; margin: 8mm 0 2mm; padding-bottom: 1mm; border-bottom: 1.5px solid #0f7f8c; break-after: avoid; }}
h3 {{ font-size: 11.5pt; margin: 5mm 0 1mm; break-after: avoid; }}
p {{ margin: 1.5mm 0; }} ul, ol {{ margin: 1mm 0 2mm; padding-left: 6mm; }} li {{ margin: 0.6mm 0; }}
table {{ border-collapse: collapse; width: 100%; margin: 2mm 0 3mm; font-size: 9.6pt; break-inside: avoid; }}
th, td {{ border: 0.6px solid #c5ccd3; padding: 1.4mm 2mm; text-align: left; vertical-align: top; }}
th {{ background: #eef2f5; font-weight: 600; }}
.fig {{ display: block; width: 100%; margin: 2mm 0; }} img.fig {{ break-inside: avoid; }}
.lab {{ font-family: "Noto Sans CJK KR", sans-serif; font-size: 12px; fill: #1b232c; }}
.cap {{ font-size: 9pt; color: #5d6b78; margin: 0 0 3mm; }}
.note {{ background: #fff6e5; border-left: 3px solid #d9822b; padding: 2mm 3mm; margin: 2mm 0 3mm; break-inside: avoid; }}
.ok {{ background: #eaf6f0; border-left: 3px solid #2c7a4b; padding: 2mm 3mm; margin: 2mm 0 3mm; break-inside: avoid; }}
math {{ font-size: 12pt; }} .eq {{ text-align: center; margin: 2mm 0; }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }}
section {{ break-inside: auto; }} .pb {{ break-before: page; }}
</style></head><body>

<h1>앞단 센서판과 거치대 설계 보고서</h1>
<p class="sub">순찰 로봇 앞단 (레이더 · 카메라 · 초음파) · 2026-11-22 기준 · 단위 mm</p>

<div class="ok"><b>한 줄 요약.</b> 이미 뽑은 앞판에 센서 3개를 달고, 팔 2개로 거치대 받침에 매달아요. 받침 아래 톱니 홈 7개 중 어디에 핀을 걸치느냐로 각도를 0~30° 사이에서 5° 단위로 바꿔요. 센서 배치와 각도는 2D 주행 시뮬레이션(1,818건)과 빔 형상 계산 결과를 근거로 정했어요 (3장). Gazebo 3D와 실물로는 아직 확인하지 않았어요.</div>

<h2>1. 구성품</h2>
<table><tr><th>부품</th><th>파일</th><th>수량</th><th>상태</th><th>크기</th></tr>
<tr><td>앞판</td><td>front_panel.stl</td><td>1</td><td>출력 완료</td><td>80 × 100 × 19</td></tr>
<tr><td>거치대 받침</td><td>rack_base.stl</td><td>1</td><td>출력 필요</td><td>94 × 69 × 115</td></tr>
<tr><td>팔</td><td>rack_arm.stl</td><td>2</td><td>출력 필요</td><td>100 × 18 × 10</td></tr></table>

<h3>필요한 볼트</h3>
<table><tr><th>어디</th><th>규격</th><th>수량</th><th>방법</th></tr>
<tr><td>카메라 → 앞판 받침</td><td>M2 × 10~12 나사</td><td>4 (최소 2)</td><td>받침 홈에 돌려 박음. 너트 없음</td></tr>
<tr><td>앞판 → 팔</td><td>M3 × 12</td><td>4</td><td>팔의 Ø2.8 구멍에 돌려 박음. 너트 없음</td></tr>
<tr><td>위쪽 축</td><td>M3 × 20 + 너트</td><td>2</td><td>살짝만 조임 (들려야 함)</td></tr>
<tr><td>아래 핀</td><td>M3 × 20 + 와셔 + 너트</td><td>2</td><td>각도 정한 뒤 꽉 조임</td></tr>
<tr><td>받침 → 로봇 바닥판</td><td>M3 + 너트</td><td>4</td><td>가로 70 · 앞뒤 56 간격</td></tr></table>

<h2>2. 부품 실측값</h2>
<table><tr><th>부품</th><th>모델</th><th>가로 × 세로 × 높이</th><th>출처</th></tr>
<tr><td>레이더</td><td>HLK-LD2410C</td><td>21.91 × 15.93</td><td>팀 측정 기록지</td></tr>
<tr><td>카메라</td><td>NoIR 5MP (YR-030), 적외선 LED 2개 포함</td><td>73.59 × 24.09 × 26.14</td><td>팀 측정 기록지</td></tr>
<tr><td>초음파</td><td>HC-SR04</td><td>45.02 × 20.00 × 14.89</td><td>팀 측정 기록지</td></tr></table>
<p>기록지에 없어서 다른 데서 가져온 값은 세 가지예요.</p>
<ul><li>초음파 원통 지름 16, 원통 중심 간격 26: 시판 HC-SR04 브래킷 규격.</li>
<li>카메라 나사 구멍 가로 간격 약 21, 세로 간격 약 13: 팀이 보낸 정면 사진에서 읽은 값 (오차 ±1).</li>
<li>레이더 감지 각도 ±60°, 최대 5 m: LD2410C 설명서.</li></ul>

@@BASIS@@
<h2>3. 앞판 배치</h2>
{panel_svg()}
<p class="cap">앞에서 본 앞판. 주황색은 앞으로 솟은 받침, 흰색은 뚫린 구멍이에요.</p>
<img class="fig" src="../front_panel_preview.png">
<p class="cap">앞판 3D 모습 (앞, 옆, 뒤).</p>

<h2>4. 센서 고정 방법</h2>
<h3>4-1. 카메라 (가운데)</h3>
{CAM_SVG}
<p class="cap">위에서 내려다본 단면. 렌즈와 LED 통은 판을 뚫지 않고 앞으로 나와 있어요.</p>
<ol><li>카메라 네 귀퉁이의 짧은 나사 4개와 뒤쪽 너트를 빼요. LED 기판이 떨어지지 않게 잡아요.</li>
<li>LED 기판과 카메라 기판을 겹친 채로 받침 2줄 위에 대요. 나사 구멍 4개가 받침의 긴 홈 위에 와요.</li>
<li>M2 × 10~12 나사를 앞에서 박아요. 나사가 받침의 홈(폭 1.8)을 파고들어 물려요.</li>
<li>리본 케이블은 아래로 내려 받침 밑의 긴 구멍으로 판 뒤로 넘겨요.</li></ol>
<h3>4-2. 레이더 (맨 위)</h3>
<ol><li>점퍼선을 레이더에 먼저 꽂아요.</li>
<li>선을 받침 왼쪽의 뚫린 구멍(6 × 16)으로 판 뒤로 빼요. 핀이 옆으로 누운 형태면 받침 옆의 트인 홈으로 빼요.</li>
<li>기판을 홈(22.7 × 16.7, 깊이 1.4)에 안테나 면이 앞을 보게 끼워요.</li>
<li>나사 구멍이 없는 기판이라 양면테이프나 글루건으로 고정해요.</li></ol>
<h3>4-3. 초음파 (맨 아래)</h3>
<ol><li>기판을 판 <b>뒤</b>에 두고 은색 원통 2개를 구멍(Ø16.6)으로 앞에 내밀어요.</li>
<li>가운데 네모 구멍은 기판의 은색 부품(크리스털)이 걸리지 않게 뚫은 자리예요.</li>
<li>핀이 아래로 나오니 판 뒤에서 점퍼선을 꽂아요. Echo 핀은 5 V라서 3.3 V 보드에 바로 꽂으면 안 돼요 (저항 2개로 낮춤).</li>
<li>헐거우면 뒤에서 글루건으로 고정해요.</li></ol>

<h2 class="pb">5. 위치를 이렇게 정한 이유</h2>
<table><tr><th>결정</th><th>이유</th></tr>
<tr><td>레이더를 맨 위</td><td>바닥과 바퀴·모터에서 가장 멀어요. 바닥 반사와 진동을 사람으로 잘못 읽는 일을 줄여요. 사람 감지의 주 센서라 가장 좋은 자리를 줬어요.</td></tr>
<tr><td>레이더 받침을 12.5 mm 높임</td><td>카메라 렌즈와 LED 통이 26 mm 튀어나와요. 레이더가 판에 붙어 있으면 이것들이 레이더 빔(±60°) 안에 들어와요. 받침을 높여 렌즈는 약 71°, LED 통은 약 68° 방향으로 빔 밖에 두었어요.</td></tr>
<tr><td>카메라를 가운데</td><td>전체 폭이 73.59 mm로 가장 넓어서 판 폭(80)을 정하는 부품이에요. 레이더와 초음파 사이에 두면 케이블이 위아래로 안 겹쳐요.</td></tr>
<tr><td>초음파를 맨 아래, 0°</td><td>낮은 장애물(턱, 볼라드)을 잡는 역할이에요. 빔이 좁아서(약 ±15°) 위로 기울이면 낮은 물체와 정면 벽을 놓쳐요.</td></tr>
<tr><td>세 센서를 가운데 세로줄에</td><td>카메라에 보인 사람과 레이더가 잰 거리가 같은 방향이 돼요.</td></tr>
<tr><td>판 폭 80</td><td>카메라 73.59 + 양쪽 여유. 볼트 구멍은 LED 통 바깥(가운데에서 35)에 두었어요.</td></tr></table>

<h2>6. 각도를 이렇게 정한 이유</h2>
<p>로봇이 낮아서 센서를 정면으로 달면 사람의 다리만 보여요. 센서마다 보는 폭이 달라서 필요한 각도도 달라요.</p>
<table><tr><th>센서</th><th>위아래로 보는 폭</th><th>판에 넣은 각도</th><th>이유</th></tr>
<tr><td>카메라</td><td>좁음 (약 ±24° 가정)</td><td>위로 15°</td><td>가까운 사람의 상체와 머리가 화면에 들어오게</td></tr>
<tr><td>레이더</td><td>넓음 (±60°)</td><td>위로 10°</td><td>사람은 어느 각도든 빔 안. 바닥 반사를 줄이는 쪽으로</td></tr>
<tr><td>초음파</td><td>아주 좁음 (약 ±15°)</td><td>0°</td><td>정면 장애물용</td></tr></table>
<p>카메라 높이 <i>h</i>, 고개 각도 <i>θ</i>, 세로 화각의 절반 <i>α</i>일 때, 거리 <i>d</i>에서 키 <i>H</i>인 사람의 머리까지 찍히는 조건:</p>
<div class="eq"><math display="block"><mi>θ</mi><mo>≥</mo><mi>arctan</mi><mo>(</mo><mfrac><mrow><mi>H</mi><mo>−</mo><mi>h</mi></mrow><mi>d</mi></mfrac><mo>)</mo><mo>−</mo><mi>α</mi></math></div>
<p>레이더 높이 <i>h</i>, 세로 빔 반각 <i>β</i>일 때 바닥이 빔에 들어오기 시작하는 거리:</p>
<div class="eq"><math display="block"><msub><mi>d</mi><mtext>바닥</mtext></msub><mo>=</mo><mfrac><mi>h</mi><mrow><mi>tan</mi><mo>(</mo><mi>β</mi><mo>−</mo><mi>θ</mi><mo>)</mo></mrow></mfrac></math></div>
<table><tr><th>카메라 최종 각도</th><th>165 cm 사람 머리가 찍히기 시작하는 거리</th></tr>
<tr><td>15° (거치대 0°)</td><td>약 1.8 m부터</td></tr><tr><td>30° (거치대 15°)</td><td>약 1.1 m부터</td></tr></table>
<p class="cap">카메라 높이 0.15 m, 세로 화각 ±24°로 가정한 계산이에요. 실제 화각은 확인이 필요해요. 계산 결과 전체는 3-2에 있어요.</p>

<h2 class="pb">7. 거치대</h2>
<img class="fig" src="../rack/preview.png">
<p class="cap">15°로 걸친 앞·뒤 모습과 0°, 15°, 30° 옆모습 (옆모습은 왼쪽이 앞).</p>
<h3>구조</h3>
<ul><li><b>위쪽 고정</b>: 양옆 기둥 꼭대기의 축에 앞판이 매달려요. 축 구멍은 세로로 7 mm 길쭉해요.</li>
<li><b>아래 턱</b>: 받침 아래에 톱니 홈 7개가 앞으로 갈수록 높아지게 나 있어요. 앞판 아래쪽 핀을 홈에 걸쳐요.</li>
<li><b>팔</b>: 앞판에는 옆으로 축을 꿸 자리가 없어요. 팔이 앞판 볼트 구멍 4개에 붙어서 축 구멍과 핀 구멍을 만들어 줘요.</li></ul>
<div class="two"><div>
<img class="fig" src="notches.png">
<p class="cap">받침 옆판 단면. 빨강은 핀이 앉은 자리, 파랑은 7 mm 들었을 때.</p></div><div>
<p>축에서 핀까지 거리 <i>L</i> = 80, 축 높이 98일 때 각도 <i>θ</i>의 홈 위치:</p>
<div class="eq"><math display="block"><mi>x</mi><mo>=</mo><mi>L</mi><mi>sin</mi><mi>θ</mi><mo>,</mo><mspace width="1em"/><mi>z</mi><mo>=</mo><mn>98</mn><mo>−</mo><mi>L</mi><mi>cos</mi><mi>θ</mi></math></div>
<p>아래를 앞으로 밀면 위로도 뜨기 때문에 홈이 계단처럼 올라가요. 평평한 바닥에 금만 그으면 안 걸려요.</p></div></div>
<table><tr><th>홈</th><th>축보다 앞으로</th><th>바닥에서 높이</th><th>카메라</th><th>레이더</th><th>초음파</th></tr>{rows}</table>
<div class="ok"><b>권장: 15° 홈.</b> 카메라가 30°를 봐서 화이트보드 계획과 같아요. 초음파는 15°까지는 빔 가장자리가 정면에 걸려요. 20° 이상은 초음파가 낮은 물체와 벽을 놓치기 시작해요.</div>
<h3>각도 바꾸는 법</h3>
<ol><li>아래 핀의 너트를 풀어요.</li><li>앞판을 위로 7 mm 들어요.</li><li>아래를 앞뒤로 밀어 원하는 홈 위에 맞추고 내려놓아요.</li><li>아래 핀의 너트를 다시 조여요. 안 조이면 주행 중 덜컹할 때 빠질 수 있어요.</li></ol>

<h2>8. 조립 순서</h2>
<ol><li>받침을 로봇 바닥판에 M3 4개로 고정해요.</li>
<li>팔 2개를 앞판 뒤 양옆에 M3 × 12 4개로 달아요. 동그란 돌기가 바깥을 보게 해요.</li>
<li>앞판을 받침 기둥 사이에 넣고 위쪽 축 볼트 2개를 꿰어요. 살짝만 조여요.</li>
<li>아래 핀 볼트 2개를 팔의 아래 구멍에 꿰고 원하는 홈에 앉혀요.</li>
<li>센서를 달아요: 초음파 → 레이더 → 카메라 순서가 편해요.</li>
<li>케이블을 받침 가운데 뚫린 곳으로 아래와 뒤로 빼요.</li></ol>
<p>팔을 센서보다 먼저 다는 이유는, 카메라를 달면 LED 기판이 위쪽 볼트를 가리기 때문이에요.</p>

<h2>9. 출력 설정</h2>
<table><tr><th>부품</th><th>놓는 방향</th><th>서포트</th></tr>
<tr><td>rack_base</td><td>바닥판을 아래로</td><td>없음</td></tr>
<tr><td>rack_arm × 2</td><td>눕혀서, 동그란 돌기가 위로</td><td>없음</td></tr></table>
<p>레이어 0.2, 벽 3줄, 채움 20~30%, PLA. STL은 OrcaSlicer에 바로 끌어다 놓으면 돼요.</p>

<h2>10. 확인한 것과 못 한 것</h2>
<div class="two"><div class="ok"><b>확인함 (계산)</b><ul>
<li>모든 STL이 닫힌 한 덩어리</li><li>앞판 볼트 구멍 Ø3.4, 간격 70 × 90</li>
<li>레이더 홈 22.7 × 16.7 (한쪽 여유 약 0.4)</li><li>초음파 구멍 Ø16.6 (한쪽 여유 0.3)</li>
<li>모든 홈에서 7 mm 들면 핀이 톱니를 넘음</li><li>앞판 아래와 받침 바닥 사이 최소 3.6</li></ul></div>
<div class="note"><b>확인 못 함</b><ul>
<li>거치대와 팔은 출력해서 끼워 보지 않았어요</li><li>카메라 나사 가로 간격 21 (사진에서 읽음)</li>
<li>초음파 원통 간격 26 (검색값)</li><li>카메라 실제 화각</li>
<li>실제 레이더가 바닥 반사를 내는지 (실물 측정 필요)</li><li>받침 높이 115가 2층 판과 부딪히는지</li></ul></div></div>
<p>팔과 기둥 사이 틈을 0으로 잡았어요. 빡빡하면 팔의 동그란 돌기를 사포로 살짝 갈아요. 전체를 뽑기 전에 팔 1개만 먼저 뽑아 앞판 구멍과 맞는지 보면 안전해요.</p>

<h2>11. 묶음 파일 내용</h2>
<table><tr><th>폴더</th><th>내용</th></tr>
<tr><td>1_print_these</td><td>front_panel.stl (출력 완료), rack_base.stl, rack_arm.stl</td></tr>
<tr><td>2_alternatives</td><td>요크 거치대, 핀·홈·버팀대 3안, 75° 고정 받침. 지금은 안 써요</td></tr>
<tr><td>3_source</td><td>치수를 바꿔 다시 만드는 파이썬 스크립트. 맨 위 숫자만 고치면 돼요</td></tr></table>
</body></html>'''


def html():
    return renumber(_html_raw()).replace('@@BASIS@@', BASIS)


def main():
    os.makedirs(DIST, exist_ok=True)
    notch_fig(os.path.join(DIST, 'notches.png'))
    hp = os.path.join(DIST, 'guide.html')
    open(hp, 'w', encoding='utf-8').write(html())
    pdf = os.path.join(DIST, 'front_sensor_mount_guide.pdf')
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={pdf}', 'file://' + hp], check=True, capture_output=True)
    z = os.path.join(DIST, 'front_sensor_mount.zip')
    items = [(pdf, 'front_sensor_mount_guide.pdf'),
             ('front_panel.stl', '1_print_these/front_panel.stl'), ('rack/rack_base.stl', '1_print_these/rack_base.stl'),
             ('rack/rack_arm.stl', '1_print_these/rack_arm.stl'),
             ('yoke/yoke_base.stl', '2_alternatives/yoke/yoke_base.stl'), ('yoke/yoke_arm.stl', '2_alternatives/yoke/yoke_arm.stl'),
             ('yoke/preview.png', '2_alternatives/yoke/preview.png'),
             ('front_bracket.stl', '2_alternatives/fixed_75deg/front_bracket.stl'),
             ('front_assembly_preview.png', '2_alternatives/fixed_75deg/preview.png')]
    items += [(f'stand/{n}', f'2_alternatives/pin_slot_kickstand/{n}') for n in sorted(os.listdir(os.path.join(HERE, 'stand')))]
    items += [(n, f'3_source/{n}') for n in ('front_panel.py', 'rack_stand.py', 'yoke_stand.py', 'tilt_stand.py', 'front_bracket.py')]
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for src, arc in items:
            zf.write(src if os.path.isabs(src) else os.path.join(HERE, src), arc)
    print(pdf, round(os.path.getsize(pdf) / 1e6, 2), 'MB')
    print(z, round(os.path.getsize(z) / 1e6, 1), 'MB,', len(items), 'files')


if __name__ == '__main__':
    main()
