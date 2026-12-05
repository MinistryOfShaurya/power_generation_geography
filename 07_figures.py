"""07_figures.py -- all paper figures (300 dpi PNG + PDF) into figures/.
Projection for maps: CONUS Albers Equal Area (EPSG:5070). Symbol sizes are fixed across panels."""
import os, sys, warnings
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from matplotlib import font_manager as _fm
for _f in __import__('glob').glob(os.path.join(FONTS, 'source-sans-3-latin-*.ttf')): _fm.fontManager.addfont(_f)

from figstyle import STYLE, W1, W15, W2, finish, save_all, ACCENT, ACCENT_LIGHT, CONTRAST, TEAL, OCHRE, PURPLE, INK, GREY, LIGHT, NEAR_FAR
plt.rcParams.update(STYLE)
os.makedirs(FIG, exist_ok=True)
SRC = 'Source: EIA-860 (2025 final, 2013–2024, 860A/B 1990–2000); Census 2020 urban areas. Albers Equal Area (EPSG:5070).'
def save(fig, name):
    finish(fig, name); save_all(fig, os.path.join(FIG, name))

states = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg')).to_crs(5070)
states = states[~states.STUSPS.isin(['AK', 'HI', 'PR'])]
ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')).to_crs(5070); ua = ua[ua.pop2020 >= 50000]
ua_s = ua.copy(); ua_s['geometry'] = ua_s.geometry.simplify(500)
g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & ~g.state.isin(['AK', 'HI', 'PR']) & g.cap_mw.gt(0)]
res = pd.read_csv(os.path.join(OUT, 'c1_capacity_weighted_metrics.csv'))
pp = pd.read_csv(os.path.join(OUT, 'c1_people_to_plants.csv'))

def line50(ax, x, y, color, label=None, ms=3, lw=1.6, **kw):
    """A series from 1960 on, with 1950 shown faint and hollow: the 1950 fleet is the least complete (03b)."""
    x = np.asarray(x); y = np.asarray(y, float); m = x >= 1960
    ax.plot(x[m], y[m], color=color, marker='o', ms=ms, lw=lw, label=label, **kw)
    if (~m).any() and m.any():
        ax.plot(np.r_[x[~m], x[m][:1]], np.r_[y[~m], y[m][:1]], color=color, lw=lw * 0.6, ls=':', alpha=0.6)
        ax.plot(x[~m], y[~m], ls='', marker='o', ms=ms, mfc='white', mec=color, mew=0.8, alpha=0.8)

def band(ax, x, lo, hi, color):
    """Plant-resampling range of a series, as a light band (from 1960: the 1950 fleet is the least complete)."""
    x = np.asarray(x); m = x >= 1960; ax.fill_between(x[m], np.asarray(lo, float)[m], np.asarray(hi, float)[m], color=color, alpha=0.14, lw=0, zorder=1)

def basemap(ax, ua_on=True):
    states.plot(ax=ax, color='#f4f2ef', edgecolor='#b9b4ad', linewidth=0.35, zorder=0)
    if ua_on: ua_s.plot(ax=ax, color='#aaa39a', edgecolor='none', zorder=1)
    ax.set_axis_off(); ax.set_xlim(-2.4e6, 2.27e6); ax.set_ylim(2.6e5, 3.2e6)

def scalebar(ax, km=500):
    x0, y0 = -2.2e6, 3.4e5
    ax.plot([x0, x0 + km * 1000], [y0, y0], color=INK, lw=1.5, solid_capstyle='butt')
    ax.text(x0 + km * 500, y0 + 4e4, f'{km} km', ha='center', fontsize=7)

def size(mw): return np.clip(mw, 0, None) / 45.0  # fixed: 1000 MW -> 22 pt^2

# ---------- Fig 1: fleet maps by year ----------
pl = g.groupby(['plant_id', 'fuel']).agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first')).reset_index()
yrs = [1950, 1970, 1990, 2010, 2025]
fig, axes = plt.subplots(3, 2, figsize=(W2, 7.6)); axes = axes.ravel()
for ax, y in zip(axes, yrs):
    st = operating(g, y)
    a = st.groupby(['plant_id', 'fuel']).agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first')).reset_index()
    a = gpd.GeoDataFrame(a, geometry=gpd.points_from_xy(a.lon, a.lat), crs=4326).to_crs(5070).sort_values('cap', ascending=False)
    basemap(ax)
    for fu in FUELS:
        s = a[a.fuel == fu]
        ax.scatter(s.geometry.x, s.geometry.y, s=size(s.cap), c=FUEL_COLOR[fu], alpha=0.65, linewidths=0.2, edgecolors='white', zorder=3)
    tot = st.cap_mw.sum() / 1000
    r = res[(res.kind == 'stock') & (res.fuel == 'all') & (res.year == y)].iloc[0]
    ax.set_title(f'{y}', fontsize=10, loc='left'); ax.text(0.99, 1.015, f'{tot:,.0f} GW operating, mean {r.d_ua:.0f} km to urban area', transform=ax.transAxes, ha='right', va='bottom', fontsize=6.8, color='#444')
ax = axes[-1]; ax.set_axis_off()
h = [Line2D([], [], marker='o', ls='', color=FUEL_COLOR[f], label=FUEL_LABEL[f], markersize=6) for f in FUELS]
l1 = ax.legend(handles=h, loc='upper left', bbox_to_anchor=(0.0, 1.0), fontsize=7, title='Fuel', title_fontsize=7.5)
ax.add_artist(l1)
hs = [plt.scatter([], [], s=size(m), color='#888888', alpha=0.6, label=f'{m:,} MW') for m in (100, 1000, 3000)]
ax.legend(handles=hs, loc='upper left', bbox_to_anchor=(0.55, 1.0), fontsize=7, title='Capacity per\nplant and fuel', title_fontsize=7.5, labelspacing=1.6, borderpad=1)
FIG1_NOTE = 'Grey fill: 2020 urban areas ≥50,000 people. ' + SRC
scalebar(axes[0])
fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.text(0.01, 0.0, FIG1_NOTE, fontsize=6.5, color='#444'); save(fig, 'fig01_fleet_maps')

# ---------- Fig 26 (paper Figure 2): capacity added in each period, by distance to the nearest urban area ----------
BANDS = [0, 0.001, 10, 25, 50, 100, 1e4]
BLAB = ['Inside an urban area', '0–10 km', '10–25 km', '25–50 km', '50–100 km', 'Over 100 km']
BCOL = NEAR_FAR
PERIODS = [(1950, 1969), (1970, 1989), (1990, 2009), (2010, 2025)]
pmd = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))[['plant_id', 'd_ua_km']]
add = g[g.status_class.isin(['operable', 'retired']) & g.open_year.notna()].merge(pmd, on='plant_id')
fig = plt.figure(figsize=(W2, 7.0))
gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 0.62], hspace=0.36, wspace=0.02)
shares, means, gws = [], [], []
for k, (lo, hi) in enumerate(PERIODS):
    ax = fig.add_subplot(gs[k // 2, k % 2]); basemap(ax)
    a = add[add.open_year.between(lo, hi)]
    pa = a.groupby('plant_id').agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first'), d=('d_ua_km', 'first')).reset_index()
    pa = gpd.GeoDataFrame(pa, geometry=gpd.points_from_xy(pa.lon, pa.lat), crs=4326).to_crs(5070).sort_values('cap', ascending=False)
    b = np.digitize(pa.d, BANDS[1:-1])
    for j in range(6):
        s = pa[b == j]; ax.scatter(s.geometry.x, s.geometry.y, s=size(s.cap), c=BCOL[j], alpha=0.75, linewidths=0.2, edgecolors='white', zorder=3)
    ab = np.digitize(a.d_ua_km, BANDS[1:-1])
    shares.append([a.cap_mw[ab == j].sum() / a.cap_mw.sum() for j in range(6)])
    means.append(np.average(a.d_ua_km, weights=a.cap_mw)); gws.append(a.cap_mw.sum() / 1000)
    ax.text(0.0, 1.09, f'{lo}–{hi}', transform=ax.transAxes, ha='left', va='bottom', fontsize=9.5, fontweight='bold')
    ax.text(0.0, 1.012, f'{gws[-1]:,.0f} GW added, mean {means[-1]:.0f} km to urban area', transform=ax.transAxes, ha='left', va='bottom', fontsize=7, color='#444')
scalebar(fig.axes[2])
_key = [fig.axes[0].scatter([], [], s=size(mw), c='#8a8a8a', alpha=0.75, linewidths=0.2, edgecolors='white', label=f'{mw:,} MW') for mw in (250, 1000, 3000)]
fig.axes[0].legend(handles=_key, loc='lower left', bbox_to_anchor=(-0.03, -0.13), fontsize=6.5, title='Capacity added', title_fontsize=6.5, labelspacing=0.9, borderpad=0.2, handletextpad=0.4)
axb = fig.add_subplot(gs[2, :]); left = np.zeros(4); yy = np.arange(4)[::-1]
for j in range(6):
    v = np.array([sh[j] for sh in shares]) * 100
    axb.barh(yy, v, left=left, color=BCOL[j], height=0.62, label=BLAB[j], edgecolor='white', linewidth=0.6)
    for yk, lk, vk in zip(yy, left, v):
        if vk >= 6: axb.text(lk + vk / 2, yk, f'{vk:.0f}%', ha='center', va='center', fontsize=6.5, color='white' if j in (0, 1, 5) else INK)
    left += v
axb.set_yticks(yy, [f'{lo}–{hi}' for lo, hi in PERIODS], fontsize=7.5); axb.set_xlim(0, 100); axb.set_xlabel('Share of capacity added in the period (%)', fontsize=7.5)
axb.grid(False); axb.tick_params(axis='x', labelsize=7)
axb.legend(ncol=6, fontsize=6.5, loc='lower center', bbox_to_anchor=(0.5, 1.0), handlelength=1.2, columnspacing=0.8, frameon=False)
fig.text(0.01, 0.0, 'Units that opened in each period and remained in, or retired from, the federal record; units retired before about 1990 that never appeared in a surviving file '
         'are missing, so 1950–1969 is incomplete. Distance from each plant to the nearest 2020 urban area (≥50,000 people, grey). ' + SRC, fontsize=6, color='#444', wrap=True)
save(fig, 'fig26_new_capacity_by_distance')

# ---------- Fig 2: capacity-weighted distance to urban area by fuel ----------
st = res[res.kind == 'stock']
fig, axes = plt.subplots(1, 2, figsize=(W2, 3.2), gridspec_kw={'width_ratios': [1, 1.25]})
ax = axes[0]
for fg, col, lab in [('all', INK, 'All capacity'), ('all_ex_hydro', ACCENT, 'All capacity excluding hydro')]:
    s = st[st.fuel == fg]; line50(ax, s.year, s.d_ua, col, lab); band(ax, s.year, s.d_ua_lo, s.d_ua_hi, col)
_gw = pd.read_csv(os.path.join(OUT, 'c1_generation_weighted_series.csv')); _gw = _gw[(_gw.group == 'all') & _gw.weight.str.startswith('generation (state')]
_g0 = pd.read_csv(os.path.join(OUT, 'c1_generation_weighted_series.csv')); _g0 = _g0[(_g0.group == 'all') & (_g0.year == 1950) & _g0.weight.str.startswith('generation (fuel-year')]
_gw = pd.concat([_g0, _gw]).sort_values('year')
line50(ax, _gw.year, _gw.d_ua, CONTRAST, 'All, weighted by electricity produced', ms=2.5, lw=1.2)
_md = st[st.fuel == 'all']; ax.plot(_md.year, _md.d_ua_median, color=INK, ls='--', lw=1.0, marker='s', ms=2.6, mfc='white', label='All capacity, median')          # half of capacity lies nearer than this
_ci = pd.read_csv(os.path.join(OUT, 'c1_change_intervals.csv')); _ci = _ci[(_ci.y0 == 1970) & (_ci.y1 == 2025) & (_ci.weight == 'capacity') & _ci.metric.str.startswith('distance to 2020')].set_index('group')
_note = 'Change 1970–2025 with 95% interval (plants resampled): ' + '; '.join(f'{lab} +{_ci.change[k]:.1f} km ({_ci.change_lo[k]:.1f} to {_ci.change_hi[k]:.1f})' for k, lab in [('all', 'all capacity'), ('all_ex_hydro', 'excluding hydro')]) + '.'
ax.set_ylabel('Capacity-weighted mean distance to\nthe nearest 2020 urban area (km)'); ax.set_ylim(0, None); ax.legend(loc='upper left', fontsize=6.5)
ax.set_title('a  Whole fleet', loc='left')
ax = axes[1]
for fu in ['coal', 'gas', 'gas_peaker', 'oil', 'nuclear', 'hydro', 'wind', 'solar', 'storage']:
    s = st[(st.fuel == fu) & (st.gw > 1)]
    line50(ax, s.year, s.d_ua, FUEL_COLOR[fu], FUEL_LABEL[fu], ms=2.5, lw=1.3)
ax.set_ylim(0, None); ax.set_title('b  By fuel (fleets >1 GW)', loc='left'); ax.legend(fontsize=6.5, ncol=1, loc='upper left', bbox_to_anchor=(1.0, 1.0))
fig.text(0.01, -0.06, _note + '\nDistance is 0 for plants inside an urban area. Fixed 2020 urban-area geography. Hollow markers: 1950, when the reconstructed fleet is least complete.', fontsize=6.5)
fig.tight_layout(); save(fig, 'fig02_distance_to_urban_by_fuel')

# ---------- Fig 3: three views of 'distance' ----------
fig, axes = plt.subplots(1, 3, figsize=(W2, 3.3))
ax = axes[0]
for fg, col, lab in [('all', INK, 'All'), ('all_ex_hydro', ACCENT, 'Excluding hydro'), ('fossil', FUEL_COLOR['gas'], 'Fossil')]:
    s = st[st.fuel == fg]; line50(ax, s.year, s.pop50 * 100, col, lab, ms=2.5, lw=1.3); band(ax, s.year, s.pop50_lo * 100, s.pop50_hi * 100, col)
LEG = dict(fontsize=6.5, loc='upper center', bbox_to_anchor=(0.5, -0.16), handlelength=1.6)
ax.set_title('a  Neighbours per MW', loc='left'); ax.set_ylabel('Share of US population within 50 km\nof the average megawatt (%)'); ax.legend(**LEG); ax.set_ylim(0, None)
ax = axes[1]
for fg, col, lab in [('all', INK, 'Any plant'), ('fossil', FUEL_COLOR['gas'], 'Fossil plant')]:
    s = pp[pp.fuel == fg]; line50(ax, s.year, s.d_people_to_plant, col, lab + ', mean', ms=2.5, lw=1.3)
    line50(ax, s.year, s.d_people_to_plant_median, col, lab + ', median', ms=2, lw=1.0, ls='--')
ax.set_title('b  Person to nearest plant', loc='left'); ax.set_ylabel('Distance from residents to the\nnearest plant (km)'); ax.legend(**LEG); ax.set_ylim(0, None)
ax = axes[2]
for fg, col, lab in [('all', INK, 'All fuels'), ('fossil', FUEL_COLOR['gas'], 'Fossil'), ('vre_storage', FUEL_COLOR['wind'], 'Wind, solar and storage')]:
    s = pp[pp.fuel == fg].dropna(subset=['d_people_to_1GW']); line50(ax, s.year, s.d_people_to_1GW, col, lab, ms=2.5, lw=1.3)
ax.set_yscale('log'); ax.set_title('c  Person to 1 GW of capacity', loc='left'); ax.set_ylabel('Radius needed to reach 1 GW (km)'); ax.legend(**LEG)
fig.tight_layout(); save(fig, 'fig03_three_distance_views')

# ---------- Fig 4: share of capacity within bands of urban areas ----------
fig, axes = plt.subplots(1, 2, figsize=(W2, 2.8))
for ax, fg, t in [(axes[0], 'all', 'a  All capacity'), (axes[1], 'all_ex_hydro', 'b  Excluding hydro')]:
    s = st[st.fuel == fg].set_index('year')
    bands = [('share_ua_0km', 'Inside'), ('share_ua_10km', '0–10 km'), ('share_ua_25km', '10–25 km'), ('share_ua_50km', '25–50 km'), ('share_ua_100km', '50–100 km')]
    cols = NEAR_FAR[:5]
    prev = np.zeros(len(s))
    for (c, lab), col in zip(bands, cols):
        ax.fill_between(s.index, prev * 100, s[c].values * 100, color=col, label=lab, lw=0); prev = s[c].values
    ax.set_ylim(0, 100); ax.set_title(t, loc='left'); ax.set_ylabel('Share of capacity by distance\nto the nearest urban area (%)')
axes[1].legend(loc='upper left', bbox_to_anchor=(1.0, 1.0), fontsize=6.5, ncol=1, title='Distance to\nurban area', title_fontsize=6.5)
fig.tight_layout(); save(fig, 'fig04_capacity_share_bands')

# ---------- Fig 5: vintage heatmap ----------
v = res[(res.kind == 'vintage') & res.fuel.isin(['coal', 'gas', 'gas_peaker', 'oil', 'nuclear', 'hydro', 'wind', 'solar', 'storage'])]
H = v.pivot(index='fuel', columns='year', values='d_ua').reindex(['coal', 'gas', 'gas_peaker', 'oil', 'nuclear', 'hydro', 'wind', 'solar', 'storage'])
GW = v.pivot(index='fuel', columns='year', values='gw').reindex(H.index)
H = H.where(GW >= 0.5)
fig, ax = plt.subplots(figsize=(W2, 3.0))
im = ax.imshow(H.values, cmap='YlOrBr', vmin=0, vmax=80, aspect='auto')
for i in range(H.shape[0]):
    for j in range(H.shape[1]):
        if np.isfinite(H.values[i, j]):
            ax.text(j, i, f'{H.values[i, j]:.0f}\n{GW.values[i, j]:.0f} GW', ha='center', va='center', fontsize=5.8, color='white' if H.values[i, j] > 50 else INK)
lab = {1950: '1941–50', 1960: '1951–60', 1970: '1961–70', 1980: '1971–80', 1990: '1981–90', 2000: '1991–00', 2010: '2001–10', 2020: '2011–20', 2025: '2021–25'}
ax.set_xticks(range(H.shape[1])); ax.set_xticklabels([lab[c] for c in H.columns]); ax.set_yticks(range(H.shape[0])); ax.set_yticklabels([FUEL_LABEL[f] for f in H.index])
ax.grid(False); cb = fig.colorbar(im, ax=ax, fraction=0.03); cb.set_label('Mean distance to the nearest urban area (km)')
ax.set_title('New capacity by decade online: capacity-weighted distance to nearest urban area (cells with <0.5 GW blank)', loc='left', fontsize=8.5)
fig.tight_layout(); save(fig, 'fig05_vintage_heatmap')

# ---------- Fig 6: queue vs fleet ----------
Q = pd.read_csv(os.path.join(OUT, 'c1_queue_decomposition.csv'))          # fleet and queue in the same resource classes (04b)
fuels = ['gas', 'solar', 'storage', 'wind', 'nuclear', 'coal', 'hydro', 'other', 'all']
ac = Q[Q.queue_status == 'active'].set_index('resource'); wd = Q[Q.queue_status == 'withdrawn'].set_index('resource')
fig, ax = plt.subplots(figsize=(W2, 2.8)); x = np.arange(len(fuels)); w = 0.27
ax.bar(x - w, [ac.km_fleet[f] for f in fuels], w, color=GREY, label='Operating fleet, 2025')
ax.bar(x, [ac.km_queue[f] for f in fuels], w, color=ACCENT, label='Active requests, end of 2025')
ax.bar(x + w, [wd.km_queue[f] for f in fuels], w, color=ACCENT_LIGHT, label='Withdrawn requests')
for i, f in enumerate(fuels):
    if f != 'all': ax.text(i, ac.km_queue[f] + 1, (f'{100 * ac.share_queue[f]:.0f}%' if ac.share_queue[f] >= 0.005 else '<1%'), ha='center', fontsize=6, va='bottom')
ax.set_xticks(x); ax.set_xticklabels([f.capitalize() for f in fuels]); ax.set_ylabel('Capacity-weighted distance from the county\ncentre to the nearest urban area (km)')
ax.legend(fontsize=7, loc='upper left'); ax.grid(axis='x', visible=False); ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
fig.tight_layout(); save(fig, 'fig06_queue_vs_fleet')

# ---------- Fig 7: queue map ----------
qg = gpd.read_file(os.path.join(PROC, 'lbnl_queue_county.gpkg'))
qg = qg[qg.q_status == 'active']
qg['mw'] = qg[['mw_1', 'mw_2', 'mw_3']].apply(pd.to_numeric, errors='coerce').fillna(0).sum(axis=1)
qg['grp'] = qg.type_clean.map({'Solar': 'solar', 'Solar+Battery': 'solar', 'Wind': 'wind', 'Offshore Wind': 'wind', 'Wind+Battery': 'wind', 'Battery': 'storage', 'Other Storage': 'storage', 'Gas': 'gas', 'Gas+Oil': 'gas'}).fillna('other')
a = qg.groupby(['fips_code', 'grp']).agg(mw=('mw', 'sum'), x=('geometry', lambda s: s.iloc[0].x), y=('geometry', lambda s: s.iloc[0].y)).reset_index()
fig, axes = plt.subplots(2, 2, figsize=(W2, 5.0)); axes = axes.ravel()
for ax, gr in zip(axes, ['solar', 'wind', 'storage', 'gas']):
    basemap(ax); s = a[a.grp == gr]
    ax.scatter(s.x, s.y, s=size(s.mw) / 2, color=FUEL_COLOR[gr], alpha=0.55, edgecolors='white', linewidths=0.2, zorder=3)
    ax.set_title(f'{FUEL_LABEL[gr]}: {s.mw.sum()/1000:,.0f} GW active', loc='left', fontsize=8.5)
hs = [plt.scatter([], [], s=size(m) / 2, color='#888', alpha=0.6, label=f'{m:,} MW') for m in (500, 2000, 6000)]
fig.tight_layout(rect=(0, 0.09, 1, 1))
fig.legend(handles=hs, loc='lower center', ncol=3, fontsize=8, title='Active requests per county', title_fontsize=8, bbox_to_anchor=(0.5, 0.025), columnspacing=2.5)
fig.text(0.01, 0.0, 'Symbols at county population-weighted centroids (queue data have no project coordinates). Source: LBNL Queued Up (2026 ed., data to end-2025).', fontsize=6)
save(fig, 'fig07_queue_maps')

# ---------- Fig 8: data centres map ----------
dc = gpd.read_file(os.path.join(PROC, 'data_centers.gpkg'), layer='data_centers').to_crs(5070)
dc = dc[(dc.lat > 24) & (dc.lat < 50) & (dc.lon > -125)]
ss = gpd.read_file(os.path.join(PROC, 'substations_hv.gpkg')).to_crs(5070)
ss = ss[~ss.STATE.isin(['AK', 'HI'])]
op = operating(g, 2025); pla = op.groupby('plant_id').agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first')).reset_index()
pla = pla[pla.cap >= 100]; pla = gpd.GeoDataFrame(pla, geometry=gpd.points_from_xy(pla.lon, pla.lat), crs=4326).to_crs(5070)
rc = gpd.read_file(os.path.join(PROC, 'retired_coal_sites.gpkg')).to_crs(5070)
fig = plt.figure(figsize=(W2, 6.2))
ax = fig.add_axes([0, 0.36, 1, 0.64]); basemap(ax)
ax.scatter(ss.geometry.x, ss.geometry.y, s=0.6, color='#7d9bb5', alpha=0.6, zorder=2, label='Substation ≥230 kV')
ax.scatter(pla.geometry.x, pla.geometry.y, s=size(pla.cap) / 3, facecolor='none', edgecolor='#666', lw=0.4, zorder=3, label='Plant ≥100 MW (2025)')
ax.scatter(rc.geometry.x, rc.geometry.y, s=10, marker='x', color='#3b3b3b', lw=0.7, zorder=4, label='Retired coal site')
ax.scatter(dc.geometry.x, dc.geometry.y, s=7, color=ACCENT, zorder=5, label='Data centre')
ax.legend(loc='lower left', fontsize=6.5, markerscale=1.5); ax.set_title('a  Data centres, generation and the high-voltage grid', loc='left')
# zooms
zooms = [('b  Northern Virginia', -77.9, -77.0, 38.6, 39.3), ('c  Dallas–Fort Worth', -97.6, -96.4, 32.5, 33.2), ('d  Central Ohio', -83.4, -82.5, 39.7, 40.3)]
import pyproj
tf = pyproj.Transformer.from_crs(4326, 5070, always_xy=True)
for i, (t, x0, x1, y0, y1) in enumerate(zooms):
    axz = fig.add_axes([0.01 + i * 0.335, 0.0, 0.31, 0.33])
    X0, Y0 = tf.transform(x0, y0); X1, Y1 = tf.transform(x1, y1)
    ua_s.plot(ax=axz, color='#d8d2ca', edgecolor='none'); states.boundary.plot(ax=axz, color='#b9b4ad', lw=0.4)
    axz.scatter(ss.geometry.x, ss.geometry.y, s=6, color='#7d9bb5', zorder=2)
    axz.scatter(pla.geometry.x, pla.geometry.y, s=size(pla.cap) / 2, facecolor='none', edgecolor='#666', lw=0.6, zorder=3)
    axz.scatter(dc.geometry.x, dc.geometry.y, s=9, color=ACCENT, zorder=5)
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; hw = max(X1 - X0, Y1 - Y0) / 2
    axz.set_xlim(cx - hw, cx + hw); axz.set_ylim(cy - hw, cy + hw); axz.set_aspect('equal'); axz.set_xticks([]); axz.set_yticks([]); axz.set_xlabel(''); axz.set_ylabel(''); axz.grid(False); axz._keep_title = True; axz.set_title(t, loc='left', fontsize=8)
    X0, Y0 = cx - hw, cy - hw
    km = 20; axz.plot([X0 + 3000, X0 + 3000 + km * 1000], [Y0 + 3000] * 2, color=INK, lw=1.5); axz.text(X0 + 3000 + km * 500, Y0 + 5000, f'{km} km', ha='center', fontsize=6, zorder=9, bbox=dict(facecolor='white', edgecolor='none', alpha=0.85, pad=0.8))
fig.text(0.01, -0.035, 'Sources: OpenStreetMap (via Overpass) + Wikidata data-centre features; HIFLD-derived substations (2022 vintage); EIA-860 2025. Albers Equal Area.', fontsize=6)
save(fig, 'fig08_datacentre_map')

# ---------- Fig 9: ECDFs DC vs ordinary load ----------
F = pd.read_csv(os.path.join(OUT, 'c2_datacenter_features.csv'))
import importlib
tr = pd.read_csv(os.path.join(PROC, 'tract_acs2023.csv'), dtype={'state_fips': str})
S2 = pd.read_csv(os.path.join(OUT, 'c2_datacenter_distance_summary.csv'))
fig, axes = plt.subplots(1, 3, figsize=(W2, 2.5))
# recompute tract features for ECDF from saved summary is not possible; re-derive quickly with the same functions
sys.argv = ['']
from sklearn.neighbors import BallTree
trc = tr[~tr.state_fips.isin(['02', '15', '72'])].copy()
trc['plat'] = trc.cenpop2020_lat.fillna(trc.intpt_lat); trc['plon'] = trc.cenpop2020_lon.fillna(trc.intpt_lon); trc = trc[trc.plat.notna()]
ssl = gpd.read_file(os.path.join(PROC, 'substations_hv.gpkg')); ssl = ssl[~ssl.STATE.isin(['AK', 'HI'])]
d_sub = nearest_km(tree(ssl.lat, ssl.lon), trc.plat.values, trc.plon.values)[0][:, 0]
d_pl = nearest_km(tree(pla.lat, pla.lon), trc.plat.values, trc.plon.values)[0][:, 0]
_rc = gpd.read_file(os.path.join(PROC, 'retired_coal_sites.gpkg')); d_rc = nearest_km(tree(_rc.lat, _rc.lon), trc.plat.values, trc.plon.values)[0][:, 0]
w = trc.pop_total.fillna(0).values
def wecdf(ax, x, w, **kw):
    o = np.argsort(x); c = np.cumsum(w[o]) / w.sum(); ax.plot(x[o], c, **kw)
for ax, (col, tl, xx) in zip(axes, [('d_sub230', 'a  To nearest ≥230 kV substation', d_sub), ('d_plant100', 'b  To nearest plant ≥100 MW', d_pl), ('d_retired_coal', 'c  To nearest retired coal site', d_rc)]):
    wecdf(ax, F[col].values, np.ones(len(F)), color=ACCENT, lw=1.6, label='Data centres')
    hy = F[F.hyperscaler]; wecdf(ax, hy[col].values, np.ones(len(hy)), color=ACCENT, lw=1.0, ls='--', label='Hyperscaler sites')
    if xx is not None: wecdf(ax, xx, w, color=INK, lw=1.4, label='Residents')
    ax.set_xscale('log'); ax.set_xlim(0.1, 500); ax.set_xticks([0.1, 1, 10, 100]); ax.set_xticklabels(['0.1', '1', '10', '100']); ax.set_title(tl, loc='left', fontsize=8); ax.set_xlabel('Distance (km)'); ax.set_ylim(0, 1)
axes[0].set_ylabel('Cumulative share of sites or residents')
h_, l_ = axes[0].get_legend_handles_labels(); fig.tight_layout(rect=(0, 0.1, 1, 1))
fig.legend(h_, l_, loc='lower center', ncol=3, fontsize=8, bbox_to_anchor=(0.5, 0.0)); save(fig, 'fig09_datacentre_ecdf')

# ---------- Fig 10: matched by local population decile ----------
M = pd.read_csv(os.path.join(OUT, 'c2_matched_by_density_decile.csv'))
fig, axes = plt.subplots(1, 2, figsize=(W2, 2.6))
for ax, v, t in [(axes[0], 'd_sub230', 'a  Distance to ≥230 kV substation'), (axes[1], 'd_plant100', 'b  Distance to plant ≥100 MW')]:
    s = M[M['var'] == v]; ax.plot(s.decile + 1, s.dc, color=ACCENT, marker='o', label='Data centres, median'); ax.plot(s.decile + 1, s.load, color=INK, marker='s', label='Residents, population-weighted mean')
    ax.set_xlabel('Decile of population within 25 km (1 = sparsest)'); ax.set_ylabel('Distance to nearest substation\nof 230 kV or more (km)' if v == 'd_sub230' else 'Distance to nearest plant\nof 100 MW or more (km)'); ax.set_title(t, loc='left', fontsize=8.5); ax.set_ylim(0, None)
axes[0].legend(fontsize=6.5)
fig.tight_layout(); save(fig, 'fig10_datacentre_matched')

# ---------- Fig 15: survivorship ----------
V = pd.read_csv(os.path.join(OUT, 'validation_capacity_vs_eia.csv'))
fig, axes = plt.subplots(1, 3, figsize=(W2, 2.5))
for ax, grp in zip(axes, ['fossil', 'hydro', 'nuclear']):
    s = V[V.group == grp]
    ax.plot(s.year, s.eia_summer_mw / 1000, color=INK, lw=1.5, label='EIA published (net summer)')
    ax.plot(s.year, s.recon_mw / 1000, color=ACCENT, lw=1.3, label='Reconstructed (nameplate)')
    ax.plot(s.year, s.recon_no_backfill_mw / 1000, color=ACCENT, lw=1, ls='--', label='Reconstructed, no 1990s backfill')
    ax.set_title(grp.capitalize(), loc='left'); ax.set_ylabel('Capacity (GW)')
h_, l_ = axes[0].get_legend_handles_labels(); fig.tight_layout(rect=(0, 0.12, 1, 1))
fig.legend(h_, l_, loc='lower center', ncol=3, fontsize=8, bbox_to_anchor=(0.5, 0.0)); save(fig, 'fig15_survivorship')

# ---------- Fig 16: sensitivity ----------
SV = pd.read_csv(os.path.join(OUT, 'validation_sensitivity.csv'))
fig, ax = plt.subplots(figsize=(W15, 3.0))
cols = {'baseline (all fuels, UA>=50k 2020, backfill on)': INK, 'excluding hydro': ACCENT, 'no backfilled units': OCHRE, 'plants >=100 MW only': CONTRAST,
        '2010 urbanized areas instead of 2020 UA>=50k': TEAL, 'exclude county-centroid coordinates': '#8fb04a', 'all 2020 urban areas (incl. <50k)': GREY,
        'unweighted plant mean (count, not MW)': '#e0b020', 'unweighted plant mean, plants >=20 MW': '#e0b020'}
SLAB = {'baseline (all fuels, UA>=50k 2020, backfill on)': 'Baseline', 'excluding hydro': 'Excluding hydro', 'no backfilled units': 'No backfilled units',
        'plants >=100 MW only': 'Plants of 100 MW or more', '2010 urbanized areas instead of 2020 UA>=50k': '2010 urbanized areas',
        'exclude county-centroid coordinates': 'Without county-centroid coordinates', 'all 2020 urban areas (incl. <50k)': 'All 2020 urban areas',
        'unweighted plant mean (count, not MW)': 'Unweighted mean over plants', 'unweighted plant mean, plants >=20 MW': 'Unweighted mean, plants of 20 MW or more'}
for k, c in cols.items():
    s = SV[SV.variant == k]; ax.plot(s.year, s.d_ua, color=c, marker='o', ms=2.5, lw=1.2, label=SLAB[k], ls='--' if '>=20 MW' in k else '-')
ax.set_ylabel('Mean distance to urban area (km)'); ax.legend(fontsize=6, loc='upper left', bbox_to_anchor=(1, 1)); ax.set_ylim(0, None)
fig.tight_layout(); save(fig, 'fig16_sensitivity')

# ---------- Fig 17: capacity vs generation weighted ----------
GWm = pd.read_csv(os.path.join(OUT, 'c1_generation_weighted_metrics.csv'))
fig, ax = plt.subplots(figsize=(W15, 2.8))
for fu in ['all', 'coal', 'gas', 'nuclear', 'wind', 'solar']:
    q = GWm[GWm.fuel == fu]; c = INK if fu == 'all' else FUEL_COLOR[fu]
    ax.plot(q.year, q.d_ua, color=c, marker='o', ms=3, label=('All fuels' if fu == 'all' else FUEL_LABEL[fu]) + ', generation-weighted')
    s2 = st[(st.fuel == fu) & (st.year >= 2000)]; ax.plot(s2.year, s2.d_ua, color=c, ls=':', lw=1)
ax.plot([], [], color='#555', ls=':', lw=1, label='Same group, capacity-weighted')
ax.set_ylabel('Mean distance to the nearest urban area (km)'); ax.legend(fontsize=6, loc='upper left', bbox_to_anchor=(1, 1))
fig.tight_layout(); save(fig, 'fig17_generation_weighted')

# ---------- Fig 18: PA co-location case map ----------
cc = pd.read_csv(os.path.join(OUT, 'c2_colocation_case_features.csv'))
pa = states[states.STUSPS.isin(['PA', 'NJ', 'NY', 'OH', 'WV', 'MD', 'DE'])]
fig, ax = plt.subplots(figsize=(W2, 4.0))
pa.plot(ax=ax, color='#f4f2ef', edgecolor='#b9b4ad', lw=0.5); ua_s.plot(ax=ax, color='#d8d2ca')
tl = gpd.read_file(os.path.join(PROC, 'transmission_lines.gpkg'), bbox=tuple(pa.total_bounds))
tl = tl[pd.to_numeric(tl.VOLTAGE, errors='coerce') >= 230]
tl.to_crs(5070).plot(ax=ax, color='#7d9bb5', lw=0.5, alpha=0.8)
dcp = dc[dc.lat.between(39.6, 42.3) & dc.lon.between(-81, -74.6)]; ax.scatter(dcp.geometry.x, dcp.geometry.y, s=6, color=ACCENT, zorder=4)
c1 = cc.drop_duplicates('eia_plant_code')
c1 = c1[c1.state == 'PA']
cg_ = gpd.GeoDataFrame(c1, geometry=gpd.points_from_xy(c1.lon, c1.lat), crs=4326).to_crs(5070)
ax.scatter(cg_.geometry.x, cg_.geometry.y, s=60, marker='*', color='#e0b020', edgecolor=INK, lw=0.6, zorder=5)
for r in cg_.itertuples():
    nm = r.plant_name_eia.replace('TalenEnergy ', '').replace('FirstEnergy ', '')
    off = (8, -14) if 'Homer' in nm else ((8, 10) if 'Bruce' in nm else ((8, -16) if 'Crane' in nm or 'Three Mile' in nm else (8, 8)))
    ax.annotate(nm, (r.geometry.x, r.geometry.y), xytext=off, textcoords='offset points', fontsize=7, ha='left', zorder=8,
                bbox=dict(facecolor='white', edgecolor='none', alpha=0.85, pad=1.0), arrowprops=dict(arrowstyle='-', color='#666', lw=0.5))
b = pa[pa.STUSPS == 'PA'].total_bounds; ax.set_xlim(b[0] - 3e4, b[2] + 3e4); ax.set_ylim(b[1] - 3e4, b[3] + 3e4); ax.set_axis_off()
ax.legend(handles=[Line2D([], [], color='#7d9bb5', label='Transmission ≥230 kV'), Line2D([], [], marker='o', ls='', color=ACCENT, label='Data centre'),
                   Line2D([], [], marker='*', ls='', color='#e0b020', markeredgecolor=INK, markersize=9, label='Co-location or restart site')], loc='upper center', bbox_to_anchor=(0.5, 0.99), ncol=3, fontsize=7, frameon=True, facecolor='white', framealpha=0.92, edgecolor='#cccccc')
save(fig, 'fig18_pa_cases')
print('figures written:', sorted(os.listdir(FIG)))

# ---------- Fig 19: fuel-mix vs within-fuel decomposition ----------
Dc = pd.read_csv(os.path.join(OUT, 'c1_decomposition.csv')); Cf = pd.read_csv(os.path.join(OUT, 'c1_counterfactual_series.csv'))
fig, axes = plt.subplots(1, 2, figsize=(W2, 2.9), gridspec_kw={'width_ratios': [1, 1.15]})
ax = axes[0]; c = Cf[Cf.metric == 'd_ua']
ax.plot(c.year, c.actual, color=INK, marker='o', ms=3, lw=1.6, label='Observed')
ax.plot(c.year, c.shares_fixed_1970, color=ACCENT, marker='s', ms=3, lw=1.3, label='Fuel shares fixed at 1970')
ax.plot(c.year, c.distances_fixed_1970, color=OCHRE, marker='^', ms=3, lw=1.3, label='Within-fuel distances fixed at 1970')
ax.axvline(1970, color='#bbb', lw=0.7, ls='--'); ax.set_ylabel('Capacity-weighted mean distance\nto the nearest urban area (km)'); ax.set_ylim(0, None)
ax.legend(fontsize=6.3, loc='lower left'); ax.set_title('a  Counterfactual series', loc='left')
ax = axes[1]; per = Dc[(Dc.metric == 'd_ua') & Dc.y0.isin([1970, 1990, 2010]) & ~((Dc.y0 == 1970) & (Dc.y1 == 2025))]
per = pd.concat([per, Dc[(Dc.metric == 'd_ua') & (Dc.y0 == 1970) & (Dc.y1 == 2025)]])
lab = [f'{a}–{b}' for a, b in zip(per.y0, per.y1)]; x = np.arange(len(per))
ax.bar(x - 0.18, per['mix'], 0.36, color=OCHRE, label='Fuel mix'); ax.bar(x + 0.18, per['within'], 0.36, color=ACCENT, label='Siting within fuels')
ax.plot(x, per['change'], 'D', color=INK, ms=5, label='Total change')
ax.axhline(0, color='#999', lw=0.7); ax.set_xticks(x); ax.set_xticklabels(lab); ax.set_ylabel('Change in distance (km)'); ax.legend(fontsize=6.3)
ax.set_title('b  Kitagawa decomposition', loc='left')
fig.tight_layout(); save(fig, 'fig19_decomposition')

# ---------- Fig 20 (paper Figure 9): today's urban areas against each year's own urban land ----------
Hh = pd.read_csv(os.path.join(OUT, 'c1_historical_geography.csv')); SY = pd.read_csv(os.path.join(OUT, 'c1_same_year_footprints.csv'))
GRP = [('all', INK, 'All'), ('all_ex_hydro', ACCENT, 'Excluding hydro'), ('fossil', OCHRE, 'Fossil')]
fig, axes = plt.subplots(1, 3, figsize=(W2, 2.9))
ax = axes[0]
for grp, cc, lb in GRP:
    q = SY[(SY.footprint == 'fixed 2020 urban areas (main series)') & (SY.group == grp)]; line50(ax, q.year, q.mean_km, cc, lb, ms=2.5, lw=1.3)
ax.set_title("a  To today's urban areas", loc='left', fontsize=8); ax.set_ylabel('Capacity-weighted mean distance (km)')
ax = axes[1]
for grp, cc, lb in GRP:
    q = SY[(SY.footprint == 'built-up footprint of the same year (HISDAC-US)') & (SY.group == grp)]; line50(ax, q.year, q.mean_km, cc, lb, ms=2.5, lw=1.3)
    q = q[q.year >= 2020]; ax.plot(q.year, q.mean_km, ls='', marker='o', ms=3.4, mfc='white', mec=cc, mew=0.9)      # measured against the 2015 land: urban growth after 2015 is not observed
q = SY[(SY.footprint.str.contains('wider definition')) & (SY.group == 'all')]
ax.plot(q.year, q.mean_km, lw=0.7, color=INK, alpha=0.45, label='All, wider rule for urban land')
q = SY[(SY.footprint == 'Census urbanized areas of the same census') & (SY.group == 'all')]
ax.plot(q.year, q.mean_km, ls='--', lw=1.0, color=INK, marker='s', ms=3, mfc='white', label='All, Census urbanized areas of that census')
ax.set_title("b  To each year's own urban land", loc='left', fontsize=8)
ax = axes[2]
for grp, cc, lb in GRP:
    q = Hh[Hh.group == grp]; line50(ax, q.year, q.d_dense_same_year, cc, lb, ms=2.5, lw=1.3)
ax.set_title('c  To dense counties, same year', loc='left', fontsize=8)
for ax in axes: ax.set_ylim(0, None)
_top = max(axes[0].get_ylim()[1], axes[1].get_ylim()[1]); axes[0].set_ylim(0, _top); axes[1].set_ylim(0, _top)          # panels a and b on one scale
h_, l_ = axes[1].get_legend_handles_labels(); fig.tight_layout(rect=(0, 0.13, 1, 1)); fig.legend(h_, l_, loc='lower center', ncol=3, fontsize=7, bbox_to_anchor=(0.5, 0.0))
save(fig, 'fig20_historical_geography')

# ---------- Fig 29 (paper Figure 11): electricity produced, and how far it must travel ----------
GS = pd.read_csv(os.path.join(OUT, 'c1_generation_weighted_series.csv')); GS = GS[GS.group == 'all']
SD = pd.read_csv(os.path.join(OUT, 'c1_supply_demand_distance.csv')); SD = SD[SD.partition == 'interconnection']
SR0 = pd.read_csv(os.path.join(OUT, 'c1_supply_demand_by_region.csv')); SR0 = SR0[SR0.partition == 'interconnection']
SR = SR0[SR0.weight.str.startswith('generation (state')]; SRr = SR0[SR0.weight.str.contains('EIA-923')]
WL = [('capacity', INK, '-', 'o', 'Capacity (MW)'), ('generation (state-fuel-year capacity factor)', CONTRAST, '-', 'o', 'Electricity produced, estimated'),
      ('generation (EIA-923 plant output)', OCHRE, '--', 's', 'Electricity produced, plant reports')]
fig, axes = plt.subplots(1, 3, figsize=(W2, 3.1))
for ax, D_, col, t, yl in [(axes[0], GS, 'd_ua', "a  Distance to today's urban areas", 'Mean distance to urban areas (km)'), (axes[1], SD, 'mean_km', 'b  Least distance from plant to demand', 'Least distance from output to demand (km)')]:
    for wn, c, ls, mk, lb in WL:
        q = D_[D_.weight == wn].sort_values('year')
        if wn.startswith('generation (state') and col == 'd_ua':      # 1950 from the national factors (state data start in 1960)
            q = pd.concat([D_[(D_.weight == 'generation (fuel-year capacity factor)') & (D_.year == 1950)], q])
        ax.plot(q.year, q[col], color=c, ls=ls, marker=mk, ms=2.8, lw=1.4, label=lb, mfc='white' if mk == 's' else c)
    ax.set_title(t, loc='left', fontsize=8); ax.set_ylabel(yl); ax.set_ylim(0, None)
HA = pd.read_csv(os.path.join(OUT, 'c1_haul_averaged_factors.csv')); HA = HA[HA.factors.str.contains('averaged')]
q = HA[HA.region == 'United States'].sort_values('year'); axes[1].plot(q.year, q.mean_km, color=CONTRAST, lw=0.8, ls=':')          # capacity factors averaged over five years
ax = axes[2]
for r_, c in [('Eastern', INK), ('Western', ACCENT), ('ERCOT', TEAL)]:
    q = SR[SR.region == r_].sort_values('year'); ax.plot(q.year, q.mean_km, color=c, marker='o', ms=2.8, lw=1.4, label=r_)
    q = SRr[SRr.region == r_].sort_values('year'); ax.plot(q.year, q.mean_km, color=c, ls='--', marker='s', ms=2.4, lw=1.0, mfc='white')          # plant reports, 2005-2025
    q = HA[HA.region == r_].sort_values('year'); ax.plot(q.year, q.mean_km, color=c, lw=0.8, ls=':')                                            # averaged capacity factors
ax.set_title('c  By interconnection (electricity produced)', loc='left', fontsize=8); ax.set_ylim(0, None); ax.set_ylabel('Least distance from output to demand (km)'); ax.legend(fontsize=6.5, loc='upper right', ncol=3, columnspacing=1.0, handlelength=1.4); ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
h_, l_ = axes[0].get_legend_handles_labels(); h_.append(Line2D([], [], color=CONTRAST, lw=0.8, ls=':')); l_.append('Estimated, capacity factors averaged over five years (b, c)')
fig.tight_layout(rect=(0, 0.11, 1, 1)); fig.legend(h_, l_, loc='lower center', ncol=2, fontsize=7, bbox_to_anchor=(0.5, 0.0))
save(fig, 'fig29_supply_demand_separation')

# ---------- Fig 30 (supplement): the same-year result under other definitions of urban land ----------
fig, axes = plt.subplots(1, 3, figsize=(W2, 3.5))
ax = axes[0]
for fp_, c, ls, lb in [('built-up footprint of the same year (HISDAC-US)', INK, '-', 'Same year (built share ≥0.6)'), ('built-up footprint of the same year, wider definition (HISDAC-US, T = 0.5)', CONTRAST, '-', 'Same year (built share ≥0.5)'),
                       ('centres of the built-up patches of the same year (HISDAC-US)', TEAL, '-', 'Same year, patch centres'), ('built-up footprint fixed at 2010 (HISDAC-US)', ACCENT, '--', 'Fixed 2010 urban land')]:
    q = SY[(SY.footprint == fp_) & (SY.group == 'all')]
    if len(q): ax.plot(q.year, q.mean_km, color=c, ls=ls, marker='o', ms=2.5, lw=1.3, label=lb)
ax.set_title('a  Built-up urban land (HISDAC-US)', loc='left', fontsize=8); ax.set_ylabel('Capacity-weighted mean distance (km)'); ax.legend(fontsize=6, loc='upper center', bbox_to_anchor=(0.5, -0.13), labelspacing=0.3); ax.set_ylim(0, None)
ax = axes[1]
for fp_, c, ls, lb in [('fixed 2020 urban areas (main series)', INK, '-', 'Edge of 2020 urban areas'), ('centres of the fixed 2020 urban areas', ACCENT, '-', 'Centres of 2020 urban areas'),
                       ('fixed 2020 urban areas of at least 1 million people', OCHRE, '-', 'Edge of urban areas ≥1 million')]:
    q = SY[(SY.footprint == fp_) & (SY.group == 'all')]
    if len(q): ax.plot(q.year, q.mean_km, color=c, ls=ls, marker='o', ms=2.5, lw=1.3, label=lb)
ax.set_title('b  Fixed 2020 references', loc='left', fontsize=8); ax.legend(fontsize=6, loc='upper center', bbox_to_anchor=(0.5, -0.13), labelspacing=0.3); ax.set_ylim(0, None)
ax = axes[2]; q = SY[(SY.footprint == 'built-up footprint of the same year (HISDAC-US)') & (SY.group == 'all')].drop_duplicates('footprint_year')
ax.bar(q.footprint_year, q.urban_area_km2 / 1000, width=7, color='#c9c2b8'); ax.set_ylabel('Urban land (thousand km²)'); ax.set_title('c  Built-up urban land by year', loc='left', fontsize=8)
ax2 = ax.twinx(); ax2.plot(q.footprint_year, q.urban_patches, color=ACCENT, marker='o', ms=2.5, lw=1.2); ax2.set_ylabel('Urban places (patches)', color=ACCENT); ax2.grid(False); ax2.spines['right'].set_visible(True)
fig.tight_layout(); save(fig, 'fig30_footprint_sensitivity')
print('fig19, fig20 written')
