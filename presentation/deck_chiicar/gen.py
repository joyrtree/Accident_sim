#!/usr/bin/env python3
"""Write the 치이CaR deck files under root/project and a local preview. usage: python3 gen.py"""
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent
ROOT = HERE / 'root' / 'project'
B = dict(map='c6bd0879c50dbd942553e5d3983f3696', sim='2363251941a6801714a2cb89299fe12a',
         ureka_wall='5ef33810e6911387067c61ef2ccdda2c', ureka_sim='53dc9853787600a12e3460fd4976ce01',
         sfo_team='1b0563c1e4f557bac24239ed4902e57f', sfo_cad='b75a1aa763f61ecf5c5451a93b60bd5c',
         sfo_machine='032c5c8f12cbde0b968fc7e04ad93e4e', bjd='03e5ea911037d99bef05773f4afd37eb',
         camera='48a443113aa343e751d58531426fd9ab', entrance='cdb75b636b90f59610620f395904ff03',
         robot='2da8300f067b2d3ebc075a833de529e0', mirror='c45ecda2978bb745ba7c88d59bd4b094')

CSS = """body { font-family: 'Noto Sans KR', Arial, sans-serif; color: #2B3A2E; }
section { padding: 88px 128px 88px 128px; background: #FFF8DC; display: flex; flex-direction: column; gap: 26px; }
section.mint { background: #E6F5DB; }
section.leaf { background: #3A6B4E; color: #FFFBE6; }
h1 { font-family: 'Jua', 'Noto Sans KR', Arial, sans-serif; font-size: 150px; font-weight: 400; line-height: 1.1; color: #2F5D45; }
.leaf h1 { color: #FFF3B0; }
h2 { font-family: 'Jua', 'Noto Sans KR', Arial, sans-serif; font-size: 58px; font-weight: 400; line-height: 1.22; color: #2F5D45; }
.leaf h2 { color: #FFFBE6; }
h3 { font-size: 36px; font-weight: 700; line-height: 1.35; color: #2B3A2E; }
.eyebrow { font-size: 26px; font-weight: 700; color: #3F7A52; letter-spacing: 2px; }
.leaf .eyebrow { color: #CDEBB8; }
.lead { font-size: 38px; line-height: 1.5; color: #3D4F41; }
.leaf .lead { color: #EAF6DF; }
.body { font-size: 32px; line-height: 1.5; color: #3D4F41; }
.small { font-size: 27px; line-height: 1.5; color: #4F6053; }
.foot { font-size: 24px; line-height: 1.45; color: #5F6F62; }
.leaf .foot { color: #CDEBB8; }
.row { display: flex; flex-direction: row; gap: 28px; align-items: stretch; }
.col { display: flex; flex-direction: column; gap: 18px; }
.grow { flex: 1; }
.spacer { flex: 1; }
.card { background: #FFFEF4; border: 3px solid #CFE8BF; border-radius: 36px; padding: 28px 32px; display: flex; flex-direction: column; gap: 12px; }
.card-y { background: #FFEFA6; border: 3px solid #F2D968; border-radius: 36px; padding: 28px 32px; display: flex; flex-direction: column; gap: 12px; }
.card-g { background: #D3EDC3; border: 3px solid #AFD99A; border-radius: 36px; padding: 28px 32px; display: flex; flex-direction: column; gap: 12px; }
.chip { font-size: 25px; font-weight: 700; background: #BFE3AC; color: #1F4630; padding: 6px 20px; border-radius: 999px; align-self: flex-start; }
.chip-y { font-size: 25px; font-weight: 700; background: #FFDF6B; color: #4F3D00; padding: 6px 20px; border-radius: 999px; align-self: flex-start; }
.name { font-family: 'Jua', 'Noto Sans KR', Arial, sans-serif; font-size: 44px; color: #2F5D45; }
.who { font-size: 25px; font-weight: 700; color: #4F6053; }
.pic { border-radius: 32px; border: 6px solid #FFFEF4; object-fit: cover; }
.cap { font-size: 24px; font-weight: 700; color: #3F7A52; }
.slot { border: 4px dashed #8FC47C; border-radius: 40px; background: #F4FBEC; color: #3F7A52; font-size: 26px; font-weight: 700; line-height: 1.4; display: flex; align-items: center; justify-content: center; text-align: center; }
.leaf .slot { background: #4B7D5F; border-color: #CDEBB8; color: #EAF6DF; }
.fill { font-size: 26px; font-weight: 700; line-height: 1.45; color: #7A5A00; background: #FFF3BF; border: 3px dashed #D9A400; border-radius: 20px; padding: 12px 18px; }
.bubble { background: #FFFEF4; border: 3px solid #CFE8BF; border-radius: 44px 44px 44px 12px; padding: 34px 40px; display: flex; flex-direction: column; gap: 16px; }
.bubble-y { background: #FFF3BF; border: 3px solid #F2D968; border-radius: 44px 44px 12px 44px; padding: 34px 40px; display: flex; flex-direction: column; gap: 16px; }
.quote { font-size: 34px; line-height: 1.6; color: #2B3A2E; }
.mark { background: #FFE27A; padding: 0 6px; border-radius: 8px; }
.before { font-size: 26px; color: #6B7A6D; text-decoration: line-through; }
.blob { position: absolute; }
.strip { display: flex; flex-direction: row; gap: 24px; }
"""

S = {}

S['cover'] = f'''<section id="cover" data-transition="fade">
<div class="dot" style="left:1090px; top:-170px; width:980px; height:980px; background:#DDF2CC"></div>
<div class="dot" style="left:-140px; top:800px; width:520px; height:520px; background:#FFEA96"></div>
<div class="slot" style="position:absolute; left:1240px; top:180px; width:560px; height:560px">치이카와 이미지 자리<br>(여기에 넣어 주세요)</div>
<div class="col" style="width:1040px; gap:22px">
<p class="eyebrow">2026 FUTURE VEHICLE GLOBAL LEADERSHIP PROGRAM · TEAM SEMINAR</p>
<h1>치이CaR</h1>
<p class="lead">작은 로봇에서 생긴 질문 하나를 들고,<br>나고야에 다녀왔습니다</p>
</div>
<div class="spacer"></div>
<div class="col" style="width:1040px; gap:8px">
<p class="cap">Automotive World Nagoya 2026 · 제1회 자동차 설계·개발 DX展 · Design &amp; Development 2팀</p>
<p class="foot">박상형(계명대 기계공학) · 홍영기(선문대 미래자동차공학) · 조예린(아주대 미래모빌리티공학) · 김형섭(충북대 정보통신공학)<br>담당 박성호 교수님</p>
</div>
<aside>(10초) 안녕하세요, Design and Development 2팀 치이CaR입니다. 저희는 작은 로봇을 만들다 생긴 질문 하나를 들고 나고야에 다녀왔습니다.</aside>
</section>'''

S['team'] = '''<section id="team" class="mint" data-transition="fade">
<p class="eyebrow">우리 팀 · 참여 동기</p>
<h2>전공이 다른 네 명이, ‘설계’ 하나로 모였습니다</h2>
<div class="row">
<div class="card grow"><p class="name">박상형</p><p class="who">계명대 · 기계공학</p><p class="small">차체와 기구, 하드웨어를 보는 눈</p></div>
<div class="card grow"><p class="name">홍영기</p><p class="who">선문대 · 미래자동차공학</p><p class="small">자동차가 만들어지는 과정을 보는 눈</p></div>
<div class="card grow"><p class="name">조예린</p><p class="who">아주대 · 미래모빌리티공학</p><p class="small">로봇과 시뮬레이션을 보는 눈</p></div>
<div class="card grow"><p class="name">김형섭</p><p class="who">충북대 · 정보통신공학</p><p class="small">센서와 신호, AI를 보는 눈</p></div>
</div>
<div class="row">
<div class="card-y" style="flex:1.5"><p class="chip-y">왜 왔나</p><p class="body">무언가를 만들 때마다 같은 질문에 막혔습니다.<br><b>만들어 보기 전에, 어디까지 알 수 있을까.</b><br>그 답을 가장 먼저 풀고 있는 곳이 설계·개발 DX 전시라고 생각했습니다.</p></div>
<div class="card-g grow"><p class="chip">팀이 함께 정한 관심 분야</p><h3 style="font-size:44px">설계 · 디자인 · 소재</h3><p class="small">전공은 달라도, 셋 다 ‘만들기 전에 정하는 일’입니다.</p></div>
</div>
<aside>(25초) 저희는 기계, 미래자동차, 모빌리티, 정보통신으로 전공이 모두 다릅니다. 그런데 무언가를 만들 때마다 같은 질문에 막혔습니다. 만들어 보기 전에 어디까지 알 수 있을까. 그래서 공동 관심 분야를 설계, 디자인, 소재로 정하고 이 전시에 왔습니다.</aside>
</section>'''

S['before'] = f'''<section id="before" data-transition="fade">
<p class="eyebrow">오기 전에</p>
<h2>질문만 들고 오지 않으려고, 우리 로봇으로 먼저 해 봤습니다</h2>
<div class="row">
<div class="col grow" style="gap:10px"><img class="pic" src="/_blob/{B['map']}" alt="선배가 만든 주차장 3D 맵" style="width:804px; height:430px"><p class="cap">선배가 만든 학교 주차장 3D 맵</p></div>
<div class="col grow" style="gap:10px"><img class="pic" src="/_blob/{B['sim']}" alt="동아리방 PC에서 시뮬레이션을 돌리는 화면" style="width:804px; height:430px"><p class="cap">그 맵에서 사람이 걸어 나오게 하고, 레이더 값을 읽었습니다</p></div>
</div>
<div class="row">
<div class="card grow"><h3>사고 상황 1,818건을 계산</h3><p class="small">실물로는 할 수 없는 실험</p></div>
<div class="card grow"><h3>출력하기 전에 설계 3곳 변경</h3><p class="small">만들기 전에 결함을 찾음</p></div>
<div class="card-y grow"><h3>그리고 남은 질문</h3><p class="small"><b>시뮬레이션을 어디까지 믿어도 될까</b></p></div>
</div>
<aside>(30초) 오기 전에 저희 순찰 로봇으로 먼저 해 봤습니다. 선배가 만든 학교 주차장 3D 맵에서 사람이 차 사이로 걸어 나오는 상황을 만들고, 사고 상황 1,818건을 계산했습니다. 출력하기도 전에 설계가 세 군데 바뀌었습니다. 그런데 질문이 하나 남았습니다. 이 시뮬레이션을 어디까지 믿어도 될까. 이 질문을 들고 왔습니다.</aside>
</section>'''

S['sentence'] = f'''<section id="sentence" class="leaf" data-transition="fade">
<img class="pic" src="/_blob/{B['ureka_wall']}" alt="Ureka Technology 부스 벽의 문구" style="position:absolute; left:128px; top:150px; width:800px; height:704px; border-color:#FFF3B0">
<div class="col" style="margin-left:880px; gap:26px">
<p class="eyebrow">전시장에서 만난 한 문장 · Ureka Technology 부스 벽</p>
<p class="lead" style="font-size:30px">実機になって初めて問題がわかる。<br>その常識をAIとカイゼンする。</p>
<h2 style="font-size:76px; color:#FFF3B0">실물이 되어서야<br>문제를 안다.<br>그 상식을 바꾼다.</h2>
<p class="lead">우리가 들고 온 질문이,<br>벽에 그대로 적혀 있었습니다.</p>
</div>
<aside>(25초) 전시장에서 이 문장 앞에 한참 서 있었습니다. 실물이 되어서야 비로소 문제를 안다, 그 상식을 AI와 개선한다. 저희가 작은 로봇을 만들며 들고 온 질문이, 자동차 회사의 벽에 그대로 적혀 있었습니다. 우리만의 고민이 아니었다는 것, 그게 이번 프로그램에서 가장 크게 느낀 점입니다.</aside>
</section>'''

S['ureka'] = f'''<section id="ureka" data-transition="fade">
<p class="eyebrow">공동 부스 ①</p>
<h2>Ureka Technology: 차가 나오기 전에, 가상에서 먼저 개발한다</h2>
<div class="row" style="gap:36px">
<img class="pic" src="/_blob/{B['ureka_sim']}" alt="Ureka Technology 부스의 주행 시뮬레이터" style="width:470px; height:626px">
<div class="col grow" style="gap:20px">
<div class="card"><p class="chip">무엇을 하는 곳</p><p class="body">Project FALCON으로 SDV(소프트웨어 중심 자동차)의 <b>가상 개발 환경</b> 구축을 돕습니다. 모델링, 시뮬레이션, 차량 보안까지 개발 과정 전반을 지원합니다.</p></div>
<div class="row" style="gap:20px">
<div class="card-y grow"><p class="chip-y">우리가 궁금했던 것</p><p class="body"><b>가상 시험과 실차 시험의 차이</b>는 어떻게 메우나</p><p class="fill">[들은 답을 한 줄로 채워 주세요]</p></div>
<div class="card-g grow"><p class="chip">배운 것</p><p class="body">범용 도구가 아니라 <b>자체 개발 프로그램</b>으로 해결책을 만든다. 하드웨어 회사가 아니어도 자동차를 바꾼다.</p></div>
</div>
</div>
</div>
<aside>(30초) 첫 번째 공동 부스는 Ureka Technology입니다. 차가 나오기 전에 가상 환경에서 먼저 개발하도록 돕는 회사였습니다. 모델링과 시뮬레이션, 차량 보안까지 지원합니다. 저희는 가상 시험과 실차 시험의 차이를 어떻게 메우는지 물었고, [들은 답]. 범용 도구가 아니라 자체 프로그램으로 해결책을 만든다는 점이 인상 깊었습니다.</aside>
</section>'''

S['sfotech'] = f'''<section id="sfotech" class="mint" data-transition="fade">
<p class="eyebrow">공동 부스 ②</p>
<h2>에스포텍: 부품을 그리는 것만큼, 만드는 설비를 그린다</h2>
<div class="row" style="gap:28px">
<img class="pic" src="/_blob/{B['sfo_team']}" alt="에스포텍 부스에서 설명을 듣는 팀원들" style="width:400px; height:626px">
<img class="pic" src="/_blob/{B['sfo_cad']}" alt="설비를 설계한 3D CAD 화면" style="width:400px; height:626px">
<div class="col grow" style="gap:20px">
<div class="card"><p class="chip">무엇을 하는 곳</p><p class="body">공장·물류 자동화. 부품 공급, 이송, 조립과 카메라 검사를 <b>한 라인에 통합</b>하는 설비를 만듭니다.</p></div>
<div class="card-g"><p class="chip">배운 것</p><p class="body">배터리 케이스 필름 부착기는 공압, 진공 흡착, 기구 간섭을 <b>3D CAD로 미리 검증</b>하고 만든 것이었습니다.</p></div>
<div class="card-y"><p class="chip-y">우리 생각 · 질문</p><p class="small">부품 종류를 바꿀 때의 설정 시간과 불량 검출률을 함께 보여 주면 더 좋겠다.</p><p class="fill">[물어본 것과 들은 답을 채워 주세요]</p></div>
</div>
</div>
<aside>(30초) 두 번째 공동 부스는 에스포텍입니다. 부품 공급부터 조립, 카메라 검사까지 한 라인에 통합하는 자동화 설비를 만드는 회사입니다. 화면의 배터리 케이스 필름 부착기는 공압과 진공 흡착, 기구 간섭을 3D CAD로 미리 검증하고 만든 것이었습니다. 부품을 설계하는 것만큼, 그 부품을 만드는 설비를 설계하는 일이 중요하다는 것을 배웠습니다. [질문과 답]</aside>
</section>'''

S['booths'] = f'''<section id="booths" data-transition="fade">
<p class="eyebrow">각자 찾아간 부스</p>
<h2>작은 부품 하나에도, 이유가 있었습니다</h2>
<div class="row" style="gap:24px">
<div class="col" style="width:1100px; gap:20px">
<div class="row" style="gap:20px">
<div class="card grow"><p class="chip">금산 코리아</p><h3>지게차용 AI 안전 시스템</h3><p class="small">같은 카메라 영상이어도 무엇으로 인식하느냐에 따라 대응이 달라진다. 라이다라면 어떨지 궁금해졌다.</p></div>
<div class="card grow"><p class="chip">nagase</p><h3>밀리미터파 레이더용 도파관 안테나</h3><p class="small">구조와 재료 선택이 레이더의 무게와 신호 전달을 어떻게 바꾸는지 궁금하다.</p></div>
</div>
<div class="row" style="gap:20px">
<div class="card grow"><p class="chip">BJD</p><h3>기판을 잇는 ECU 커넥터</h3><p class="small">작은 커넥터도 임피던스가 달라지면 신호가 반사된다. 자동차는 정말 엄격하게 만들어진다.</p></div>
<div class="card grow"><p class="chip">smart electronics</p><h3>션트 저항 전류 센서</h3><p class="small">저항이 작아도 큰 전류에는 열이 난다. 견딜 전력과 열을 내보내는 구조를 함께 봐야 한다.</p></div>
</div>
</div>
<div class="col grow" style="gap:16px">
<img class="pic" src="/_blob/{B['bjd']}" alt="BJD 부스의 커넥터 기판" style="width:540px; height:300px">
<img class="pic" src="/_blob/{B['camera']}" alt="전시된 카메라 장치" style="width:540px; height:300px">
<p class="foot">팀 부스 기록에서 옮김. 회로이론에서 배운 저항, 통신에서 배운 임피던스가 실제 부품 안에 있었습니다.</p>
</div>
</div>
<aside>(30초) 각자 관심 있는 부스도 찾아갔습니다. 지게차용 AI 안전 시스템, 레이더용 도파관 안테나, ECU 커넥터, 전류 센서입니다. 공통으로 느낀 것은, 작은 부품 하나에도 이유가 있다는 점입니다. 수업에서 배운 저항과 임피던스가 실제 부품 안에 그대로 들어 있었습니다.</aside>
</section>'''

S['voices1'] = '''<section id="voices1" class="mint" data-transition="fade">
<p class="eyebrow">팀원들이 남긴 말 ①</p>
<h2>같은 곳을 걸었는데, 적어 온 말은 달랐습니다</h2>
<div class="row" style="gap:32px">
<div class="bubble grow"><p class="name">홍영기 <span class="who">미래자동차공학</span></p><p class="quote">“부품 설계만큼이나 중요한 것이 <span class="mark">무결점 양산을 위한 공정 자동화 설비와 치공구 설계</span>라고 생각합니다. 간섭을 사전에 정밀 설계하고 검증하는 역량이 스마트 제조 현장의 핵심이라는 점을 배웠습니다.”</p></div>
<div class="bubble-y grow"><p class="name">박상형 <span class="who">기계공학</span></p><p class="quote">“주로 차체나 기계적인 하드웨어에 집중해 왔으나, 모빌리티가 <span class="mark">소프트웨어 중심으로 빠르게 변화</span>하고 있다는 것을 직접 체감했습니다. 소프트웨어와 보안 분야에 대한 시야를 함께 넓혀야겠다는 다짐을 하게 되었습니다.”</p></div>
</div>
<p class="foot">팀 대화방에 올린 소감에서 그대로 옮겼습니다.</p>
<aside>(30초) 팀원들이 대화방에 남긴 소감입니다. 영기 님은 부품 설계만큼 그것을 만드는 설비와 치공구 설계가 중요하다는 것을 배웠다고 했습니다. 기계공학을 전공하는 상형 님은, 하드웨어만 보던 눈으로 소프트웨어 중심의 변화를 체감했고 보안까지 시야를 넓히겠다고 다짐했습니다.</aside>
</section>'''

S['voices2'] = '''<section id="voices2" class="mint" data-transition="fade">
<p class="eyebrow">팀원들이 남긴 말 ②</p>
<h2>믿음이 생기면, 만드는 과정이 궁금해집니다</h2>
<div class="row" style="gap:32px">
<div class="bubble grow"><p class="name">김형섭 <span class="who">정보통신공학</span></p><p class="quote">“감지된 사람 주위에 노란색, 빨간색 사각형이 나타나는 장면은 AI가 구분한 객체의 결과물을 보여주었다. 이 과정이 <span class="mark">안전을 확보해 준다는 믿음</span>을 심어주었고, 그 개발 과정을 알아보고 싶어졌다.”</p></div>
<div class="bubble-y grow"><p class="name">조예린 <span class="who">미래모빌리티공학</span></p><p class="quote">“오기 전에는 시뮬레이션이 다 알려 줄 거라고 믿었습니다. 벽에 적힌 한 문장을 보고 알았습니다. <span class="mark">실물이 되어서야 아는 문제를 줄이는 일</span>, 그게 제가 하고 싶은 일이라는 것을요.”</p><p class="fill">[초안입니다. 본인 말로 바꿔 주세요]</p></div>
</div>
<p class="foot">김형섭 님의 말은 팀 대화방 소감에서 그대로 옮겼습니다.</p>
<aside>(30초) 정보통신을 전공하는 형섭 님은 지게차 안전 시스템에서 AI가 사람을 구분해 사각형으로 표시하는 장면을 보고, 안전에 대한 믿음이 생겼고 그 개발 과정이 궁금해졌다고 했습니다. 그리고 저는, 시뮬레이션이 다 알려 줄 거라고 믿고 왔는데, 실물이 되어서야 아는 문제를 줄이는 일이 제가 하고 싶은 일이라는 것을 알게 되었습니다.</aside>
</section>'''

S['eyes'] = '''<section id="eyes" data-transition="fade">
<p class="eyebrow">대학 연합 · 전공이 달라서 배운 것</p>
<h2>같은 전시장, 네 개의 눈</h2>
<div class="row" style="gap:22px">
<div class="card grow"><p class="chip">기계공학의 눈</p><h3>소프트웨어와 보안을 봤다</h3><p class="small">하드웨어 밖으로 시야가 넓어짐</p></div>
<div class="card grow"><p class="chip">미래자동차의 눈</p><h3>공정과 치공구를 봤다</h3><p class="small">부품 뒤의 ‘만드는 설비’</p></div>
<div class="card grow"><p class="chip">정보통신의 눈</p><h3>AI가 지키는 안전을 봤다</h3><p class="small">신호가 사람을 지키는 장면</p></div>
<div class="card grow"><p class="chip">모빌리티의 눈</p><h3>가상과 실물 사이를 봤다</h3><p class="small">시뮬레이션이 닿지 않는 곳</p></div>
</div>
<div class="card-y" style="padding:36px 44px"><h3 style="font-size:44px; line-height:1.4">혼자 왔다면 한 부스에서 하나만 봤을 겁니다.<br>넷이 와서, 한 부스에서 네 가지를 배웠습니다.</h3><p class="body">저녁마다 각자 본 것을 서로에게 설명했습니다. 내 전공 말로는 설명이 안 돼서, 서로의 말을 빌려야 했습니다.</p></div>
<aside>(25초) 전공이 달라서 좋았던 점입니다. 같은 전시장을 걸었는데 기계공학은 소프트웨어를, 미래자동차는 공정을, 정보통신은 안전을, 저는 가상과 실물 사이를 봤습니다. 혼자 왔다면 한 부스에서 하나만 봤을 텐데, 넷이 와서 네 가지를 배웠습니다.</aside>
</section>'''

S['changed'] = '''<section id="changed" class="mint" data-transition="fade">
<p class="eyebrow">생각이 바뀐 것</p>
<h2>오기 전의 생각에 줄을 긋고, 다시 적었습니다</h2>
<div class="row" style="gap:22px">
<div class="card grow"><p class="before">설계는 부품을 그리는 일이다</p><h3>만드는 설비와 검증까지가 설계다</h3><p class="small">에스포텍에서</p></div>
<div class="card grow"><p class="before">자동차는 하드웨어다</p><h3>소프트웨어와 보안이 함께 간다</h3><p class="small">Ureka Technology에서</p></div>
<div class="card grow"><p class="before">시뮬레이션을 돌리면 끝난다</h3><h3>실물이 되어서야 아는 문제를 줄이는 것이 일이다</h3><p class="small">전시장 벽의 한 문장에서</p></div>
</div>
<div class="card-g"><p class="chip">컨퍼런스에서</p><p class="fill">[들은 컨퍼런스 이름과 소감 한두 줄을 채워 주세요]</p></div>
<aside>(25초) 생각이 바뀐 것 세 가지입니다. 설계는 부품을 그리는 일이라고 생각했는데, 만드는 설비와 검증까지가 설계였습니다. 자동차는 하드웨어라고 생각했는데, 소프트웨어와 보안이 함께 가고 있었습니다. 시뮬레이션을 돌리면 끝난다고 생각했는데, 실물이 되어서야 아는 문제를 줄이는 것이 일이었습니다. 컨퍼런스에서는 [소감].</aside>
</section>'''
S['changed'] = S['changed'].replace('<p class="before">시뮬레이션을 돌리면 끝난다</h3>', '<p class="before">시뮬레이션을 돌리면 끝난다</p>')

S['career'] = '''<section id="career" data-transition="fade">
<p class="eyebrow">진로 계획</p>
<h2>돌아가서, 각자 이것부터 합니다</h2>
<div class="row" style="gap:22px">
<div class="card grow"><p class="name">박상형</p><p class="who">기계공학</p><h3>기계 설계에 소프트웨어와 보안을 더한다</h3><p class="small">전공 공부를 하면서 두 분야의 시야를 함께 넓힌다</p></div>
<div class="card grow"><p class="name">홍영기</p><p class="who">미래자동차공학</p><h3>공정 자동화와 치공구 설계를 익힌다</h3><p class="small">3D CAD로 간섭을 미리 검증하는 연습부터</p></div>
<div class="card grow"><p class="name">김형섭</p><p class="who">정보통신공학</p><h3>AI 안전 시스템이 만들어지는 과정을 공부한다</h3><p class="small">객체 인식에서 경고와 제어까지</p></div>
<div class="card-y grow"><p class="name">조예린</p><p class="who">미래모빌리티공학</p><h3>가상과 실물 사이를 재는 엔지니어</h3><p class="small">우리 로봇에서 시뮬레이션과 실측을 맞춰 보는 것부터</p></div>
</div>
<div class="card-g" style="padding:30px 40px"><h3 style="font-size:40px">그리고 넷이 함께: 돌아가서 우리 로봇을 실제로 재 봅니다.</h3><p class="body">시뮬레이션이 알려 준 ‘재야 할 값’을, 이번에는 실물로 확인합니다.</p></div>
<aside>(25초) 진로 계획입니다. 상형 님은 기계 설계에 소프트웨어와 보안을 더하고, 영기 님은 공정 자동화와 치공구 설계를, 형섭 님은 AI 안전 시스템이 만들어지는 과정을 공부하려 합니다. 저는 가상과 실물 사이를 재는 엔지니어가 되고 싶습니다. 그리고 돌아가면 넷이 함께, 시뮬레이션이 알려 준 값을 실물로 재 볼 생각입니다.</aside>
</section>'''

S['close'] = '''<section id="close" class="leaf" data-transition="fade">
<div class="dot" style="left:1180px; top:-120px; width:900px; height:900px; background:#4B7D5F"></div>
<div class="slot" style="position:absolute; left:1270px; top:230px; width:500px; height:500px">치이카와 이미지 자리</div>
<div class="col" style="width:1060px; gap:26px">
<p class="eyebrow">치이CaR</p>
<h1 style="font-size:110px">작고 서툰 팀이,<br>조금 자랐습니다</h1>
<p class="lead">만들기 전에 다 알 수는 없었습니다.<br>그래도 무엇을 물어야 하는지는 알게 됐습니다.</p>
</div>
<div class="spacer"></div>
<p class="foot" style="font-size:30px">감사합니다 · 박상형 · 홍영기 · 조예린 · 김형섭</p>
<aside>(10초) 만들기 전에 다 알 수는 없었습니다. 그래도 무엇을 물어야 하는지는 알게 됐습니다. 작고 서툰 팀이 조금 자라서 돌아갑니다. 감사합니다.</aside>
</section>'''


# ---- second pass: larger type, fuller slides, decorations kept inside the canvas ----
S['cover'] = f"""<section id="cover" data-transition="fade">
<div class="blob" style="left:1120px; top:0px; width:800px; height:820px; border-radius:0 0 0 800px; background:#DDF2CC"></div>
<div class="blob" style="left:1560px; top:790px; width:360px; height:290px; border-radius:360px 0 0 0; background:#FFE98F"></div>
<div class="slot" style="position:absolute; left:1250px; top:150px; width:540px; height:540px">치이카와 이미지 자리<br>(여기에 넣어 주세요)</div>
<div class="col" style="width:960px; gap:22px">
<p class="eyebrow">2026 FUTURE VEHICLE GLOBAL LEADERSHIP PROGRAM</p>
<h1>치이CaR</h1>
<p class="lead" style="font-size:44px">작은 로봇에서 생긴 질문 하나를 들고,<br>나고야에 다녀왔습니다</p>
</div>
<div class="spacer"></div>
<div class="col" style="width:1300px; gap:8px">
<p class="cap">Automotive World Nagoya 2026 · 제1회 자동차 설계·개발 DX展 · Design &amp; Development 2팀</p>
<p class="foot">박상형(계명대 기계공학) · 홍영기(선문대 미래자동차공학) · 조예린(아주대 미래모빌리티공학) · 김형섭(충북대 정보통신공학)<br>담당 박성호 교수님</p>
</div>
<aside>(10초) 안녕하세요, Design and Development 2팀 치이CaR입니다. 저희는 작은 로봇을 만들다 생긴 질문 하나를 들고 나고야에 다녀왔습니다.</aside>
</section>"""

S['close'] = """<section id="close" class="leaf" data-transition="fade">
<div class="blob" style="left:1150px; top:0px; width:770px; height:800px; border-radius:0 0 0 770px; background:#4B7D5F"></div>
<div class="slot" style="position:absolute; left:1270px; top:150px; width:520px; height:520px">치이카와 이미지 자리</div>
<div class="col" style="width:1060px; gap:26px">
<p class="eyebrow">치이CaR</p>
<h1 style="font-size:112px">작고 서툰 팀이,<br>조금 자랐습니다</h1>
<p class="lead" style="font-size:42px">만들기 전에 다 알 수는 없었습니다.<br>그래도 무엇을 물어야 하는지는<br>알게 됐습니다.</p>
</div>
<div class="spacer"></div>
<p class="foot" style="font-size:32px">감사합니다 · 박상형 · 홍영기 · 조예린 · 김형섭</p>
<aside>(10초) 만들기 전에 다 알 수는 없었습니다. 그래도 무엇을 물어야 하는지는 알게 됐습니다. 작고 서툰 팀이 조금 자라서 돌아갑니다. 감사합니다.</aside>
</section>"""

S['before'] = S['before'].replace('질문만 들고 오지 않으려고, 우리 로봇으로 먼저 해 봤습니다', '질문만 들고 오지 않으려고, 먼저 해 봤습니다')
S['ureka'] = S['ureka'].replace('Ureka Technology: 차가 나오기 전에, 가상에서 먼저 개발한다', 'Ureka Technology: 가상에서 먼저 개발한다').replace('width:470px; height:626px', 'width:500px; height:650px')

S['sfotech'] = f"""<section id="sfotech" class="mint" data-transition="fade">
<p class="eyebrow">공동 부스 ②</p>
<h2>에스포텍: 부품만큼, 만드는 설비를 설계한다</h2>
<p class="small">공장·물류 자동화 회사. 부품 공급, 이송, 조립, 카메라 검사를 한 라인에 통합하는 설비를 만듭니다.</p>
<div class="row" style="gap:28px">
<img class="pic" src="/_blob/{B['sfo_team']}" alt="에스포텍 부스에서 설명을 듣는 팀원들" style="width:410px; height:570px">
<img class="pic" src="/_blob/{B['sfo_cad']}" alt="설비를 설계한 3D CAD 화면" style="width:410px; height:570px">
<div class="col grow" style="gap:20px">
<div class="card-g"><p class="chip">배운 것</p><p class="body">배터리 케이스 필름 부착기는 공압, 진공 흡착, 기구 간섭을 <b>3D CAD로 미리 검증</b>하고 만든 것이었습니다.</p></div>
<div class="card-y"><p class="chip-y">우리 생각 · 질문</p><p class="small">부품 종류를 바꿀 때의 설정 시간과 불량 검출률을 함께 보여 주면 더 좋겠다.</p><p class="fill">[물어본 것과 들은 답을 채워 주세요]</p></div>
</div>
</div>
<aside>(30초) 두 번째 공동 부스는 에스포텍입니다. 부품 공급부터 조립, 카메라 검사까지 한 라인에 통합하는 자동화 설비를 만드는 회사입니다. 화면의 배터리 케이스 필름 부착기는 공압과 진공 흡착, 기구 간섭을 3D CAD로 미리 검증하고 만든 것이었습니다. 부품을 설계하는 것만큼, 그 부품을 만드는 설비를 설계하는 일이 중요하다는 것을 배웠습니다. [질문과 답]</aside>
</section>"""

S['booths'] = f"""<section id="booths" data-transition="fade">
<p class="eyebrow">각자 찾아간 부스</p>
<h2>작은 부품 하나에도, 이유가 있었습니다</h2>
<div class="row" style="gap:24px">
<div class="col" style="width:1150px; gap:20px">
<div class="row" style="gap:20px">
<div class="card grow" style="padding:24px 28px"><p class="chip">금산 코리아 · 지게차 AI 안전 시스템</p><p class="body">같은 영상도 <b>무엇으로 인식하느냐</b>에 따라 대응이 달라진다. 라이다라면 어떨지 궁금해졌다.</p></div>
<div class="card grow" style="padding:24px 28px"><p class="chip">nagase · 레이더용 도파관 안테나</p><p class="body">구조와 재료 선택이 <b>레이더의 무게와 신호 전달</b>을 어떻게 바꾸는지 궁금하다.</p></div>
</div>
<div class="row" style="gap:20px">
<div class="card grow" style="padding:24px 28px"><p class="chip">BJD · ECU 커넥터</p><p class="body">작은 커넥터도 <b>임피던스</b>가 달라지면 신호가 반사된다. 자동차는 정말 엄격하게 만들어진다.</p></div>
<div class="card grow" style="padding:24px 28px"><p class="chip">smart electronics · 전류 센서</p><p class="body">저항이 작아도 큰 전류에는 <b>열</b>이 난다. 견딜 전력과 열을 내보내는 구조를 함께 봐야 한다.</p></div>
</div>
<p class="foot">팀 부스 기록에서 옮김. 회로이론의 저항, 통신의 임피던스가 실제 부품 안에 그대로 있었습니다.</p>
</div>
<div class="col grow" style="gap:20px">
<img class="pic" src="/_blob/{B['bjd']}" alt="BJD 부스의 커넥터 기판" style="width:490px; height:320px">
<img class="pic" src="/_blob/{B['camera']}" alt="전시된 카메라 장치" style="width:490px; height:320px">
</div>
</div>
<aside>(30초) 각자 관심 있는 부스도 찾아갔습니다. 지게차용 AI 안전 시스템, 레이더용 도파관 안테나, ECU 커넥터, 전류 센서입니다. 공통으로 느낀 것은, 작은 부품 하나에도 이유가 있다는 점입니다. 수업에서 배운 저항과 임피던스가 실제 부품 안에 그대로 들어 있었습니다.</aside>
</section>"""

S['voices1'] = S['voices1'].replace('<p class="foot">팀 대화방에 올린 소감에서 그대로 옮겼습니다.</p>',
    f'<div class="strip"><img class="pic" src="/_blob/{B["entrance"]}" alt="전시장 입구 안내판" style="width:530px; height:200px"><img class="pic" src="/_blob/{B["robot"]}" alt="전시된 협동 로봇" style="width:530px; height:200px"><img class="pic" src="/_blob/{B["sfo_machine"]}" alt="전시된 자동화 설비" style="width:556px; height:200px"></div>')
S['voices2'] = S['voices2'].replace('<p class="fill">[초안입니다. 본인 말로 바꿔 주세요]</p>', '').replace(
    '<p class="name">조예린 <span class="who">미래모빌리티공학</span></p>', '<p class="name">조예린 <span class="who">미래모빌리티공학 · 초안</span></p>').replace(
    '<p class="foot">김형섭 님의 말은 팀 대화방 소감에서 그대로 옮겼습니다.</p>',
    f'<div class="strip"><img class="pic" src="/_blob/{B["mirror"]}" alt="라이다용 거울 부품" style="width:810px; height:200px"><img class="pic" src="/_blob/{B["ureka_sim"]}" alt="Ureka Technology 부스의 주행 시뮬레이터" style="width:830px; height:200px"></div>')
S['eyes'] = S['eyes'].replace('style="padding:36px 44px"><h3 style="font-size:44px; line-height:1.4">', 'style="padding:44px 52px; gap:18px"><h3 style="font-size:50px; line-height:1.4">')
S['career'] = S['career'].replace('<h3>AI 안전 시스템이 만들어지는 과정을 공부한다</h3>', '<h3>AI 안전 시스템의 개발 과정을 공부한다</h3>').replace(
    '<p class="small">전공 공부를 하면서 두 분야의 시야를 함께 넓힌다</p>', '<p class="small">전공 공부와 함께 시야를 넓힌다</p>').replace(
    '<p class="small">우리 로봇에서 시뮬레이션과 실측을 맞춰 보는 것부터</p>', '<p class="small">시뮬레이션과 실측을 맞춰 보는 것부터</p>')


S['future'] = """<section id="future" class="mint" data-transition="fade">
<p class="eyebrow">이 전시가 우리 진로에 남긴 것</p>
<h2>‘언젠가’였던 미래가, 여기서는 ‘지금’이었습니다</h2>
<div class="row" style="gap:22px">
<div class="card grow"><p class="chip">전시장에서 본 미래</p><h3>가상에서 먼저 만드는 자동차</h3><p class="body">그래서 우리는,<br><b>그 가상을 믿을 수 있게 만드는 사람</b></p></div>
<div class="card grow"><p class="chip">전시장에서 본 미래</p><h3>AI가 사람을 지키는 현장</h3><p class="body">그래서 우리는,<br><b>그 AI의 판단을 설계하는 사람</b></p></div>
<div class="card grow"><p class="chip">전시장에서 본 미래</p><h3>소프트웨어로 정의되는 자동차</h3><p class="body">그래서 우리는,<br><b>하드웨어와 소프트웨어를 함께 아는 사람</b></p></div>
</div>
<div class="card-y" style="padding:40px 52px; gap:16px"><h3 style="font-size:50px; line-height:1.4">막연했던 ‘자동차 쪽으로 가고 싶다’가,<br>‘이 일을 하고 싶다’로 바뀌었습니다.</h3><p class="body">진로를 정해 준 것은 설명이 아니라 직접 본 장면이었습니다. 우리가 졸업할 때 일하게 될 현장을, 먼저 걷고 왔습니다.</p></div>
<aside>(30초) 이 전시가 저희 진로에 남긴 것을 말씀드리고 싶습니다. 수업에서 ‘언젠가’라고 배운 기술이, 여기서는 이미 ‘지금’이었습니다. 가상에서 먼저 만드는 자동차, AI가 사람을 지키는 현장, 소프트웨어로 정의되는 자동차. 저희가 졸업할 때 일하게 될 현장을 먼저 걷고 온 셈입니다. 그래서 막연했던 ‘자동차 쪽으로 가고 싶다’가, 각자 ‘이 일을 하고 싶다’로 바뀌었습니다. 진로를 정해 준 것은 설명이 아니라 직접 본 장면이었습니다.</aside>
</section>"""

S['close'] = S['close'].replace('<aside>(10초) 만들기 전에 다 알 수는 없었습니다. 그래도 무엇을 물어야 하는지는 알게 됐습니다. 작고 서툰 팀이 조금 자라서 돌아갑니다. 감사합니다.</aside>',
    '<aside>(15초) 만들기 전에 다 알 수는 없었습니다. 그래도 무엇을 물어야 하는지는 알게 됐습니다. 몇 년 뒤에는 저희가 이 전시장에, 관람객이 아니라 만든 사람으로 서 있고 싶습니다. 작고 서툰 팀이 조금 자라서 돌아갑니다. 감사합니다.</aside>')
assert '(15초)' in S['close']

B_NAVY = dict(map='a2fc7e9347a287d36ab5282e9530839b', sim='f229066eaf189adc23a9bf3494d05208',
              ureka_wall='99899bc6761319428f2ae4f7c945d34e', ureka_sim='2188580dcc16ef0637cf3a3c760a01a9',
              sfo_team='e17419ad311518ac1787e1997e023f12', sfo_cad='4c53e71bfec2ff60662d3917d19f0618',
              sfo_machine='863216f62ed4e0c779a23f7103ff6ff4', bjd='b27d91d120058b9a77e8ad759d2b7df9',
              camera='1b5467620c2fcd53dd9c39502c7982ee', entrance='9e5008b9c6a56a1b67dc1d6cc2d44ce2',
              robot='e2862fb6531bf7ea4097608869bd38ca', mirror='997096e876725fc58b34558bd2a996c7')

CSS_NAVY = """body { font-family: 'Noto Sans KR', Arial, sans-serif; color: #101B2D; }
section { padding: 88px 128px 88px 128px; background: #F5F3EC; display: flex; flex-direction: column; gap: 26px; }
section.mint { background: #E7ECF4; }
section.leaf { background: #101B2D; color: #F5F3EC; }
h1 { font-size: 140px; font-weight: 900; line-height: 1.12; letter-spacing: -3px; color: #101B2D; }
.leaf h1 { color: #F5F3EC; }
h2 { font-size: 54px; font-weight: 800; line-height: 1.24; letter-spacing: -1px; color: #101B2D; }
.leaf h2 { color: #F5F3EC; }
h3 { font-size: 36px; font-weight: 700; line-height: 1.35; color: #101B2D; }
.eyebrow { font-size: 26px; font-weight: 700; color: #C9541A; letter-spacing: 2px; }
.leaf .eyebrow { color: #FF9A5C; }
.lead { font-size: 38px; line-height: 1.5; color: #3A4558; }
.leaf .lead { color: #C9D2E0; }
.body { font-size: 32px; line-height: 1.5; color: #3A4558; }
.small { font-size: 27px; line-height: 1.5; color: #4D586B; }
.foot { font-size: 24px; line-height: 1.45; color: #5B6577; }
.leaf .foot { color: #9FACC0; }
.row { display: flex; flex-direction: row; gap: 28px; align-items: stretch; }
.col { display: flex; flex-direction: column; gap: 18px; }
.grow { flex: 1; }
.spacer { flex: 1; }
.card { background: #FFFFFF; border: 2px solid #D9DEE8; border-radius: 24px; padding: 28px 32px; display: flex; flex-direction: column; gap: 12px; }
.card-y { background: #FDE9DC; border: 2px solid #F0BFA0; border-radius: 24px; padding: 28px 32px; display: flex; flex-direction: column; gap: 12px; }
.card-g { background: #DCE6F7; border: 2px solid #B4C8EC; border-radius: 24px; padding: 28px 32px; display: flex; flex-direction: column; gap: 12px; }
.chip { font-size: 25px; font-weight: 700; background: #2A5DB8; color: #FFFFFF; padding: 6px 20px; border-radius: 999px; align-self: flex-start; }
.chip-y { font-size: 25px; font-weight: 700; background: #C9541A; color: #FFFFFF; padding: 6px 20px; border-radius: 999px; align-self: flex-start; }
.name { font-size: 42px; font-weight: 800; color: #101B2D; }
.who { font-size: 25px; font-weight: 700; color: #4D586B; }
.pic { border-radius: 20px; border: 6px solid #FFFFFF; object-fit: cover; }
.cap { font-size: 24px; font-weight: 700; color: #2A5DB8; }
.leaf .cap { color: #FF9A5C; }
.slot { border: 4px dashed #9AA4B5; border-radius: 28px; background: #E9ECF1; color: #4D586B; font-size: 26px; font-weight: 700; line-height: 1.4; display: flex; align-items: center; justify-content: center; text-align: center; }
.leaf .slot { background: #1B2A44; border-color: #9FACC0; color: #C9D2E0; }
.fill { font-size: 26px; font-weight: 700; line-height: 1.45; color: #8A3A10; background: #FFF4EA; border: 3px dashed #C9541A; border-radius: 16px; padding: 12px 18px; }
.bubble { background: #FFFFFF; border: 2px solid #D9DEE8; border-radius: 36px 36px 36px 10px; padding: 34px 40px; display: flex; flex-direction: column; gap: 16px; }
.bubble-y { background: #FDE9DC; border: 2px solid #F0BFA0; border-radius: 36px 36px 10px 36px; padding: 34px 40px; display: flex; flex-direction: column; gap: 16px; }
.quote { font-size: 34px; line-height: 1.6; color: #101B2D; }
.mark { background: #FFD3B5; padding: 0 6px; border-radius: 8px; }
.before { font-size: 26px; color: #6B7689; text-decoration: line-through; }
.blob { position: absolute; }
.strip { display: flex; flex-direction: row; gap: 24px; }
"""
NAVY_SWAP = {'#DDF2CC': '#DCE6F7', '#FFE98F': '#F8CDB0', '#4B7D5F': '#1B2A44', '#FFF3B0': '#FF9A5C'}

ORDER = ['cover', 'team', 'before', 'sentence', 'ureka', 'sfotech', 'booths', 'voices1', 'voices2', 'eyes', 'changed', 'career', 'future', 'close']
DECK = {
    "v": 5, "createdOnFiles": {"v": 1, "at": "2026-11-27T01:22:44Z"}, "lists": "css",
    "format": {"v": 1, "shared": ["project/deck.css"]},
    "title": "치이CaR 팀 세미나 — 나고야에서 배운 것", "cover": "cover", "order": ORDER,
    "sections": {
        "intro": {"description": "팀 소개, 참여 동기, 오기 전에 해 본 것", "start": "cover"},
        "expo": {"description": "전시장에서 만난 문장, 공동 부스 2곳, 각자 찾아간 부스", "start": "sentence"},
        "learned": {"description": "팀원 소감, 전공이 달라 배운 것, 바뀐 생각, 진로, 이 전시가 진로에 남긴 것", "start": "voices1"},
    },
    "faces": {
        "jua": {"family": "Jua", "href": "https://fonts.googleapis.com/css2?family=Jua&display=swap"},
        "noto-sans-kr": {"family": "Noto Sans KR", "href": "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap"},
    },
    "designSystems": [],
}


def build(theme, css, blobs, swap, title, faces):
    root = HERE / 'root' / theme / 'project'
    (root / 'slides').mkdir(parents=True, exist_ok=True)
    deck = dict(DECK, title=title, faces=faces)
    (root / 'deck.json').write_text(json.dumps(deck, ensure_ascii=False), encoding='utf-8')
    (root / 'deck.css').write_text(css, encoding='utf-8')
    body = ''
    for sid in ORDER:
        h = S[sid]
        assert h.count('<section') == 1 and f'id="{sid}"' in h
        for a, b in swap.items():
            h = h.replace(a, b)
        loc = h
        for k, v in B.items():
            h = h.replace(f'/_blob/{v}', f'/_blob/{blobs[k]}')
            loc = loc.replace(f'/_blob/{v}', f'../img/{k}.jpg')
        (root / 'slides' / f'{sid}.html').write_text(h + '\n', encoding='utf-8')
        body += loc + '\n'
    head = ("<!doctype html><meta charset=utf-8><style>*{margin:0;box-sizing:border-box} "
            "section{width:1920px;height:1080px;position:relative;overflow:hidden;margin-bottom:8px} aside{display:none} "
            + css.replace("'Jua', ", "").replace("'Noto Sans KR'", "'Noto Sans CJK KR'") + "</style>")
    tail = ("<script>document.title=JSON.stringify([...document.querySelectorAll('section')].map(s=>[s.id,s.scrollHeight,s.scrollWidth])"
            ".filter(a=>a[1]>1080||a[2]>1920))</script>")
    (HERE / 'prev').mkdir(exist_ok=True)
    pv = HERE / 'prev' / f'{theme}.html'
    pv.write_text(head + body + tail, encoding='utf-8')
    out = subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--dump-dom',
                          'file://' + str(pv)], capture_output=True, text=True).stdout
    i = out.find('<title>')
    print(theme, 'overflow:', out[i + 7:out.find('</title>')] if i >= 0 else 'no title')


def main():
    import re
    build('chii', CSS, B, {}, DECK['title'], DECK['faces'])
    build('navy', CSS_NAVY, B_NAVY, NAVY_SWAP, '치이CaR 팀 세미나 — 나고야에서 배운 것 (네이비 버전)',
          {"noto-sans-kr": {"family": "Noto Sans KR", "href": "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;800;900&display=swap"}})
    secs = [int(x) for x in re.findall(r'<aside>\((\d+)초\)', ''.join(S[k] for k in ORDER))]
    print('slides:', len(ORDER), ' speaking time:', sum(secs), 's', secs)


if __name__ == '__main__':
    main()
