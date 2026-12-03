"""08a_concept_diagram.py -- line drawing for the top of the repository front page.

assets/concept.png : cities on the left, power plants moving away from them to the right along a lengthening transmission
                     line, and households next to the plants carrying the energy burden. Schematic: not to scale, no data.
"""
import os, sys, glob
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.patches as mp
from matplotlib import font_manager as fm
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT, PROC, FONTS

for f in glob.glob(os.path.join(FONTS, 'source-sans-3-latin-*.ttf')): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': ['Source Sans 3', 'DejaVu Sans'], 'path.sketch': (1.6, 90, 1.8)})
INK, GHOST = '#1d1d1d', '#a3a3a3'
CITY, SPRAWL, BURDEN = '#2b4c9b', '#861F41', '#c0782b'
LW = 2.1

fig = plt.figure(figsize=(12, 5.4)); ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 200); ax.set_ylim(0, 90); ax.set_aspect('equal'); ax.axis('off')

def line(xs, ys, lw=LW, c=INK, z=3, **k): ax.plot(xs, ys, color=c, lw=lw, zorder=z, solid_capstyle='round', **k)
def poly(pts, z=3, fc='white', ec=INK, lw=LW, **k): ax.add_patch(mp.Polygon(pts, closed=True, fc=fc, ec=ec, lw=lw, zorder=z, joinstyle='round', **k))
def rect(x, y, w, h, **k): poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], **k)

# ---- faint outline of the contiguous US behind everything ----
try:
    import geopandas as gpd
    us = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg'))
    us = us[~us.STUSPS.isin(['AK', 'HI', 'PR', 'VI', 'GU', 'MP', 'AS'])].to_crs(5070).dissolve().simplify(15000)
    x0, y0, x1, y1 = us.total_bounds; s = min(172 / (x1 - x0), 86 / (y1 - y0)); ox, oy = 100 - (x1 - x0) * s / 2, 45 - (y1 - y0) * s / 2
    for g in getattr(us.iloc[0], 'geoms', [us.iloc[0]]):
        if g.area < 2e10: continue
        xs, ys = g.exterior.xy
        ax.plot(ox + (np.array(xs) - x0) * s, oy + (np.array(ys) - y0) * s, color='#e6e2dc', lw=1.2, zorder=0)
except Exception as e:
    print('US outline skipped:', e)

# ---- the city ----
for (x, h, w) in [(3, 30, 9), (11, 46, 8), (18, 36, 10), (27, 58, 8), (34, 42, 10), (43, 30, 8), (50, 21, 7)]:
    rect(x, 16, w, h, z=4)
    for wy in np.arange(16 + 5, 16 + h - 3, 5):
        for wx in np.arange(x + 1.8, x + w - 2.5, 3.2):
            line([wx, wx + 1.6], [wy, wy], lw=1.3, z=5)
line([31, 31], [74, 80], z=4)
GX = np.linspace(0, 128, 60); GY = 16 + np.clip(GX - 66, 0, None) * (11 / 62)
line(GX, GY, z=6)
ground = lambda x: 16 + max(0, x - 66) * (11 / 62)

# city residents
def person(x, base, h, z=7):
    r = 0.12 * h; neck = base + h - 2 * r - 0.02 * h; sh, wa, hip = 0.19 * h, 0.135 * h, base + 0.46 * h
    rect(x - wa, base, wa - 0.02 * h, 0.48 * h, z=z, lw=1.8); rect(x + 0.02 * h, base, wa - 0.02 * h, 0.48 * h, z=z, lw=1.8)
    for sg in (-1, 1):
        poly([(x + sg * sh, neck - 0.08 * h), (x + sg * (sh + 0.05 * h), hip + 0.02 * h), (x + sg * (sh - 0.03 * h), hip + 0.02 * h), (x + sg * (sh - 0.06 * h), neck - 0.12 * h)], z=z, lw=1.6)
    poly([(x - wa, hip), (x - sh, neck - 0.09 * h), (x - sh + 0.07 * h, neck), (x + sh - 0.07 * h, neck), (x + sh, neck - 0.09 * h), (x + wa, hip)], z=z + 1)
    ax.add_patch(mp.Circle((x, base + h - r), r, fc='white', ec=INK, lw=LW, zorder=z + 1))
for x, h in [(11, 25), (21.5, 17), (31, 23.5)]: person(x, 1.2, h)

# ---- where plants used to be: an old plant at the edge of the city (dashed) ----
rect(57, 16, 11, 9, z=4, ec=GHOST, ls='--', lw=1.6)
rect(59.2, 25, 2.2, 13, z=4, ec=GHOST, ls='--', lw=1.6); rect(63.6, 25, 2.2, 10, z=4, ec=GHOST, ls='--', lw=1.6)

# ---- transmission line stretching out to the plants ----
towers = [(x, ground(x) - 0.3, h) for x, h in [(80, 30), (101, 26), (119, 22)]]
def tower(x, b, h, z=3):
    w = 0.42 * h
    line([x - w / 2, x - 0.07 * h, x, x + 0.07 * h, x + w / 2], [b, b + 0.72 * h, b + h, b + 0.72 * h, b], z=z)
    for f, aw in [(0.72, 0.62), (0.88, 0.45)]:
        line([x - aw * h / 2, x + aw * h / 2], [b + f * h, b + f * h], z=z)
        for sgn in (-1, 1):
            line([x + sgn * aw * h / 2, x + sgn * aw * h / 2], [b + f * h, b + f * h - 0.05 * h], lw=1.3, z=z)
    ys = np.linspace(b, b + 0.72 * h, 5)
    for a, c in zip(ys[:-1], ys[1:]):
        wa = (w / 2) * (1 - (a - b) / (0.72 * h) * 0.68); wc = (w / 2) * (1 - (c - b) / (0.72 * h) * 0.68)
        line([x - wa, x + wc], [a, c], lw=1.1, z=z); line([x + wa, x - wc], [a, c], lw=1.1, z=z)
for t in towers: tower(*t)
def wire(p, q, sag):
    s = np.linspace(0, 1, 40); line(p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s - sag * 4 * s * (1 - s), lw=1.1, z=2)
for f, aw, ya, yb in [(0.72, 0.62, 33, 36.5), (0.88, 0.45, 36, 38.5)]:
    for sg in (-1, 1):
        chain = [(57, ya + 0.8 * sg)] + [(x + sg * aw * h / 2, b + f * h - 0.05 * h) for (x, b, h) in towers] + [(141.5, yb + 0.6 * sg)]
        for p, q in zip(chain[:-1], chain[1:]): wire(p, q, 1.4)

# ---- the plants, far from the city ----
HX = np.linspace(128, 200, 30); line(HX, 27 + 2.2 * np.sin(np.linspace(0, 3.2, 30)), z=3)
rect(141, 28, 14, 11, z=4); line([141, 148, 155], [39, 42, 39], z=4)
rect(143.5, 39, 2.4, 20, z=4); rect(149, 39, 2.4, 16, z=4)
for i, (cx, cy, r) in enumerate([(146, 62, 1.8), (149, 64.5, 2.3), (153, 66, 2.8), (150.5, 58, 1.6), (153.5, 60, 2.1), (157.5, 61.5, 2.6)]):
    ax.add_patch(mp.Circle((cx, cy), r, fc='white', ec='#8a8a8a', lw=1.4, zorder=3))
yy = np.linspace(0, 1, 30); half = 5.6 - 2.4 * np.sin(np.pi * yy * 0.9)
poly(list(zip(162 - half, 28.5 + 20 * yy)) + list(zip(162 + half[::-1], 28.5 + 20 * yy[::-1])), z=4)
def turbine(x, b, h, rot, z=4):
    poly([(x - 0.6, b), (x - 0.3, b + h), (x + 0.3, b + h), (x + 0.6, b)], z=z, lw=1.8)
    for a in np.deg2rad([rot, rot + 120, rot + 240]):
        L = 0.42 * h; d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]])
        p0 = np.array([x, b + h]); poly([p0 + 0.5 * n, p0 + 0.35 * L * d + 1.0 * n, p0 + L * d, p0 - 0.4 * n], z=z + 1, lw=1.6)
    ax.add_patch(mp.Circle((x, b + h), 0.9, fc='white', ec=INK, lw=1.6, zorder=z + 2))
turbine(177, 29, 34, 80); turbine(189.5, 28, 24, 25)
for i in range(3):
    x, b = 122 + i * 6.2, 26.5 + 0.2 * i
    line([x + 2.2, x + 2.2], [b, b + 2.2], lw=1.3, z=4); line([x + 4.6, x + 4.6], [b, b + 3.2], lw=1.3, z=4)
    poly([(x, b + 1.8), (x + 5.4, b + 1.8), (x + 7.0, b + 6.0), (x + 1.6, b + 6.0)], z=5, lw=1.6)
    for k in (0.33, 0.66): line([x + 1.6 * k, x + 5.4 + 1.6 * k], [b + 1.8 + 4.2 * k] * 2, lw=1.0, z=6)
    line([x + 2.7, x + 4.3], [b + 1.8, b + 6.0], lw=1.0, z=6)

# ---- the arrow: plants moving away from the city ----
t = np.linspace(0, 1, 80)[:, None]
P0, P1, P2 = np.array([62, 44]), np.array([96, 76]), np.array([129, 57])
c = (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t ** 2 * P2
d = 2 * (1 - t) * (P1 - P0) + 2 * t * (P2 - P1); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.c_[-d[:, 1], d[:, 0]]
hw = 3.0 + 1.0 * t
left, right = c + n * hw, c - n * hw
tip = c[-1] + d[-1] * 9
poly(list(left) + [tuple(c[-1] + n[-1] * 7.2), tuple(tip), tuple(c[-1] - n[-1] * 7.2)] + list(right[::-1]), z=8, lw=2.4)

# ---- households beside the plants, and their bills ----
for x, h in [(161, 24), (171, 16.5), (180.5, 25.5)]: person(x, 1.2, h, z=9)
bill = np.array([(186.5, 2.5), (198.5, 4.0), (196.8, 21.5), (184.8, 20.0)])
poly(bill, z=9, lw=1.8)
for k in range(4):
    a = bill[0] + (bill[3] - bill[0]) * (0.25 + 0.16 * k) + (bill[1] - bill[0]) * 0.12
    line([a[0], a[0] + 8.5], [a[1], a[1] + 1.1], lw=1.2, z=10)
ax.text(191.2, 18.0, '$', fontsize=17, fontweight='bold', color=INK, ha='center', va='center', rotation=8, zorder=10)

# ---- labels ----
ax.text(3, 83, 'Cities', fontsize=34, color=CITY, fontweight='bold', va='center')
ax.text(97, 84, 'Generation sprawl', fontsize=32, color=SPRAWL, fontweight='bold', ha='center', va='center')
ax.text(152, 9, 'Energy burden', fontsize=30, color=BURDEN, fontweight='bold', ha='right', va='center')

os.makedirs(os.path.join(ROOT, 'assets'), exist_ok=True)
fig.savefig(os.path.join(ROOT, 'assets', 'concept.png'), dpi=200, facecolor='white')
print('written: assets/concept.png')
