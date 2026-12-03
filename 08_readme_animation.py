"""08_readme_animation.py -- the animation at the top of the README (assets/generation_sprawl.gif).

One frame per year, 1950-2025, drawn in the same style as the paper's figures.
Left: every operating plant, coloured by fuel and sized by capacity (as in Figure 1).
Right: capacity-weighted mean distance to the nearest 2020 urban area (>=50,000 people), all capacity and
excluding hydro, drawn up to that year, against the population's own mean distance (census years, as in Figure 6).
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
plt.rcParams.update({'font.family': ['Source Sans 3', 'DejaVu Sans'], 'axes.spines.top': False, 'axes.spines.right': False})
INK, MAROON, GREY, NOTE = '#222222', '#861F41', '#6f8fb8', '#555555'
OUTD = os.path.join(ROOT, 'assets'); os.makedirs(OUTD, exist_ok=True)

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & g.cap_mw.gt(0) & ~g.state.isin(['AK', 'HI', 'PR'])]
pm = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))[['plant_id', 'd_ua_km']]
states = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg')).to_crs(5070)
states = states[~states.STUSPS.isin(['AK', 'HI', 'PR', 'VI', 'GU', 'MP', 'AS'])]
ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')).to_crs(5070); ua = ua[ua.pop2020 >= 50000]
ua['geometry'] = ua.geometry.simplify(500)
rel = pd.read_csv(os.path.join(OUT, 'c1_relative_sprawl.csv')); rel = rel[rel.group == 'all']
pop = rel[rel.year <= 2020][['year', 'pop_d_ua']]
r25 = rel.set_index('year').loc[2025]

YEARS = list(range(1950, 2026))
series = []
for y in YEARS:
    st = operating(g, y).merge(pm, on='plant_id', how='left').dropna(subset=['d_ua_km'])
    nh = st[st.fuel != 'hydro']
    series.append((y, st.cap_mw.sum() / 1000, np.average(st.d_ua_km, weights=st.cap_mw), np.average(nh.d_ua_km, weights=nh.cap_mw)))
S = pd.DataFrame(series, columns=['year', 'gw', 'd_all', 'd_nohydro'])

def size(mw): return np.clip(mw, 0, None) / 14.0

def frame(y):
    fig = plt.figure(figsize=(12, 5.6), facecolor='white')
    fig.text(0.015, 0.955, 'US generating capacity and its distance from cities, 1950–2025', fontsize=15, fontweight='bold', color=INK, va='center')
    # map
    ax = fig.add_axes([0.0, 0.13, 0.6, 0.72])
    states.plot(ax=ax, color='#f4f2ef', edgecolor='#b9b4ad', linewidth=0.4, zorder=0)
    ua.plot(ax=ax, color='#d8d2ca', edgecolor='none', zorder=1)
    a = operating(g, y).groupby(['plant_id', 'fuel']).agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first')).reset_index()
    a = gpd.GeoDataFrame(a, geometry=gpd.points_from_xy(a.lon, a.lat), crs=4326).to_crs(5070).sort_values('cap', ascending=False)
    for fu in FUELS:
        s = a[a.fuel == fu]
        ax.scatter(s.geometry.x, s.geometry.y, s=size(s.cap), c=FUEL_COLOR[fu], alpha=0.65, linewidths=0.25, edgecolors='white', zorder=3)
    ax.set_axis_off(); ax.set_xlim(-2.4e6, 2.27e6); ax.set_ylim(2.6e5, 3.2e6)
    r = S[S.year == y].iloc[0]
    fig.text(0.015, 0.885, f'{y}', fontsize=19, fontweight='bold', color=INK, va='center')
    fig.text(0.085, 0.882, f'{r.gw:,.0f} GW operating, mean {r.d_all:.0f} km to the nearest urban area', fontsize=11, color='#444', va='center')
    h = [Line2D([], [], marker='o', ls='', color=FUEL_COLOR[f], alpha=0.8, label=FUEL_LABEL[f], markersize=7) for f in FUELS]
    fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.015, 0.035), ncol=5, frameon=False, fontsize=9.5,
               handletextpad=0.15, columnspacing=0.8)
    # chart
    a2 = fig.add_axes([0.665, 0.2, 0.31, 0.62])
    a2.axvspan(1949, 1970, color='#f1f1f1', lw=0, zorder=0)
    a2.text(1950.5, 1.0, 'retirements before 1970\nare incomplete', fontsize=8, color='#888', va='bottom')
    d = S[S.year <= y]
    a2.plot(d.year, d.d_all, color=INK, lw=2, label='Capacity, all fuels', zorder=3)
    a2.plot(d.year, d.d_nohydro, color=MAROON, lw=2, label='Capacity excluding hydro', zorder=3)
    p = pop[pop.year <= y]
    if len(p): a2.plot(p.year, p.pop_d_ua, color=GREY, lw=2, marker='o', ms=3.5, label='Population', zorder=3)
    else: a2.plot([], [], color=GREY, lw=2, marker='o', ms=3.5, label='Population')
    a2.set_xlim(1949, 2027); a2.set_ylim(0, 35); a2.set_xticks([1950, 1970, 1990, 2010, 2025])
    a2.grid(color='#e6e6e6', lw=0.6); a2.tick_params(labelsize=9.5)
    a2.set_ylabel('km to nearest urban area ≥50k (mean)', fontsize=10)
    a2.set_title('Mean distance to the nearest urban area', fontsize=11, fontweight='bold', loc='left', color=INK)
    a2.legend(loc='upper left', fontsize=9, frameon=False)
    if y == YEARS[-1]:
        a2.text(0.0, -0.2, f'1970–2025: capacity +{r25.cap_change_since_1970:.1f} km, population '
                f'−{-r25.pop_change_since_1970:.1f} km', transform=a2.transAxes, fontsize=9.5, color=INK)
    fig.text(0.015, 0.012, 'Contiguous US. Circle area proportional to capacity; grey fill: 2020 urban areas ≥50,000 people. '
             'Population: mean over county population centres, census years. Data: EIA-860, US Census Bureau.', fontsize=8, color=NOTE)
    buf = io.BytesIO(); fig.savefig(buf, dpi=100, facecolor='white'); plt.close(fig); buf.seek(0)
    return Image.open(buf).convert('RGB')

if __name__ == '__main__':
    only = sys.argv[1:]  # optional: years to render as test PNGs
    if only:
        for y in map(int, only): frame(y).save(os.path.join(OUTD, f'_test_{y}.png'))
        sys.exit()
    frames = [frame(y) for y in YEARS]
    frames[-1].save(os.path.join(OUTD, 'generation_sprawl.png'))
    keys = [frames[YEARS.index(k)] for k in (1950, 1970, 1990, 2010, 2025)]   # one palette from several years, so no fuel colour is lost
    strip = Image.new('RGB', (keys[0].width, keys[0].height * len(keys)))
    for i, k in enumerate(keys): strip.paste(k, (0, i * k.height))
    pal = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    rgb = pal.getpalette()[:768]; w = max(range(len(rgb) // 3), key=lambda i: sum(rgb[3 * i:3 * i + 3]))
    rgb[3 * w:3 * w + 3] = [255, 255, 255]                                            # keep the background pure white
    P = np.array(rgb, dtype=float).reshape(-1, 3)
    def to_palette(f):                                                                # exact nearest palette colour
        a = np.asarray(f).reshape(-1, 3).astype(np.int64); code = (a[:, 0] << 16) | (a[:, 1] << 8) | a[:, 2]
        u, inv = np.unique(code, return_inverse=True)
        uc = np.stack([(u >> 16) & 255, (u >> 8) & 255, u & 255], axis=1).astype(float)
        idx = np.concatenate([((uc[i:i + 4096, None, :] - P[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(uc), 4096)])
        out = Image.fromarray(idx[inv].reshape(f.height, f.width).astype(np.uint8), 'P'); out.putpalette(rgb); return out
    q = [to_palette(f) for f in frames]
    dur = [140] * len(q); dur[0] = 1000; dur[YEARS.index(1970)] = 1000; dur[-1] = 4000
    q[0].save(os.path.join(OUTD, 'generation_sprawl.gif'), save_all=True, append_images=q[1:], duration=dur, loop=0, optimize=True)
    print('frames', len(q), 'gif MB', round(os.path.getsize(os.path.join(OUTD, 'generation_sprawl.gif')) / 1e6, 1))
