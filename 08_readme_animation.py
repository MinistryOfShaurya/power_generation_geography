"""08_readme_animation.py -- the animated summary at the top of the README (assets/generation_sprawl.gif).

One frame per year, 1950-2025. Left: every operating plant, coloured by its distance to the nearest
2020 urban area (>=50,000 people). Right: the capacity-weighted distance of the fleet to the nearest
urban area, drawn up to that year, against the population's own distance (census years).
Also writes the last frame as assets/generation_sprawl.png.
Needs data_processed/ (Pipeline 1) and results/c1_relative_sprawl.csv (Pipeline 4).
"""
import os, sys, io, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import geopandas as gpd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.lines import Line2D
from PIL import Image

for f in glob.glob(os.path.join(FONTS, '*.ttf')): fm.fontManager.addfont(f)
plt.rcParams['font.family'] = 'Source Sans 3'
BG, INK, MUTED, GRID, ACC, POP = '#14181f', '#f1ede6', '#a9a39b', '#2c333d', '#e5751f', '#7fa7d9'
BANDS = [(-1, 0, 'inside a city', '#f3e3c3'), (0, 10, '0–10 km', '#f2a65a'), (10, 25, '10–25 km', '#e5751f'),
         (25, 50, '25–50 km', '#b4532a'), (50, 100, '50–100 km', '#5f87c6'), (100, 1e9, 'over 100 km', '#3b5fa8')]
OUTD = os.path.join(ROOT, 'assets'); os.makedirs(OUTD, exist_ok=True)

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet')); g = g[~g.state.isin(['AK', 'HI'])]
pm = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))[['plant_id', 'd_ua_km']]
states = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg')).to_crs(5070)
states = states[~states.STUSPS.isin(['AK', 'HI', 'PR', 'VI', 'GU', 'MP', 'AS'])]
ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')).to_crs(5070); ua = ua[ua.pop2020 >= 50000]
rel = pd.read_csv(os.path.join(OUT, 'c1_relative_sprawl.csv')); rel = rel[rel.group == 'all']
r25 = rel.set_index('year').loc[2025]
CAPTION = (f'Since 1970 the average megawatt moved {r25.cap_change_since_1970:.1f} km farther from cities\n'
           f'while people moved {-r25.pop_change_since_1970:.1f} km closer: {r25.relative_sprawl_since_1970:.1f} km of relative sprawl.')
pop = rel[rel.year <= 2020][['year', 'pop_d_ua']]

pts = gpd.GeoDataFrame(pm, geometry=gpd.points_from_xy(*g.drop_duplicates('plant_id').set_index('plant_id')
                       .reindex(pm.plant_id)[['lon', 'lat']].values.T), crs=4326).to_crs(5070)
xy = pd.DataFrame({'plant_id': pm.plant_id, 'x': pts.geometry.x.values, 'y': pts.geometry.y.values, 'd': pm.d_ua_km})

YEARS = list(range(1950, 2026))
series = []
for y in YEARS:
    st = operating(g, y).merge(pm, on='plant_id', how='left').dropna(subset=['d_ua_km'])
    series.append((y, st.cap_mw.sum() / 1000, (st.d_ua_km * st.cap_mw).sum() / st.cap_mw.sum()))
S = pd.DataFrame(series, columns=['year', 'gw', 'd'])
x0, y0, x1, y1 = states.total_bounds

def frame(y):
    fig = plt.figure(figsize=(12, 5.6), facecolor=BG)
    # map
    ax = fig.add_axes([0.0, 0.08, 0.56, 0.74]); ax.set_facecolor(BG); ax.set_axis_off()
    states.plot(ax=ax, color='#1d232c', edgecolor='#353d48', linewidth=0.35)
    ua.plot(ax=ax, color='#4a5462', linewidth=0)
    st = operating(g, y).groupby('plant_id', as_index=False).cap_mw.sum().merge(xy, on='plant_id').dropna(subset=['d'])
    st = st.sort_values('cap_mw', ascending=False)
    for lo, hi, _, c in BANDS:
        s = st[(st.d > lo) & (st.d <= hi)] if lo >= 0 else st[st.d <= 0]
        ax.scatter(s.x, s.y, s=np.clip(s.cap_mw, 0, None) / 22, c=c, alpha=0.85, linewidths=0.1, edgecolors=BG, zorder=3)
    ax.set_xlim(x0 - 3e4, x1 + 3e4); ax.set_ylim(y0 - 3e4, y1 + 3e4); ax.set_aspect('equal')
    h = [Line2D([], [], marker='o', ls='', color=c, label=l, markersize=7) for _, _, l, c in BANDS]
    lg = fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.02, 0.0), ncol=6, frameon=False, fontsize=10.5,
                    handletextpad=0.2, columnspacing=0.9, title='Distance from each plant to the nearest city', title_fontsize=10.5)
    lg.get_title().set_color(MUTED); [t.set_color(MUTED) for t in lg.get_texts()]
    # chart
    a2 = fig.add_axes([0.62, 0.2, 0.35, 0.52]); a2.set_facecolor(BG)
    for s_ in a2.spines.values(): s_.set_visible(False)
    a2.grid(color=GRID, lw=0.6); a2.tick_params(colors=MUTED, labelsize=10, length=0)
    a2.set_xlim(1948, 2027); a2.set_ylim(0, 36); a2.set_xticks([1950, 1970, 1990, 2010, 2025])
    a2.axvspan(1948, 1966, color='#1b2028', zorder=0)
    a2.text(1949, 1.2, 'early records\nincomplete', color='#6b7380', fontsize=8.5)
    d = S[S.year <= y]
    a2.plot(d.year, d.d, color=ACC, lw=2.6, zorder=3); a2.scatter([y], [d.d.iloc[-1]], color=ACC, s=40, zorder=4)
    p = pop[pop.year <= y]
    pi = np.interp(d.year, pop.year, pop.pop_d_ua)  # people's distance between census years (held at 2020 after 2020)
    a2.fill_between(d.year, pi, d.d, color=ACC, alpha=0.13, lw=0, zorder=1)
    if y >= 1985: a2.text(min(y, 2016) - 13, (np.interp(min(y, 2016) - 10, d.year, d.d) + np.interp(min(y, 2016) - 10, pop.year, pop.pop_d_ua)) / 2,
                          'the gap', color='#c9a58a', fontsize=10.5, ha='center', va='center', style='italic')
    if len(p): a2.plot(p.year, p.pop_d_ua, color=POP, lw=2.2, marker='o', ms=4, zorder=3)
    a2.text(2026, 33.5, 'power plants', color=ACC, fontsize=11, ha='right', fontweight='bold')
    a2.text(2026, 6.3, 'people', color=POP, fontsize=11, ha='right', fontweight='bold')
    a2.set_ylabel('km to nearest city (average)', color=MUTED, fontsize=10.5)
    # header
    r = S[S.year == y].iloc[0]
    fig.text(0.02, 0.93, 'Generation sprawl', color=INK, fontsize=26, fontweight='bold', va='center')
    fig.text(0.02, 0.865, 'US power plants have moved away from where people live', color=MUTED, fontsize=14, va='center')
    fig.text(0.62, 0.93, f'{y}', color=INK, fontsize=34, fontweight='bold', va='center')
    fig.text(0.735, 0.945, f'{r.gw:,.0f} GW operating', color=MUTED, fontsize=13, va='center')
    fig.text(0.735, 0.885, f'average megawatt {r.d:.1f} km from a city', color=ACC, fontsize=13, va='center', fontweight='bold')
    fig.text(0.62, 0.075, CAPTION, color=MUTED, fontsize=10.5, va='center')
    buf = io.BytesIO(); fig.savefig(buf, dpi=100, facecolor=BG); plt.close(fig); buf.seek(0)
    return Image.open(buf).convert('RGB')

if __name__ == '__main__':
    only = sys.argv[1:]  # optional: years to render as test PNGs
    if only:
        for y in map(int, only): frame(y).save(os.path.join(OUTD, f'_test_{y}.png'))
        sys.exit()
    frames = [frame(y) for y in YEARS]
    frames[-1].save(os.path.join(OUTD, 'generation_sprawl.png'))
    pal = frames[-1].quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    dur = [140] * len(q); dur[0] = 900; dur[YEARS.index(1970)] = 900; dur[-1] = 3500
    q[0].save(os.path.join(OUTD, 'generation_sprawl.gif'), save_all=True, append_images=q[1:], duration=dur, loop=0, optimize=True)
    print('frames', len(q), 'gif MB', round(os.path.getsize(os.path.join(OUTD, 'generation_sprawl.gif')) / 1e6, 1))
