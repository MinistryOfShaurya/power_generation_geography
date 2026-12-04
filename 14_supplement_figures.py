"""14_supplement_figures.py -- figures for the 13_extensions analyses (main paper) and the supplementary map atlas.
Main-paper additions : fig21 relative sprawl, fig22 CDF 1970 vs 2025 (capacity vs population, Sakai-style),
                       fig23 plants-vs-people split, fig24 pre-opening income of wind/solar hosts, fig25 within-UA data centres.
Supplement (figures/supp/): S01-S06 per-fuel decade small multiples; S07-S15 regional close-ups (1970 vs 2025 or 2025);
                       S16 distance-band maps; S17 2025 fleet by commissioning decade; S18 pre-opening income host map;
                       S19-S21 data-centre metro close-ups with >=230 kV substations; S22 county density change 1970-2020.
All maps: CONUS Albers Equal Area (EPSG:5070); fixed symbol scale (1,000 MW = 22 pt^2) across every panel of a figure."""
import os, sys, warnings
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import BoundaryNorm, ListedColormap
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from matplotlib import font_manager as _fm
for _f in __import__('glob').glob(os.path.join(FONTS, 'source-sans-3-latin-*.ttf')): _fm.fontManager.addfont(_f)

plt.rcParams.update({'font.family': ['Source Sans 3', 'DejaVu Sans'], 'font.size': 9.5, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.titleweight': 'bold', 'axes.titlesize': 9.5, 'axes.labelsize': 8.5, 'legend.frameon': False,
                     'figure.dpi': 100, 'savefig.dpi': 300, 'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': 0.6, 'axes.axisbelow': True})
MAROON = '#861F41'; INK = '#222222'; GREY = '#8a8a8a'
SUPP = os.path.join(FIG, 'supp'); os.makedirs(SUPP, exist_ok=True)
SRC = 'Sources: EIA-860 (2025, 2013–24, 860A/B); Census 2020 urban areas. EPSG:5070.'
def save(fig, name, d=FIG, dpi=300):
    fig.savefig(os.path.join(d, name + '.png'), bbox_inches='tight', dpi=dpi)
    if d == FIG: fig.savefig(os.path.join(d, name + '.pdf'), bbox_inches='tight')
    plt.close(fig)

states = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg')).to_crs(5070)
states = states[~states.STUSPS.isin(['AK', 'HI', 'PR'])]
ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')).to_crs(5070); ua = ua[ua.pop2020 >= 50000]
ua_s = ua.copy(); ua_s['geometry'] = ua_s.geometry.simplify(500)
g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & ~g.state.isin(['AK', 'HI', 'PR']) & g.cap_mw.gt(0)]
pm = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))
xy = gpd.GeoSeries(gpd.points_from_xy(pm.lon, pm.lat), crs=4326).to_crs(5070)
pm['x'] = xy.x.values; pm['y'] = xy.y.values
PXY = pm.set_index('plant_id')[['x', 'y', 'd_ua_km']]

def basemap(ax, ext=None, ua_on=True, lw=0.35):
    states.plot(ax=ax, color='#f4f2ef', edgecolor='#a9a39b', linewidth=lw, zorder=0)
    if ua_on: ua_s.plot(ax=ax, color='#d8d2ca', edgecolor='none', zorder=1)
    ax.set_axis_off()
    if ext is None: ax.set_xlim(-2.4e6, 2.27e6); ax.set_ylim(2.6e5, 3.2e6)
    else: ax.set_xlim(ext[0], ext[2]); ax.set_ylim(ext[1], ext[3])
def scalebar(ax, km, ext=None):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    xs = x0 + 0.05 * (x1 - x0); ys = y0 + 0.05 * (y1 - y0)
    ax.plot([xs, xs + km * 1000], [ys, ys], color=INK, lw=1.6, solid_capstyle='butt', zorder=9)
    ax.text(xs + km * 500, ys + 0.015 * (y1 - y0), f'{km} km', ha='center', fontsize=6.5, zorder=9)
def north(ax):
    ax.annotate('N', xy=(0.96, 0.93), xytext=(0.96, 0.83), xycoords='axes fraction', ha='center', fontsize=7,
                arrowprops=dict(arrowstyle='-|>', color=INK, lw=0.8), zorder=9)
def size(mw, k=45.0): return np.clip(mw, 0, None) / k
def plants_at(y, fuels=None):
    st = operating(g, y)
    if fuels is not None: st = st[st.fuel.isin(fuels)]
    a = st.groupby(['plant_id', 'fuel'], as_index=False).cap_mw.sum().rename(columns={'cap_mw': 'cap'})
    a = a.join(PXY, on='plant_id').dropna(subset=['x'])
    return a.sort_values('cap', ascending=False)
def draw_plants(ax, a, k=45.0, alpha=0.7, color=None):
    for fu in FUELS:
        s = a[a.fuel == fu]
        if len(s): ax.scatter(s.x, s.y, s=size(s.cap, k), c=color or FUEL_COLOR[fu], alpha=alpha, linewidths=0.2, edgecolors='white', zorder=3)
def fuel_legend(ax, fuels=FUELS, loc='lower right', k=45.0, sizes=(100, 1000, 3000), **kw):
    h = [Line2D([], [], marker='o', ls='', color=FUEL_COLOR[f], label=FUEL_LABEL[f], markersize=5) for f in fuels]
    h += [plt.scatter([], [], s=size(m, k), color='#999', alpha=0.6, label=f'{m:,} MW') for m in sizes]
    ax.legend(handles=h, loc=loc, fontsize=6, ncol=1, labelspacing=0.9, **kw)

res = pd.read_csv(os.path.join(OUT, 'c1_capacity_weighted_metrics.csv'))
# =====================================================================================================  MAIN FIGS
# ---- fig21 relative sprawl ----
R = pd.read_csv(os.path.join(OUT, 'c1_relative_sprawl.csv'))
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
ax = axes[0]
for grp, col, lab in [('all', INK, 'Capacity, all fuels'), ('all_ex_hydro', MAROON, 'Capacity excl. hydro')]:
    s = R[R.group == grp]; ax.plot(s.year, s.cap_d_ua, color=col, marker='o', ms=3, lw=1.5, label=lab)
s = R[R.group == 'all']; ax.plot(s.year, s.pop_d_ua, color='#2b7bba', marker='s', ms=3, lw=1.5, ls='--', label='Population (same census year; 2020 for 2025)')
ax.axvline(1970, color=GREY, lw=0.7, ls=':'); ax.set_ylabel('Mean distance to nearest 2020\nurban area ≥50k (km)'); ax.set_ylim(0, None)
ax.legend(loc='lower left', fontsize=6.5, labelspacing=0.35); ax.set_title('a  Capacity vs population', loc='left')
ax = axes[1]
for grp, col, lab in [('all', INK, 'All fuels'), ('all_ex_hydro', MAROON, 'Excl. hydro')]:
    s = R[(R.group == grp) & (R.year >= 1970)]; ax.plot(s.year, s.relative_sprawl_since_1970, color=col, marker='o', ms=3, lw=1.5, label=lab)
ax.axhline(0, color=GREY, lw=0.7); ax.set_ylabel('Relative generation sprawl since 1970 (km)\n= Δ capacity distance − Δ population distance')
ax.legend(loc='upper left', fontsize=6.8); ax.set_title('b  Relative generation sprawl', loc='left')
ax.text(0.98, 0.075, '2025 uses the 2020 population', transform=ax.transAxes, ha='right', va='bottom', fontsize=6.3, color='#555')
fig.tight_layout(); save(fig, 'fig21_relative_sprawl')

# ---- fig22 CDF capacity vs population, 1970 vs 2025 ----
cp = pd.read_csv(os.path.join(PROC, 'county_pop_1950_2020.csv'), dtype={'fips': str})
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
cen['fips'] = cen.STATEFP + cen.COUNTYFP
cp = cp.merge(cen[['fips', 'LATITUDE', 'LONGITUDE']], on='fips').query("state_fips not in [2, 15, 72]")
cpg = gpd.GeoDataFrame(cp, geometry=gpd.points_from_xy(cp.LONGITUDE, cp.LATITUDE), crs=4326).to_crs(5070)
j = gpd.sjoin_nearest(cpg[['fips', 'geometry']], ua_s[['UACE', 'geometry']], distance_col='dkm').drop_duplicates('fips')
cp['d_ua_km'] = cp.fips.map(j.set_index('fips').dkm / 1000)
def wcdf(x, w):
    # counties with no population in a census year (not yet created) carry zero weight, as in the main analysis
    x = np.asarray(x, float); w = np.nan_to_num(np.asarray(w, float)); m = np.isfinite(x)
    o = np.argsort(x[m]); c = np.cumsum(w[m][o]) / w[m].sum()
    assert abs(c[-1] - 1) < 1e-9; return x[m][o], c
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
for ax, ex, ttl in [(axes[0], False, 'a  All capacity'), (axes[1], True, 'b  Excluding hydro')]:
    for y, ls in [(1970, '--'), (2025, '-')]:
        a = plants_at(y); a = a[a.fuel != 'hydro'] if ex else a
        xx, cc = wcdf(a.d_ua_km.values, a.cap.values); ax.plot(xx, cc, color=MAROON, ls=ls, lw=1.5, label=f'Capacity {y}')
        py = min(y, 2020); xx, cc = wcdf(cp.d_ua_km.values, cp[f'pop{py}'].values)
        ax.plot(xx, cc, color='#2b7bba', ls=ls, lw=1.2, label=f'Population {py}')
    ax.set_xscale('symlog', linthresh=1); ax.set_xlim(0, 400); ax.set_xticks([0, 1, 5, 10, 25, 50, 100, 200, 400]); ax.set_xticklabels(['0', '1', '5', '10', '25', '50', '100', '200', '400'])
    ax.set_xlabel('Distance to nearest urban area ≥50k (km)'); ax.set_title(ttl, loc='left')
axes[0].set_ylabel('Cumulative share'); axes[0].legend(fontsize=6.8, loc='lower right')
fig.text(0.01, -0.03, 'The 1970 population lay slightly farther from urban areas than the 2020 population. Population at county population-weighted centroids (CenPop 2020); counties\n'
         'inside an urban area have distance 0; the six counties created after 1970 carry no 1970 population.', fontsize=6, color='#555')
fig.tight_layout(); save(fig, 'fig22_cdf_capacity_population')

# ---- fig23 plants vs people (Shapley) ----
P = pd.read_csv(os.path.join(OUT, 'c1_plants_vs_people.csv'))
P = P[P.group.isin(['all', 'all_ex_hydro'])]
fig, ax = plt.subplots(figsize=(7.2, 2.9))
lab = [f"{r.group.replace('all_ex_hydro', 'excl. hydro').replace('all', 'all fuels')}\n{r.y0}–{r.y1}" for r in P.itertuples()]
xx = np.arange(len(P));
ax.bar(xx - 0.2, P.plant_relocation * 100, 0.4, color=MAROON, label='Plant relocation / new siting (population held at start year)')
ax.bar(xx + 0.2, P.population_redistribution * 100, 0.4, color='#2b7bba', label='Population redistribution (fleet held at start year)')
ax.scatter(xx, P.change * 100, color=INK, zorder=5, s=14, label='Total change')
ax.axhline(0, color=GREY, lw=0.7); ax.set_xticks(xx); ax.set_xticklabels(lab, fontsize=6.5)
ax.set_ylabel('Change in share of US population\nwithin 50 km of average MW (pp)'); ax.legend(fontsize=6.5, loc='lower left')
fig.tight_layout(); save(fig, 'fig23_plants_vs_people')

# ---- fig24 pre-opening income ----
I = pd.read_csv(os.path.join(OUT, 'c3_preopening_income.csv')); Ev = pd.read_csv(os.path.join(OUT, 'c3_preopening_income_county_events.csv'))
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
per = ['1990–2000', '2001–2010', '2011–2020', '2021–2025']
LAB24 = {'wind': 'Wind', 'solar': 'Solar', 'gas': 'Gas (all, incl. peakers)'}   # 13_extensions groups peakers with gas
for k, (fu, col) in enumerate([('wind', FUEL_COLOR['wind']), ('solar', FUEL_COLOR['solar']), ('gas', FUEL_COLOR['gas'])]):
    s = I[(I.fuel == fu) & (I.n_plants >= 15)].set_index('period').reindex(per)
    xx = np.arange(4) + (k - 1) * 0.22
    axes[0].errorbar(xx, s.mean_income_ratio, yerr=[s.mean_income_ratio - s.lo, s.hi - s.mean_income_ratio], fmt='o', color=col, ms=4, capsize=2, lw=1, label=LAB24[fu])
    axes[1].errorbar(xx, s.mean_poverty_diff_pp, yerr=[s.mean_poverty_diff_pp - s.pov_lo, s.pov_hi - s.mean_poverty_diff_pp], fmt='o', color=col, ms=4, capsize=2, lw=1, label=LAB24[fu])
    e = Ev[(Ev.fuel == fu) & (Ev.n_counties >= 15)].set_index('period').reindex(per)      # the first plant of the technology in each county
    axes[0].plot(xx + 0.07, e.mean_income_ratio, ls='', marker='D', ms=3.5, mfc='white', mec=col, mew=0.9)
    axes[1].plot(xx + 0.07, e.mean_poverty_diff_pp, ls='', marker='D', ms=3.5, mfc='white', mec=col, mew=0.9)
axes[0].plot([], [], ls='', marker='D', ms=3.5, mfc='white', mec='#555', mew=0.9, label='First plant of the technology in the county')
for ax in axes: ax.set_xticks(range(4)); ax.set_xticklabels(per, fontsize=7); ax.set_xlabel('Commissioning period')
axes[0].axhline(1, color=GREY, lw=0.7); axes[0].set_ylabel('Host-county median income ÷ mean of\nsame-status counties 50–150 km away')
axes[0].set_title('a  Income ratio before opening', loc='left')
axes[1].axhline(0, color=GREY, lw=0.7); axes[1].set_ylabel('Host minus ring poverty rate (pp)'); axes[1].set_title('b  Poverty gap before opening', loc='left')
fig.text(0.01, -0.04, 'SAIPE income of the latest year before the plant’s first unit opened (the year before from 1998; sites with a unit before 1990 excluded); ring = counties 50–150 km from the plant\n'
         'with the same metro/non-metro RUCC class. Bars: 95% intervals, counties resampled. Periods with fewer than 15 plants or counties omitted.', fontsize=6, color='#555', wrap=True)
h_, l_ = axes[0].get_legend_handles_labels(); fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.legend(h_, l_, loc='lower center', ncol=4, fontsize=7, bbox_to_anchor=(0.5, 0.0)); save(fig, 'fig24_preopening_income')

# ---- fig25 within-UA data centres ----
U = pd.read_csv(os.path.join(OUT, 'c2_within_ua.csv')).sort_values('diff')
fig, ax = plt.subplots(figsize=(7.2, 6.4))
yy = np.arange(len(U))
ax.hlines(yy, U.dc_median, U.res_median, color='#bbbbbb', lw=1)
ax.scatter(U.res_median, yy, color='#2b7bba', s=14, label='Residents (tract population-weighted median)', zorder=3)
ax.scatter(U.dc_median, yy, color=MAROON, s=14, label='Data centres (median)', zorder=3)
ax.set_yticks(yy); ax.set_yticklabels([f'{n.split(",")[0].replace("--", "–")} ({k})' for n, k in zip(U.name, U.n_dc)], fontsize=5.6)
ax.set_xlabel('Distance to nearest ≥230 kV substation (km)'); ax.grid(axis='y', lw=0.3)
ax.legend(fontsize=8, loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False); ax.set_ylim(-0.8, len(U) - 0.2)
fig.tight_layout(); save(fig, 'fig25_within_ua_datacentres')
print('main figs done')

# =====================================================================================================  SUPPLEMENT
SUPP_CAP = []
def cap(name, text): SUPP_CAP.append(dict(file=name + '.png', cap=text))
# ---- S01-S06 per-fuel decade small multiples ----
yrs = [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020, 2025]
for i, fu in enumerate(['coal', 'gas', 'nuclear', 'hydro', 'wind', 'solar']):
    fig, axes = plt.subplots(3, 3, figsize=(7.2, 5.4)); axes = axes.ravel()
    for ax, y in zip(axes, yrs):
        basemap(ax, lw=0.25); a = plants_at(y, [fu])
        if len(a): ax.scatter(a.x, a.y, s=size(a.cap), c=FUEL_COLOR[fu], alpha=0.7, linewidths=0.2, edgecolors='white', zorder=3)
        r = res[(res.kind == 'stock') & (res.fuel == fu) & (res.year == y)]
        t = f'{a.cap.sum() / 1000:,.1f} GW' + (f' · {r.d_ua.iloc[0]:.0f} km' if len(r) and a.cap.sum() > 500 else '')
        ax.set_title(str(y), loc='left', fontsize=8.5); ax.text(0.99, 1.02, t, transform=ax.transAxes, ha='right', va='bottom', fontsize=6, color='#444')
    hs = [plt.scatter([], [], s=size(m), color=FUEL_COLOR[fu], alpha=0.6, label=f'{m:,} MW') for m in (100, 1000, 3000)]
    fig.legend(handles=hs, loc='lower center', ncol=3, fontsize=6.5, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.03, 1, 1)); n = f'S{i + 1:02d}_decades_{fu}'; save(fig, n, SUPP, 220)
    cap(n, f'{FUEL_LABEL[fu]}: operating capacity in each benchmark year, 1950–2025. Circles sized by plant capacity of that fuel (same scale in every panel and in every supplementary national map). Grey: 2020 urban areas ≥50k. Panel labels give operating GW and capacity-weighted mean distance to the nearest urban area (shown when ≥0.5 GW).')

# ---- S07-S15 regional close-ups ----
def ll_ext(w, s, e, n):
    b = gpd.GeoSeries(gpd.points_from_xy([w, e, w, e], [s, s, n, n]), crs=4326).to_crs(5070)
    return (b.x.min(), b.y.min(), b.x.max(), b.y.max())
REG = [('NE_corridor', 'Northeast corridor (Boston–Washington)', (-78.5, 37.8, -69.8, 43.2), 50, None, 'Older urban coal/oil/gas plants inside the corridor retire; new gas and offshore-wind projects sit at its edges.'),
       ('Chicago_OhioValley', 'Chicago and the Ohio Valley coal belt', (-91.5, 36.8, -79.5, 43.0), 100, None, 'The 1970 coal fleet clusters on rivers and near Chicago, Cincinnati, Pittsburgh; by 2025 much of the urban coal has closed while gas and wind fill in.'),
       ('Texas', 'Texas', (-106.7, 25.8, -93.5, 36.6), 100, None, 'Gas plants near Houston and Dallas; West Texas and Panhandle wind, and solar in the Permian and around San Antonio, add capacity far from cities.'),
       ('California', 'California', (-124.5, 32.4, -114.0, 42.0), 100, None, 'Coastal gas and oil plants near Los Angeles and the Bay Area retire; utility solar fills the Central Valley and Mojave.'),
       ('Plains_wind', 'Great Plains wind belt (Kansas–Dakotas)', (-104.5, 36.5, -94.0, 49.0), 100, ['wind', 'coal', 'gas', 'gas_peaker'], 'Wind capacity sits tens to hundreds of kilometres from urban areas.'),
       ('Southeast_solar', 'Southeast (Georgia–Carolinas–Florida)', (-87.8, 25.0, -75.3, 36.7), 100, None, 'Nuclear and coal on rivers and coasts; solar since 2015 mostly in rural counties.'),
       ('Pennsylvania', 'Pennsylvania and the co-location cases', (-80.7, 39.6, -74.6, 42.3), 50, None, 'Coal-to-gas switching along the Monongahela and Susquehanna; nuclear sites now proposed for data-centre co-location.')]
for i, (key, title, bb, km, fuels, note) in enumerate(REG):
    ext = ll_ext(*bb); kk = 15.0
    asp = (ext[3] - ext[1]) / (ext[2] - ext[0]); fig, axes = plt.subplots(1, 2, figsize=(7.6, min(3.0 * asp + 0.7, 8.5)))
    for ax, y in zip(axes, [1970, 2025]):
        basemap(ax, ext, lw=0.5); a = plants_at(y, fuels)
        a = a[(a.x > ext[0]) & (a.x < ext[2]) & (a.y > ext[1]) & (a.y < ext[3])]
        draw_plants(ax, a, k=kk); ax.set_title(f'{y}   ({a.cap.sum() / 1000:,.0f} GW in frame)', loc='left', fontsize=8.5)
        scalebar(ax, km); north(ax)
        for r in ua[ua.pop2020 > 400000].itertuples():
            c = r.geometry.representative_point()
            if ext[0] < c.x < ext[2] and ext[1] < c.y < ext[3]: ax.text(c.x, c.y, r.NAME.split('--')[0].split(',')[0], fontsize=5, color='#555', ha='center', zorder=6)
    fl = fuels or [f for f in FUELS if f in set(plants_at(2025).fuel)]
    fuel_legend(axes[1], fl, loc='center left', k=kk, sizes=(50, 500, 2000), bbox_to_anchor=(1.0, 0.5))
    fig.tight_layout(); n = f'S{7 + i:02d}_closeup_{key}'; save(fig, n, SUPP, 220)
    cap(n, f'{title}: operating capacity by fuel in 1970 and 2025. {note} Symbol scale is larger than in national maps (1,000 MW = 67 pt²) and identical in both panels. Grey: 2020 urban areas ≥50k; labels: urban areas >400k.')

# ---- S14 distance-band maps ----
bands = [0, 0.001, 10, 25, 50, 100, 1e4]; blab = ['inside UA', '0–10 km', '10–25', '25–50', '50–100', '>100 km']
bcol = ['#5c0f2a', '#a83a5c', '#d9798f', '#f0b9a8', '#9ec3dc', '#2b6ca3']
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3))
for ax, y in zip(axes, [1970, 2025]):
    basemap(ax, lw=0.25); a = plants_at(y); a = a[a.fuel != 'hydro'].groupby('plant_id', as_index=False).agg(cap=('cap', 'sum'), x=('x', 'first'), y=('y', 'first'), d=('d_ua_km', 'first'))
    b = np.digitize(a.d, bands[1:-1], right=False)
    for k in range(6):
        s = a[b == k]; ax.scatter(s.x, s.y, s=size(s.cap), c=bcol[k], alpha=0.75, linewidths=0.2, edgecolors='white', zorder=3)
    sh = [a.cap[b == k].sum() / a.cap.sum() for k in range(6)]
    ax.set_title(str(y), loc='left', fontsize=10, fontweight='bold')
    ax.text(0.5, -0.03, 'Share of capacity: ' + ', '.join(f'{l} {v:.0%}' for l, v in zip(['inside', '0–10 km', '10–25'], sh[:3])) + '\n' + ', '.join(f'{l} {v:.0%}' for l, v in zip(['25–50', '50–100', '>100 km'], sh[3:])), transform=ax.transAxes, ha='center', va='top', fontsize=7, color='#333', linespacing=1.15)
fig.tight_layout(rect=(0, 0.2, 1, 1))
fig.legend(handles=[Line2D([], [], marker='o', ls='', color=c, label=l, markersize=6) for c, l in zip(bcol, ['inside urban area', '0–10 km', '10–25 km', '25–50 km', '50–100 km', '>100 km'])],
           loc='lower center', ncol=6, fontsize=8, title='Distance from plant to nearest 2020 urban area (≥50,000 people)', title_fontsize=8, bbox_to_anchor=(0.5, -0.03))
save(fig, 'S14_distance_bands', SUPP, 220)
cap('S14_distance_bands', 'Plants excluding hydro coloured by distance band to the nearest 2020 urban area (≥50k). Shares of capacity by band are given under each map. The share inside or within 10 km of an urban area falls between 1970 and 2025, and the share beyond 50 km rises.')

# ---- S15 2025 fleet by commissioning decade ----
st = operating(g, 2025).copy(); st['dec'] = (st.open_year // 10 * 10).clip(1940, 2020)
a = st.groupby('plant_id').apply(lambda d: pd.Series({'cap': d.cap_mw.sum(), 'dec': np.average(d.dec, weights=d.cap_mw)})).reset_index().join(PXY, on='plant_id').dropna(subset=['x'])
cm = plt.get_cmap('viridis_r', 9)
fig, ax = plt.subplots(figsize=(7.2, 4.4)); basemap(ax)
sc = ax.scatter(a.x, a.y, s=size(a.cap), c=a.dec, cmap=cm, vmin=1935, vmax=2025, alpha=0.75, linewidths=0.2, edgecolors='white', zorder=3)
cb = fig.colorbar(sc, ax=ax, shrink=0.55, pad=0.01); cb.set_label('Capacity-weighted commissioning decade', fontsize=7); cb.ax.tick_params(labelsize=6)
scalebar(ax, 500); ax.set_title('Operating fleet 2025 by commissioning decade', loc='left')
fig.tight_layout(); save(fig, 'S15_fleet2025_by_vintage', SUPP, 220)
cap('S15_fleet2025_by_vintage', 'Plants operating in 2025 coloured by capacity-weighted commissioning decade. Older capacity (purple) sits in and near the older industrial cities; post-2010 capacity (yellow) is spread across the Plains, Texas, the Southwest and the rural Southeast.')

# ---- S16 pre-opening income host map ----
H = pd.read_csv(os.path.join(PROC, 'preopening_income_plants.csv')).join(PXY, on='plant_id').dropna(subset=['x', 'mhi_ratio'])
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))
norm = BoundaryNorm([0, 0.8, 0.9, 0.97, 1.03, 1.1, 1.25, 5], 7); cmap = ListedColormap(['#7a0d2e', '#c0475f', '#eba3a6', '#efefef', '#a6c8e0', '#4b8fc4', '#1d4f80'])
for ax, fu in zip(axes, ['wind', 'solar']):
    basemap(ax, ua_on=False, lw=0.25); s = H[H.fuel == fu]
    sc = ax.scatter(s.x, s.y, s=np.clip(s.cap, 5, 600) / 12, c=s.mhi_ratio, cmap=cmap, norm=norm, linewidths=0.15, edgecolors='#555', zorder=3)
    ax.set_title(f'{FUEL_LABEL[fu]} plants (n={len(s):,})', loc='left', fontsize=9)
cb = fig.colorbar(sc, ax=axes, shrink=0.6, pad=0.01, ticks=[0.8, 0.9, 0.97, 1.03, 1.1, 1.25]); cb.ax.tick_params(labelsize=6); cb.set_label('Host ÷ nearby same-status counties\n(median income, year before opening)', fontsize=7)
save(fig, 'S16_preopening_income_map', SUPP, 220)
cap('S16_preopening_income_map', 'Wind and solar plants coloured by the ratio of host-county median household income to the mean of counties 50–150 km away with the same metropolitan or non-metropolitan status, in the SAIPE year before the plant’s first unit opened; sites with a unit before 1990 are excluded. Red: host poorer than comparable surroundings.')

# ---- S17-S19 data-centre metro close-ups ----
dc = pd.read_csv(os.path.join(OUT, 'c2_datacenter_features.csv'))
dcg = gpd.GeoDataFrame(dc, geometry=gpd.points_from_xy(dc.lon, dc.lat), crs=4326).to_crs(5070)
ss = gpd.read_file(os.path.join(PROC, 'substations_hv.gpkg')).to_crs(5070)
tr = pd.read_csv(os.path.join(PROC, 'tract_acs2023.csv'), usecols=['geoid', 'pop_total', 'intpt_lat', 'intpt_lon'], dtype={'geoid': str})
trg = gpd.GeoDataFrame(tr, geometry=gpd.points_from_xy(tr.intpt_lon, tr.intpt_lat), crs=4326).to_crs(5070)
TLCRS = gpd.read_file(os.path.join(PROC, 'transmission_lines.gpkg'), rows=1).crs
for i, (key, title, bb, km) in enumerate([('NorthernVirginia', 'Northern Virginia (Loudoun–Prince William)', (-78.0, 38.55, -76.85, 39.25), 10),
                                           ('Phoenix', 'Phoenix', (-112.6, 33.15, -111.55, 33.75), 10), ('Dallas', 'Dallas–Fort Worth', (-97.6, 32.5, -96.4, 33.2), 10)]):
    ext = ll_ext(*bb)
    from shapely.geometry import box
    bx = box(*ext)
    tl = gpd.read_file(os.path.join(PROC, 'transmission_lines.gpkg'), bbox=tuple(gpd.GeoSeries([bx], crs=5070).to_crs(TLCRS).total_bounds)).to_crs(5070)
    fig, ax = plt.subplots(figsize=(7.2, 7.2 * (ext[3] - ext[1]) / (ext[2] - ext[0]) + 0.4))
    basemap(ax, ext, lw=0.6)
    t = trg.cx[ext[0]:ext[2], ext[1]:ext[3]]
    ax.scatter(t.geometry.x, t.geometry.y, s=t.pop_total / 300, c='#7aa3c8', alpha=0.45, lw=0, zorder=2)
    hv = tl[tl.VOLTAGE >= 230] if 'VOLTAGE' in tl else tl
    hv.plot(ax=ax, color='#e08214', lw=np.where(hv.VOLTAGE >= 345, 1.2, 0.7), zorder=3)
    s = ss.cx[ext[0]:ext[2], ext[1]:ext[3]]
    ax.scatter(s.geometry.x, s.geometry.y, marker='s', s=np.where(s.ge345kv, 22, 12), facecolor='white', edgecolor='#b35806', lw=1, zorder=4)
    a = plants_at(2025); a = a[(a.x > ext[0]) & (a.x < ext[2]) & (a.y > ext[1]) & (a.y < ext[3])]
    draw_plants(ax, a, k=8.0, alpha=0.8)
    d = dcg.cx[ext[0]:ext[2], ext[1]:ext[3]]
    ax.scatter(d.geometry.x, d.geometry.y, marker='D', s=14, c=MAROON, edgecolor='white', lw=0.4, zorder=6)
    scalebar(ax, km); north(ax)
    h = [Line2D([], [], marker='D', ls='', color=MAROON, label=f'Data centre (n={len(d)})', markersize=5),
         Line2D([], [], marker='s', ls='', mfc='white', mec='#b35806', label='Substation ≥230 kV (large: ≥345)', markersize=5),
         Line2D([], [], color='#e08214', label='Transmission ≥230 kV'), Line2D([], [], marker='o', ls='', color='#9ab7d3', label='Census tract population', markersize=5),
         Line2D([], [], marker='o', ls='', color=FUEL_COLOR['gas'], label='Generating plant (by fuel colour)', markersize=5)]
    ax.legend(handles=h, loc='upper center', bbox_to_anchor=(0.5, -0.01), ncol=3, fontsize=6.5, frameon=False)
    med_dc = d.d_sub230.median()
    fig.tight_layout(); n = f'S{17 + i:02d}_dc_{key}'; save(fig, n, SUPP, 220)
    cap(n, f'{title}. Data centres (merged OSM/Wikidata + PNNL IM3 atlas), ≥230 kV substations and lines (HIFLD-derived), 2025 generating plants and 2020 tract population (circles at tract internal points). The map shows the pattern summarised in the main text: data centres cluster on the high-voltage grid inside the metropolitan area rather than at power plants.')

# ---- S20 county density change ----
cnt = gpd.read_file(os.path.join(PROC, 'counties_2020.gpkg')).to_crs(5070)
fcol = [c for c in cnt.columns if c.lower() in ('geoid', 'fips')][0]
cnt = cnt.merge(cp[['fips', 'pop1970', 'pop2020']], left_on=fcol, right_on='fips', how='inner')
cnt['geometry'] = cnt.geometry.simplify(1500)
cnt['chg'] = np.log(cnt.pop2020.clip(lower=1) / cnt.pop1970.clip(lower=1))
fig, ax = plt.subplots(figsize=(7.2, 4.4))
cn = BoundaryNorm([-5, -0.4, -0.15, 0, 0.15, 0.4, 0.8, 5], 7); cmp = ListedColormap(['#7a3b00', '#c47a2c', '#ecc58b', '#d4e6d0', '#8cc38a', '#3d8f4e', '#0b5226'])
cnt.plot(ax=ax, column='chg', cmap=cmp, norm=cn, lw=0, zorder=0); states.boundary.plot(ax=ax, color='white', lw=0.4, zorder=1)
a = plants_at(2025); a = a[(a.fuel != 'hydro') & (a.cap >= 100)]
ax.scatter(a.x, a.y, s=size(a.cap), facecolor='none', edgecolor='#222', lw=0.3, zorder=3)
ax.set_axis_off(); ax.set_xlim(-2.4e6, 2.27e6); ax.set_ylim(2.6e5, 3.2e6)
cb = fig.colorbar(plt.cm.ScalarMappable(norm=cn, cmap=cmp), ax=ax, shrink=0.55, pad=0.01, ticks=[-0.4, -0.15, 0, 0.15, 0.4, 0.8]); cb.set_label('log(pop 2020 / pop 1970)', fontsize=7); cb.ax.tick_params(labelsize=6)
fig.tight_layout(); save(fig, 'S20_county_pop_change', SUPP, 220)
cap('S20_county_pop_change', 'County population change 1970–2020 (harmonised 1950–2020 county panel) with 2025 plants ≥100 MW excluding hydro (open circles). Population grew in the Sun Belt metros and suburbs and fell across the rural Plains and Appalachia, where much new wind and the remaining coal capacity sit. This is the population-redistribution term in Figure 23.')

import json; json.dump(SUPP_CAP, open(os.path.join(SUPP, 'captions.json'), 'w'), indent=1)
print('supp figs', len(SUPP_CAP))
