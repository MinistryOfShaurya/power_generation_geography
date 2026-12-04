"""05c_host_counties.py -- how concentrated generation is, and what households in the counties that host it pay.

1. Concentration, 1970-2025: each county's share of US operating capacity divided by its share of US electricity
   demand (05a). Share of US capacity and population in counties above 2x and 10x; the fewest counties that hold half
   of US capacity.
2. Household energy costs: county net generation (EIA-923, signed, plants placed in counties by coordinates) divided by
   the county's own estimated demand, against household income, electricity spending and energy burden from the DOE LEAD
   2022 county files (all households, and households at or below 80% of area median income). Counties are compared with
   counties in the same state and with the same metro / non-metro status (RUCC 2023), household-weighted, standard
   errors clustered by state, with seven alternative specifications, export-ratio bins and the exporter's main fuel.
The LEAD files are downloaded from OEDI into data_raw/lead/ if missing (about 50 state zip files).
Connecticut enters as its nine planning regions (the units of LEAD 2022 and RUCC 2023); the 2023 county boundary file is
downloaded into data_raw/socio/tiger/ if missing.
"""
import os, sys, io, zipfile, glob
import numpy as np, pandas as pd, geopandas as gpd
import statsmodels.formula.api as smf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

LEAD = os.path.join(RAW, 'lead'); os.makedirs(LEAD, exist_ok=True)
STATES = ['AL', 'AR', 'AZ', 'CA', 'CO', 'CT', 'DC', 'DE', 'FL', 'GA', 'IA', 'ID', 'IL', 'IN', 'KS', 'KY', 'LA', 'MA', 'MD', 'ME', 'MI', 'MN',
          'MO', 'MS', 'MT', 'NC', 'ND', 'NE', 'NH', 'NJ', 'NM', 'NV', 'NY', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT', 'VA',
          'VT', 'WA', 'WI', 'WV', 'WY']
for s in STATES:
    out = os.path.join(LEAD, f'{s} AMI Counties 2022.csv')
    if os.path.exists(out): continue
    import requests
    url = f'https://data.openei.org/files/6219/{s}-2022-LEAD-data.zip'
    print('downloading', url, flush=True)
    r = requests.get(url, timeout=600); r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        name = [n for n in z.namelist() if n.endswith('AMI Counties 2022.csv')]
        if not name: sys.exit(f'{url} has no county AMI file; place "{s} AMI Counties 2022.csv" in {LEAD} by hand')
        name = name[0]
        open(out, 'wb').write(z.read(name))

# ---- LEAD 2022 by county ----
V = ['UNITS', 'HINCP*UNITS', 'ELEP*UNITS', 'GASP*UNITS', 'FULP*UNITS', 'ELEP UNITS']
parts = []
for f in sorted(glob.glob(os.path.join(LEAD, '* AMI Counties 2022.csv'))):
    d = pd.read_csv(f, usecols=['FIP', 'AMI150'] + V, dtype={'FIP': str})
    for c in V: d[c] = pd.to_numeric(d[c], errors='coerce').clip(lower=0).fillna(0)
    a = d.groupby('FIP')[V].sum(); l = d[d.AMI150.isin(['0-30%', '30-60%', '60-80%'])].groupby('FIP')[V].sum().add_prefix('low_')
    parts.append(a.join(l))
L = pd.concat(parts); L.index = L.index.str.zfill(5); L.index.name = 'fips'
L['burden_pct'] = 100 * (L['ELEP*UNITS'] + L['GASP*UNITS'] + L['FULP*UNITS']) / L['HINCP*UNITS']
L['elec_per_hh'] = L['ELEP*UNITS'] / L['ELEP UNITS']; L['income_per_hh'] = L['HINCP*UNITS'] / L['UNITS']
L['low_burden_pct'] = 100 * (L['low_ELEP*UNITS'] + L['low_GASP*UNITS'] + L['low_FULP*UNITS']) / L['low_HINCP*UNITS']
L['households'] = L['UNITS']
L = L[['households', 'income_per_hh', 'elec_per_hh', 'burden_pct', 'low_burden_pct']].reset_index()
L.to_csv(os.path.join(PROC, 'county_lead_2022.csv'), index=False)

D = pd.read_parquet(os.path.join(PROC, 'county_demand_1960_2024.parquet'))
co = gpd.read_file(os.path.join(PROC, 'counties_2020.gpkg'))[['fips', 'geometry']]
g = pd.read_parquet(os.path.join(PROC, 'generators.parquet')); g = g[g.lat.notna() & g.cap_mw.gt(0)]
loc = g.groupby('plant_id').agg(lat=('lat', 'first'), lon=('lon', 'first')).reset_index()
pc = gpd.sjoin(gpd.GeoDataFrame(loc, geometry=gpd.points_from_xy(loc.lon, loc.lat), crs=4326).to_crs(co.crs), co, predicate='within')[['plant_id', 'fips']]

# ---- 1. concentration of capacity, 1970-2025 ----
gc = g[~g.state.isin(['AK', 'HI'])]
rows = []
for y in [1970, 1980, 1990, 2000, 2010, 2020, 2025]:
    cap = operating(gc, y).merge(pc, on='plant_id').groupby('fips').cap_mw.sum()
    d = D[D.year == min(y, 2024)].set_index('fips')
    x = pd.DataFrame({'cap': cap.reindex(d.index).fillna(0), 'dem': d.total_jobs, 'pop': d['pop']})
    x['ratio'] = (x.cap / x.cap.sum()) / (x.dem / x.dem.sum())
    o = x.sort_values('cap', ascending=False); k = int((o.cap.cumsum() < 0.5 * o.cap.sum()).sum()) + 1   # fewest counties reaching half
    r = dict(year=y, gw=x.cap.sum() / 1e3, counties_with_capacity=int((x.cap > 0).sum()))
    for t in (2, 10):
        m = x.ratio > t
        r[f'counties_gt{t}x'] = int(m.sum()); r[f'capacity_share_gt{t}x'] = 100 * x.cap[m].sum() / x.cap.sum()
        r[f'population_share_gt{t}x'] = 100 * x['pop'][m].sum() / x['pop'].sum()
    r['counties_holding_half'] = k; r['population_share_of_those'] = 100 * o['pop'].iloc[:k].sum() / x['pop'].sum()
    rows.append(r)
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_capacity_concentration.csv'), index=False)

# ---- 2. household energy costs in host counties ----
R = pd.read_csv(os.path.join(PROC, 'county_rucc.csv'), dtype={'fips': str})[['fips', 'rucc2023']]
gen_all = pd.read_csv(os.path.join(PROC, 'plant_generation.csv'))

# Connecticut: LEAD 2022 and RUCC 2023 use the nine planning regions that replaced its eight counties in 2022, so CT demand
# and population are moved from the old counties to the planning regions in proportion to 2020 tract population, and CT
# plants are placed in planning regions by their coordinates.
CB23 = os.path.join(RAW, 'socio', 'tiger', 'cb_2023_us_county_500k.zip')
if not os.path.exists(CB23):
    import requests
    url = 'https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_500k.zip'; print('downloading', url, flush=True)
    r = requests.get(url, timeout=600); r.raise_for_status(); open(CB23, 'wb').write(r.content)
PR = gpd.read_file(CB23); PR = PR[PR.STATEFP == '09'][['GEOID', 'NAME', 'geometry']].rename(columns={'GEOID': 'fips', 'NAME': 'name'}).to_crs(co.crs)
PR.to_file(os.path.join(PROC, 'ct_planning_regions_2023.gpkg'), driver='GPKG')
tr = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_TR.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
tr = tr[tr.STATEFP == '09']; tr['fips_old'] = '09' + tr.COUNTYFP
tp = gpd.sjoin_nearest(gpd.GeoDataFrame(tr, geometry=gpd.points_from_xy(tr.LONGITUDE, tr.LATITUDE), crs=4326).to_crs(co.crs), PR[['fips', 'geometry']])
W = tp.groupby(['fips_old', 'fips']).POPULATION.sum(); W = (W / W.groupby(level=0).transform('sum')).rename('w').reset_index()
W.to_csv(os.path.join(PROC, 'ct_county_to_planning_region.csv'), index=False)
ctp = loc[loc.plant_id.isin(pc.loc[pc.fips.str.startswith('09'), 'plant_id'])]
ctp = gpd.sjoin_nearest(gpd.GeoDataFrame(ctp, geometry=gpd.points_from_xy(ctp.lon, ctp.lat), crs=4326).to_crs(co.crs), PR[['fips', 'geometry']])
pc_hh = pd.concat([pc[~pc.fips.str.startswith('09')], ctp[['plant_id', 'fips']]], ignore_index=True)
def to_regions(d):
    ct = d[d.fips.str.startswith('09')].rename(columns={'fips': 'fips_old'}).merge(W, on='fips_old')
    for c in ['pop', 'demand_gwh']: ct[c] = ct[c] * ct.w
    ct = ct.groupby('fips', as_index=False).agg(st=('st', 'first'), pop=('pop', 'sum'), demand_gwh=('demand_gwh', 'sum'))
    return pd.concat([d[~d.fips.str.startswith('09')], ct], ignore_index=True)

def county_table(year):
    gen = gen_all[gen_all.year == year].merge(pc_hh, on='plant_id')
    G = gen.groupby('fips').net_gen_mwh.sum().rename('gen_mwh')   # signed: pumped storage and station use can make it negative
    F = gen[gen.net_gen_mwh > 0].groupby(['fips', 'fuel']).net_gen_mwh.sum().unstack(fill_value=0)
    main = F.idxmax(axis=1).rename('main_fuel')                     # main fuel from the plants that generate
    d = to_regions(D[D.year == min(year, 2024)][['fips', 'st', 'pop', 'total_jobs']].rename(columns={'total_jobs': 'demand_gwh'}))
    X = d.merge(G, on='fips', how='left').merge(main, on='fips', how='left').merge(L, on='fips').merge(R, on='fips', how='left')
    miss = sorted(set(L.fips) - set(X.fips)); assert not miss, f'LEAD counties with no demand estimate: {miss}'
    assert X.rucc2023.notna().all(), f'no RUCC code for {X.loc[X.rucc2023.isna(), "fips"].tolist()}'
    X['gen_mwh'] = X.gen_mwh.fillna(0); X['ratio'] = X.gen_mwh / (X.demand_gwh * 1000)
    X['metro'] = np.where(X.rucc2023 <= 3, 'metro', 'nonmetro'); X['grp'] = X.st + '_' + X.metro
    X['grp9'] = X.st + '_' + X.rucc2023.astype(str); X['log_inc'] = np.log(X.income_per_hh)
    return X
X = county_table(2020); X5 = county_table(2025)
X.to_csv(os.path.join(PROC, 'county_generation_vs_demand_2020.csv'), index=False)

CLASSES = [(-np.inf, 0.1, 'Makes <10% of own use'), (0.1, 0.5, 'Makes 10-50%'), (0.5, 2, 'About balanced (0.5-2x)'),
           (2, 10, 'Exports 2-10x'), (10, np.inf, 'Exports >10x')]
def profile(d):
    h = d.households
    return dict(counties=len(d), share_us_generation_pct=100 * d.gen_mwh.sum() / X.gen_mwh.sum(),
                share_us_households_pct=100 * h.sum() / X.households.sum(), nonmetro_pct_of_households=100 * h[d.metro == 'nonmetro'].sum() / h.sum(),
                income_per_hh=np.average(d.income_per_hh, weights=h), elec_bill_per_hh=np.average(d.elec_per_hh, weights=h),
                energy_burden_pct=np.average(d.burden_pct, weights=h), low_income_burden_pct=np.average(d.low_burden_pct.fillna(d.burden_pct), weights=h))
P = [dict(group=lab, **profile(X[(X.ratio > lo) & (X.ratio <= hi)])) for lo, hi, lab in CLASSES] + [dict(group='All counties', **profile(X))]
pd.DataFrame(P).to_csv(os.path.join(OUT, 'c3_host_county_profile_2020.csv'), index=False)

def fit(d, y, x, fe='grp', w=True, ctrl=''):
    d = d.dropna(subset=[y])
    m = smf.wls(f'{y} ~ {x}{ctrl} + C({fe})', data=d, weights=d.households if w else np.ones(len(d))).fit(
        cov_type='cluster', cov_kwds={'groups': d.st.astype('category').cat.codes})
    return m.params[x], m.bse[x], m.pvalues[x], np.average(d[y], weights=d.households)
OUTC = ['elec_per_hh', 'burden_pct', 'low_burden_pct']
cap20 = operating(g, 2020).merge(pc_hh, on='plant_id').groupby('fips').cap_mw.sum()
XC = X.copy(); XC['cap'] = XC.fips.map(cap20).fillna(0)
XC['ratio'] = (XC.cap / XC.cap.sum()) / (XC.demand_gwh / XC.demand_gwh.sum())
rows = []
for label, d, thr, kw in [('Baseline: 2020 generation, more than 2x own use, same state and metro status', X, 2, {}),
                          ('2025 generation', X5, 2, {}), ('Capacity share / demand share above 2', XC, 2, {}),
                          ('Same state and RUCC code (9 classes)', X, 2, {'fe': 'grp9'}), ('Counties unweighted', X, 2, {'w': False}),
                          ('Threshold 1.5x', X, 1.5, {}), ('Threshold 5x', X, 5, {}), ('Control for log household income', X, 2, {'ctrl': ' + log_inc'})]:
    d = d.copy(); d['exporter'] = (d.ratio > thr).astype(int)
    for y in OUTC:
        b, se, p, base = fit(d, y, 'exporter', **kw)
        rows.append(dict(specification=label, outcome=y, exporting_counties=int(d.exporter.sum()), difference=b, se=se, p=p, difference_pct_of_mean=100 * b / base))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_costs_specifications.csv'), index=False)

Xb = X.copy(); Xb['bin'] = pd.cut(Xb.ratio, [-np.inf, 0.5, 2, 5, 20, np.inf], labels=['a_under_0.5', 'b_0.5-2', 'c_2-5', 'd_5-20', 'e_over_20'])
rows = []
for y in OUTC:
    m = smf.wls(f'{y} ~ C(bin) + C(grp)', data=Xb, weights=Xb.households).fit(cov_type='cluster', cov_kwds={'groups': Xb.st.astype('category').cat.codes})
    for k in m.params.index:
        if k.startswith('C(bin)'):
            b = k.split('T.')[1].rstrip(']')
            rows.append(dict(outcome=y, export_ratio=b[2:], counties=int((Xb.bin == b).sum()), difference_vs_under_half=m.params[k], se=m.bse[k], p=m.pvalues[k]))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_costs_by_export_ratio.csv'), index=False)

rows = []
for f in ['coal', 'gas', 'nuclear', 'wind', 'solar', 'hydro']:
    d = X[(X.ratio <= 2) | (X.main_fuel == f)].copy(); d['x'] = ((d.ratio > 2) & (d.main_fuel == f)).astype(int)
    for y in OUTC:
        b, se, p, _ = fit(d, y, 'x')
        rows.append(dict(main_fuel=f, outcome=y, exporting_counties=int(d.x.sum()), difference=b, se=se, p=p))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_costs_by_fuel.csv'), index=False)
pd.set_option('display.width', 220)
print(pd.DataFrame(P).round(2).to_string(index=False))
print(pd.read_csv(os.path.join(OUT, 'c3_host_costs_specifications.csv')).round(3).to_string(index=False))
