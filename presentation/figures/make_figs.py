import csv, json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Polygon, Wedge, FancyArrowPatch, Rectangle
from PIL import Image
REPO = '/home/claude/japan_presentation_project'
sys.path.insert(0, REPO + '/sim2d')
import run_sim as R
for f in ('NotoSansCJK-Regular.ttc', 'NotoSansCJK-Bold.ttc'):
    p = '/usr/share/fonts/opentype/noto/' + f
    if os.path.exists(p): fm.fontManager.addfont(p)
plt.rcParams['font.family'] = 'Noto Sans CJK KR'
plt.rcParams['axes.unicode_minus'] = False
INK, MUTE, BG = '#101B2D', '#5B6577', '#FFFFFF'
ORANGE, GREEN, RED, PURPLE, BLUE, CAR = '#F26B21', '#1E9E5A', '#D83A3A', '#7A4FD0', '#2F6FDE', '#3D4A60'
OUT = 'img/'
sp = json.load(open(REPO + '/sim2d/paldal_scene.json'))['spawn']
world = R.World(sp['x'] + R.OBST_AHEAD)

def scene(th, fname, note, note_xy, note_col):
    res, tr = R.run(world, 0.5, th, 'radar', keep_trace=True)
    tr = np.array([(a, b, c, d, e if math.isfinite(e) else np.nan, f) for a, b, c, d, e, f, _ in tr])
    fig, ax = plt.subplots(figsize=(9.6, 6.0), dpi=200)
    fig.patch.set_facecolor(BG); ax.set_facecolor('#EEF1F5')
    s = world.scene
    ax.imshow(np.array(world.static_img) > 0, extent=(s['x0'], s['x1'], s['y0'], s['y1']), cmap='Greys', alpha=0.28, interpolation='nearest')
    for c in s['cars']:
        cs, sn = math.cos(c['yaw']), math.sin(c['yaw'])
        pts = [(c['x'] + cs*dx*c['length']/2 - sn*dy*c['width']/2, c['y'] + sn*dx*c['length']/2 + cs*dy*c['width']/2) for dx, dy in ((1,1),(1,-1),(-1,-1),(-1,1))]
        ax.add_patch(Polygon(pts, closed=True, fc=CAR, ec='white', lw=1.2))
    peak = int(np.argmax(tr[:, 5])); after = np.where(tr[peak:, 5] == 0.0)[0]
    it = peak + int(after[0]); xt = tr[it, 1] + R.FRONT_OFFSET; y = sp['y']
    ax.add_patch(Wedge((xt, y), R.RADAR_MAX, -60, 60, fc=ORANGE, alpha=0.25, ec=ORANGE, lw=1.5))
    ax.plot([sp['x'], tr[-1, 1]], [y, y], color=GREEN, lw=5, solid_capstyle='round')
    ox = world.obstacle_x
    ax.add_patch(Rectangle((ox, y - 0.25), 0.5, 0.5, fc=RED, ec='white', lw=1.5))
    ax.plot(tr[-1, 1], y, 's', color=INK, ms=11, mec='white', mew=1.5)
    ax.plot(sp['x'], y, 'o', color=GREEN, ms=10, mec='white', mew=1.5)
    ax.text(sp['x'], y - 1.0, '출발', ha='center', va='top', fontsize=15, color=GREEN, weight='bold')
    ax.text(ox + 0.25, y + 0.9, '장애물', ha='center', fontsize=15, color=RED, weight='bold')
    ax.text(tr[-1, 1], y - 1.0, '정지', ha='center', va='top', fontsize=15, color=INK, weight='bold')
    ax.annotate(note, xy=note_xy, xytext=(note_xy[0], note_xy[1] + 3.4), ha='center', fontsize=16, color=note_col, weight='bold',
                arrowprops=dict(arrowstyle='-|>', color=note_col, lw=2), bbox=dict(boxstyle='round,pad=0.4', fc='white', ec=note_col, lw=1.5))
    ax.plot([sp['x'] - 1.5, sp['x'] + 3.5], [y - 7.3, y - 7.3], color=INK, lw=3); ax.text(sp['x'] + 1.0, y - 7.0, '5 m', ha='center', fontsize=13, color=INK)
    ax.set_xlim(sp['x'] - 2.5, sp['x'] + 15.5); ax.set_ylim(y - 8, y + 8); ax.set_aspect('equal'); ax.axis('off')
    fig.subplots_adjust(0, 0, 1, 1); fig.savefig(OUT + fname, facecolor=BG); plt.close(fig)
    return res, tr

r_ok, tr_ok = scene(3.0, 'scene_ok.png', '빔 안에 장애물이 들어온 뒤 제동', (world.obstacle_x - 1.6, sp['y'] + 0.4), GREEN)
r_fs, tr_fs = scene(7.0, 'scene_false.png', '옆 주차 차량을 먼저 감지', (sp['x'] + 3.2, sp['y'] - 2.6), PURPLE)
print(r_ok['stop_gap'], r_fs['stop_gap'])

# staircase
fig, ax = plt.subplots(figsize=(9.6, 5.2), dpi=200); fig.patch.set_facecolor(BG)
m = tr_ok[:, 3] <= 6.0
t0 = tr_ok[m, 0][0]
ax.plot(tr_ok[m, 0] - t0, tr_ok[m, 3], color=INK, lw=3, label='실제 거리')
ax.step(tr_ok[m, 0] - t0, tr_ok[m, 4], where='post', color=ORANGE, lw=4, label='레이더가 알려주는 거리')
ax.set_xlabel('시간 [초]', fontsize=16, color=MUTE); ax.set_ylabel('장애물까지 거리 [m]', fontsize=16, color=MUTE)
ax.set_ylim(0, 6.2); ax.tick_params(labelsize=14, colors=MUTE); ax.grid(alpha=0.25)
for sde in ('top', 'right'): ax.spines[sde].set_visible(False)
ax.legend(fontsize=16, frameon=False, loc='upper right')
ax.annotate('0.75 m씩\n계단처럼 변함', xy=(6.9, 2.25), xytext=(8.3, 3.9), fontsize=17, color=ORANGE, weight='bold', ha='center',
            arrowprops=dict(arrowstyle='-|>', color=ORANGE, lw=2))
fig.tight_layout(); fig.savefig(OUT + 'staircase.png', facecolor=BG); plt.close(fig)

# design chart
rows = list(csv.DictReader(open(REPO + '/results/sim2d_sweep.csv')))
side = json.load(open(REPO + '/results/sim2d_summary.json'))['side_reading_m']
COL = {'ok': GREEN, 'too_close': '#E9A23B', 'collision': RED, 'false_stop': PURPLE, 'no_stop': '#999999'}
def chart(sensor, fname, zones):
    fig, ax = plt.subplots(figsize=(8.6, 6.4), dpi=200); fig.patch.set_facecolor(BG)
    for r in rows:
        if r['sensor'] == sensor:
            ax.scatter(float(r['v_set']), float(r['ttc_th']), s=330, c=COL[r['outcome']], edgecolors='white', linewidths=1.5, zorder=3)
    ax.set_xlabel('접근 속도 [m/s]', fontsize=17, color=MUTE); ax.set_ylabel('제동 기준 TTC [초]', fontsize=17, color=MUTE)
    ax.set_xlim(0.12, 0.88); ax.set_ylim(0.4, 8.6); ax.set_xticks(R.SPEEDS); ax.tick_params(labelsize=15, colors=MUTE)
    for sde in ('top', 'right'): ax.spines[sde].set_visible(False)
    ax.grid(alpha=0.2, zorder=0)
    if zones:
        ax.add_patch(Rectangle((0.455, 1.72), 0.09, 2.56, fill=False, ec=INK, lw=3, zorder=4))
        ax.annotate('순항 0.5 m/s\n2.0 ~ 4.0초', xy=(0.455, 3.0), xytext=(0.2, 5.6), fontsize=17, weight='bold', color=INK, ha='center',
                    arrowprops=dict(arrowstyle='-|>', color=INK, lw=2), bbox=dict(boxstyle='round,pad=0.35', fc='white', ec=INK, lw=1.5), zorder=5)
    fig.tight_layout(); fig.savefig(OUT + fname, facecolor=BG); plt.close(fig)
chart('radar', 'chart_radar.png', True); chart('ideal', 'chart_ideal.png', False)

# drone photo with test aisle
o = Image.open('/home/claude/ornithopter-hb/s1_patrol_robot/autonomous_driving_simulation/scene/paldal_parking/ortho_world.png').convert('RGB')
x0, x1, y0, y1 = -64, -4, 30, 66; res = 0.05
c = o.crop((int((x0 + 90) / res), int((98 - y1) / res), int((x1 + 90) / res), int((98 - y0) / res)))
fig, ax = plt.subplots(figsize=(10, 6), dpi=160); ax.imshow(c, extent=(x0, x1, y0, y1))
ax.add_patch(FancyArrowPatch((sp['x'], sp['y']), (sp['x'] + 12, sp['y']), arrowstyle='-|>', mutation_scale=38, color=ORANGE, lw=7))
ax.text(sp['x'] + 6, sp['y'] + 1.6, '시험 구간 12 m', color='white', fontsize=20, weight='bold', ha='center', bbox=dict(boxstyle='round,pad=0.3', fc=ORANGE, ec='none'))
ax.axis('off'); fig.subplots_adjust(0, 0, 1, 1); fig.savefig(OUT + 'drone.jpg', pil_kwargs={'quality': 88}); plt.close(fig)
Image.open('/home/claude/ornithopter-hb/s1_patrol_robot/autonomous_driving_simulation/scene/paldal_parking/renders/terrain_dusk_overview.png').convert('RGB').save(OUT + 'twin_overview.jpg', quality=90)
Image.open('/mnt/user-data/uploads/e273b14b-image.png').convert('RGB').save(OUT + 'twin_drive.jpg', quality=90)
for f in sorted(os.listdir(OUT)):
    if not f.startswith('_'): print(f, Image.open(OUT + f).size)
