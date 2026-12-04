"""08b_interactive_figures.py -- interactive figures for the repository front page, built from the processed data.

figures/interactive/capacity_added_sankey.html     : capacity added in each period by distance to the nearest urban area,
                                                     with a fuel selector (self-contained HTML; static preview .png)
figures/interactive/host_counties_map.html         : county generation / own demand (2020), electricity spending and
                                                     low-income energy burden (2022), with a layer selector (static preview .png)
The PNG previews are taken with Playwright and Chromium, or with an installed Chrome or Chromium when Playwright is absent.
Both pages are self-contained and work offline: the typeface and the base geography of the county map (assets/topojson/usa_110m.json, from
sane-topojson, MIT licence) are embedded in the page.
"""
import os, sys, json, base64, shutil, subprocess, tempfile, warnings
import numpy as np, pandas as pd, geopandas as gpd
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import plotly.graph_objects as go

INTER = os.path.join(FIG, 'interactive'); os.makedirs(INTER, exist_ok=True)
INK, GREY = '#222222', '#6b6b6b'

# ======================= 1. Sankey: capacity added by period and distance band =======================
g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & g.cap_mw.gt(0) & ~g.state.isin(['AK', 'HI', 'PR'])]
pmd = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))[['plant_id', 'd_ua_km']]
add = g[g.status_class.isin(['operable', 'retired']) & g.open_year.notna()].merge(pmd, on='plant_id')
PER = [(1950, 1969), (1970, 1989), (1990, 2009), (2010, 2025)]
BANDS = [0, 0.001, 10, 25, 50, 100, 1e4]
BLAB = ['Inside an urban area', '0–10 km', '10–25 km', '25–50 km', '50–100 km', 'Over 100 km']
BCOL = ['#5c0f2a', '#a83a5c', '#d9798f', '#f0b9a8', '#9ec3dc', '#2b6ca3']
add['period'] = pd.cut(add.open_year, [1949, 1969, 1989, 2009, 2025], labels=[f'{a}–{b}' for a, b in PER])
add['band'] = pd.cut(add.d_ua_km, BANDS, labels=BLAB, right=False)
FUELS_SEL = [('All fuels', None)] + [(FUEL_LABEL[f], f) for f in FUELS]
def rgba(h, a): h = h.lstrip('#'); return f'rgba({int(h[:2], 16)},{int(h[2:4], 16)},{int(h[4:], 16)},{a})'
traces = []
for k, (lab, f) in enumerate(FUELS_SEL):
    d = add if f is None else add[add.fuel == f]
    t = d.groupby(['period', 'band']).cap_mw.sum().div(1000).reset_index()
    tot = d.groupby('period').cap_mw.sum().div(1000)
    nodes = [f'{p}<br>{tot.get(p, 0):,.0f} GW' for p in t.period.cat.categories] + BLAB
    src = [list(t.period.cat.categories).index(p) for p in t.period]; dst = [4 + BLAB.index(b) for b in t.band]
    traces.append(go.Sankey(visible=(k == 0), arrangement='fixed', valueformat=',.1f', valuesuffix=' GW',
                            node=dict(label=nodes, pad=18, thickness=22, line=dict(width=0),
                                      color=['#6b6b6b'] * 4 + BCOL,
                                      x=[0.01] * 4 + [0.99] * 6, y=[0.1, 0.36, 0.62, 0.88] + [0.05, 0.22, 0.4, 0.58, 0.76, 0.93]),
                            link=dict(source=src, target=dst, value=t.cap_mw.round(2), color=[rgba(BCOL[BLAB.index(b)], 0.45) for b in t.band],
                                      hovertemplate='%{source.label} → %{target.label}: %{value}<extra></extra>')))
fig = go.Figure(traces)
fig.update_layout(title=dict(text='Generating capacity added in each period, by distance to the nearest urban area (contiguous US)', x=0.01, font=dict(size=17)),
                  font=dict(family="'Source Sans 3', Helvetica, Arial", size=13, color=INK), height=640, width=1100, margin=dict(l=30, r=30, t=90, b=60),
                  updatemenus=[dict(buttons=[dict(label=lab, method='update', args=[{'visible': [j == i for j in range(len(FUELS_SEL))]}])
                                             for i, (lab, _) in enumerate(FUELS_SEL)], x=0.01, xanchor='left', y=1.07, yanchor='top', showactive=True)],
                  annotations=[dict(text='Source: EIA-860 files of 1990–2025 (860A, 860B, 860, 860M retired list); Census 2020 urban areas ≥50,000.<br>Units retired before 1990 '
                                         'that appear in no surviving file are missing, so 1950–1969 is incomplete.', x=0, y=-0.09, xref='paper',
                                    yref='paper', showarrow=False, align='left', font=dict(size=11, color=GREY), xanchor='left')])
sankey = os.path.join(INTER, 'capacity_added_sankey.html'); fig.write_html(sankey, include_plotlyjs=True, full_html=True)

# ======================= 2. county map: generation / own demand and household energy costs =======================
co = gpd.read_file(os.path.join(PROC, 'counties_2020.gpkg')); co = co[~co.STUSPS.isin(['AK', 'HI', 'PR', 'CT'])][['fips', 'NAME', 'STUSPS', 'geometry']]
ct = gpd.read_file(os.path.join(PROC, 'ct_planning_regions_2023.gpkg')).rename(columns={'name': 'NAME'}).assign(STUSPS='CT').to_crs(co.crs)
co = pd.concat([co, ct[['fips', 'NAME', 'STUSPS', 'geometry']]], ignore_index=True)   # Connecticut as planning regions (05c)
co['geometry'] = co.geometry.simplify(2500); co = co.to_crs(4326)
gj = json.loads(co[['fips', 'geometry']].to_json(drop_id=True))
def rnd(c): return [rnd(v) for v in c] if isinstance(c[0], list) else [round(c[0], 3), round(c[1], 3)]
for ft in gj['features']: ft['geometry']['coordinates'] = rnd(ft['geometry']['coordinates'])
X = pd.read_csv(os.path.join(PROC, 'county_generation_vs_demand_2020.csv'), dtype={'fips': str}); X['fips'] = X.fips.str.zfill(5)
X = co[['fips', 'NAME', 'STUSPS']].merge(X, on='fips', how='left')
X['cls'] = pd.cut(X.ratio, [-np.inf, 0.1, 0.5, 2, 10, np.inf], labels=False)   # net consumers in the lowest class
CL = ['Under 0.1', '0.1–0.5', '0.5–2', '2–10', 'Over 10']; CC = ['#efe9e1', '#e3c9bf', '#d9798f', '#a83a5c', '#5c0f2a']
hover = ('<b>%{customdata[0]}, %{customdata[1]}</b><br>Net generation 2020: %{customdata[2]:,.2f} TWh<br>Own demand: %{customdata[3]:,.0f} GWh'
         '<br>Generation ÷ demand: %{customdata[4]:,.2f}<br>Electricity spending: US$%{customdata[5]:,.0f} per household'
         '<br>Energy burden, households ≤80% AMI: %{customdata[6]:.1f}%<extra></extra>')
cd = np.stack([X.NAME, X.STUSPS, X.gen_mwh / 1e6, X.demand_gwh, X.ratio, X.elec_per_hh, X.low_burden_pct], axis=-1)
def disc(colors):
    n = len(colors); out = []
    for i, c in enumerate(colors): out += [[i / n, c], [(i + 1) / n, c]]
    return out
L = [dict(name='Generation ÷ own demand, 2020', z=X.cls, cs=disc(CC), zmin=-0.5, zmax=4.5, tick=list(range(5)), lab=CL),
     dict(name='Electricity spending per household, 2022 (US$)', z=X.elec_per_hh, cs=[[0, '#fff5eb'], [0.5, '#fd8d3c'], [1, '#7f2704']], zmin=1200, zmax=2400, tick=None, lab=None),
     dict(name='Energy burden, households ≤80% AMI, 2022 (%)', z=X.low_burden_pct, cs=[[0, '#fff5eb'], [0.5, '#fd8d3c'], [1, '#7f2704']], zmin=4, zmax=14, tick=None, lab=None)]
tr = []
for k, l in enumerate(L):
    cb = dict(title=dict(text=['Ratio', 'US$', '%'][k], side='top'), len=0.6, thickness=14, x=0.9)
    if l['tick'] is not None: cb.update(tickvals=l['tick'], ticktext=l['lab'])
    tr.append(go.Choropleth(geojson=gj, featureidkey='properties.fips', locations=X.fips, z=l['z'], colorscale=l['cs'], zmin=l['zmin'], zmax=l['zmax'],
                            marker_line_width=0.15, marker_line_color='#ffffff', customdata=cd, hovertemplate=hover, colorbar=cb, visible=(k == 0)))
fig = go.Figure(tr)
fig.update_geos(scope='usa', projection_type='albers usa', showlakes=False, bgcolor='#ffffff', showland=False, showframe=False, showcoastlines=False, showsubunits=False)
fig.update_layout(title=dict(text='Counties that host US generation: net generation against own electricity demand, and household energy costs', x=0.01, font=dict(size=17)),
                  font=dict(family="'Source Sans 3', Helvetica, Arial", size=13, color=INK), height=640, width=1100, margin=dict(l=30, r=30, t=90, b=50),
                  updatemenus=[dict(buttons=[dict(label=l['name'], method='update', args=[{'visible': [j == i for j in range(len(L))]}]) for i, l in enumerate(L)],
                                    x=0.01, xanchor='left', y=1.07, yanchor='top')],
                  annotations=[dict(text='Sources: EIA-923 net generation (2020); county demand estimate (EIA SEDS, County Business Patterns); DOE LEAD 2022.',
                                    x=0, y=-0.05, xref='paper', yref='paper', showarrow=False, align='left', font=dict(size=11, color=GREY), xanchor='left')])
hosts = os.path.join(INTER, 'host_counties_map.html'); fig.write_html(hosts, include_plotlyjs=True, full_html=True)
# the base geography plotly would otherwise fetch from cdn.plot.ly is embedded, so the page also works offline
topo = open(os.path.join(ROOT, 'assets', 'topojson', 'usa_110m.json')).read()
h = open(hosts).read(); open(hosts, 'w').write(h.replace('<head>', '<head><script>window.PlotlyGeoAssets = {topojson: {"usa_110m": ' + topo + '}};</script>', 1))
# the typeface is embedded as well, so the pages look the same on a machine without Source Sans 3
face = base64.b64encode(open(os.path.join(ROOT, 'assets', 'fonts', 'source-sans-3-latin-400-normal.ttf'), 'rb').read()).decode()
face = "<style>@font-face{font-family:'Source Sans 3';src:url(data:font/ttf;base64," + face + ") format('truetype');}</style>"
for f in (sankey, hosts):
    h = open(f).read(); open(f, 'w').write(h.replace('<head>', '<head>' + face, 1))

# ---- static previews of the two interactive pages ----
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={'width': 1120, 'height': 660}, device_scale_factor=2)
        for f in (sankey, hosts):
            pg.goto('file://' + f); pg.wait_for_timeout(2500); pg.screenshot(path=f.replace('.html', '.png'), full_page=False)
        b.close()
except Exception as e:
    # without Playwright, an installed Chrome or Chromium takes the same pictures from the command line
    exe = next((c for c in ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', shutil.which('google-chrome'), shutil.which('chromium'),
                            shutil.which('chromium-browser')) if c and os.path.exists(c)), None)
    if exe is None: print('previews not written (no Playwright, Chrome or Chromium):', e)
    else:
        with tempfile.TemporaryDirectory() as prof:
            for f in (sankey, hosts):
                subprocess.run([exe, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--user-data-dir=' + prof, '--window-size=1120,660',
                                '--force-device-scale-factor=2', '--virtual-time-budget=6000', '--screenshot=' + f.replace('.html', '.png'), 'file://' + f],
                               check=False, capture_output=True, timeout=180)
print('written: figures/interactive/*.html and .png')
