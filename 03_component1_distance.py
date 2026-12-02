"""03_component1_distance.py  -- Component 1: generation-population distance, 1950-2025, by fuel.

Population geography: county census counts by decade (1950-2020) placed at the 2020 Census
population-weighted county centroid (CenPop2020). 2025 uses 2020 counts. Sensitivity: 2020 tract
centroids (CenPop2020 tracts) for the 2020/2025 fleet.

Metrics (each by fuel and year; 'stock' = fleet operating at end of year; 'vintage' = capacity
that came online in the decade ending that year, measured against the population of the decade start):
  M1 pop50   : capacity-weighted share of US population living within 50 km of the plant (also 10/25/100 km)
  M2 d_ua    : capacity-weighted distance (km) from plant to the nearest 2020 urban area with >=50k people
               (0 inside); shares of capacity inside / within 10, 25, 50, 100 km
  M3 d_pp    : population-weighted mean distance (km) from people to the nearest plant of that fuel (>=50 MW plant)
  M4 d_1gw   : population-weighted mean distance from people to reach 1 GW cumulative capacity (all fuels; fossil; non-fossil)
  M5 gravity : capacity-weighted gravity accessibility sum_c P_c exp(-d/50 km) / P_US  (dimensionless)
  M6 d_big   : capacity-weighted distance to nearest county centroid with >=250k residents in that census year
                (a decade-specific 'large population centre'; reflects urban growth rather than fixed 2020 UAs)
Generation-weighted versions of M1/M2/M5 for 2005-2025 use EIA-906/920/923 plant net generation.
95% CIs: percentile bootstrap over plants (500 draws).
"""
import os, sys, json
import numpy as np, pandas as pd, geopandas as gpd
sys.path.insert(0, os.path.dirname(__file__))
from common import *

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & g.cap_mw.gt(0)]
g = g[~g.state.isin(['AK', 'HI'])]  # CONUS analysis (AK/HI grids are isolated); reported separately in counts
n_noyear = (g.status_class.isin(['operable', 'retired']) & g.open_year.isna()).sum()

cp = pd.read_csv(os.path.join(PROC, 'county_pop_1950_2020.csv'), dtype={'fips': str})
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
cen['fips'] = cen.STATEFP + cen.COUNTYFP
cp = cp.merge(cen[['fips', 'LATITUDE', 'LONGITUDE']], on='fips', how='left')
# counties without a 2020 centroid (CT pre-2022 counties are in CenPop2020, so this should be ~0)
cp = cp[cp.LATITUDE.notna() & ~cp.state_fips.isin(['02', '15'])]
POPYEARS = [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020]
def popcol(y): return 'pop%d' % min(max(1950, (y // 10) * 10), 2020)
ctree = tree(cp.LATITUDE.values, cp.LONGITUDE.values)

ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg'))
ua = ua[ua.pop2020 >= 50000].to_crs(5070)
ua_union = ua.geometry.union_all() if hasattr(ua.geometry, 'union_all') else ua.unary_union

# ---- plant-level geometry metrics (computed once per plant; population metrics per year) ----
pl = g.groupby('plant_id').agg(lat=('lat', 'first'), lon=('lon', 'first')).reset_index()
pts = gpd.GeoSeries(gpd.points_from_xy(pl.lon, pl.lat), crs=4326).to_crs(5070)
pl['d_ua_km'] = pts.distance(ua_union).values / 1000.0
pl['in_ua'] = pl.d_ua_km <= 0
for y in POPYEARS:
    P = cp[popcol(y)].fillna(0).values; Ptot = P.sum()
    for r in (10, 25, 50, 100):
        pl[f'pop{r}_{y}'] = radius_sum(ctree, P, pl.lat.values, pl.lon.values, r) / Ptot
    pl[f'grav_{y}'] = gravity(ctree, P, pl.lat.values, pl.lon.values, 50.0) / Ptot
    big = cp[cp[popcol(y)] >= 250000]
    d, _ = nearest_km(tree(big.LATITUDE.values, big.LONGITUDE.values), pl.lat.values, pl.lon.values)
    pl[f'dbig_{y}'] = d[:, 0]
pl.to_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'), index=False)

G = g.merge(pl, on=['plant_id'], suffixes=('', '_p'))
rows = []
def summarize(sub, year, popyear, kind, fuel, weight='cap_mw'):
    if len(sub) == 0: return
    w = sub[weight].values; grp = sub.plant_id.values
    rec = dict(year=year, kind=kind, fuel=fuel, n_units=len(sub), n_plants=sub.plant_id.nunique(), gw=sub.cap_mw.sum() / 1000)
    for name, col in [('pop10', f'pop10_{popyear}'), ('pop25', f'pop25_{popyear}'), ('pop50', f'pop50_{popyear}'),
                      ('pop100', f'pop100_{popyear}'), ('grav', f'grav_{popyear}'), ('d_ua', 'd_ua_km'), ('d_big', f'dbig_{popyear}')]:
        e, lo, hi = wmean_ci(sub[col].values, w, grp, n_boot=300)
        rec[name], rec[name + '_lo'], rec[name + '_hi'] = e, lo, hi
    d = sub.d_ua_km.values
    for k in (0, 10, 25, 50, 100):
        rec[f'share_ua_{k}km'] = np.average(d <= k, weights=w)
    rec['d_ua_median'] = np.median(np.repeat(d, np.maximum(1, np.round(w).astype(int)))) if w.sum() < 5e6 else np.nan
    rows.append(rec)

FUEL_GROUPS = {f: [f] for f in FUELS}
FUEL_GROUPS['all'] = FUELS; FUEL_GROUPS['fossil'] = ['coal', 'gas', 'gas_peaker', 'oil']
FUEL_GROUPS['all_ex_hydro'] = [f for f in FUELS if f != 'hydro']; FUEL_GROUPS['vre_storage'] = ['wind', 'solar', 'storage']
for y in YEARS:
    py = min(y, 2020)
    st = operating(G, y)
    for fg, fl in FUEL_GROUPS.items():
        summarize(st[st.fuel.isin(fl)], y, py, 'stock', fg)
    # vintage: added in the decade ending at y (1950 -> 1941-1950; 2025 -> 2021-2025), vs population at decade start
    lo = y - 10 if y != 2025 else 2020
    vin = G[G.status_class.isin(['operable', 'retired']) & (G.open_year > lo) & (G.open_year <= y)]
    for fg, fl in FUEL_GROUPS.items():
        summarize(vin[vin.fuel.isin(fl)], y, min(max(lo, 1950), 2020), 'vintage', fg)
    # retirements during the decade
    ret = G[(G.retire_year > lo) & (G.retire_year <= y)]
    for fg, fl in FUEL_GROUPS.items():
        summarize(ret[ret.fuel.isin(fl)], y, min(max(lo, 1950), 2020), 'retired_in_decade', fg)
res = pd.DataFrame(rows)

# ---- M3/M4: people -> plants ----
pp = []
plantcap = G.copy()
for y in YEARS:
    py = min(y, 2020); P = cp[popcol(py)].fillna(0).values
    st = operating(plantcap, y)
    for fg, fl in FUEL_GROUPS.items():
        s = st[st.fuel.isin(fl)].groupby('plant_id').agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first'))
        s50 = s[s.cap >= 50]
        rec = dict(year=y, fuel=fg)
        if len(s50):
            d, _ = nearest_km(tree(s50.lat.values, s50.lon.values), cp.LATITUDE.values, cp.LONGITUDE.values)
            rec['d_people_to_plant'] = np.average(d[:, 0], weights=P)
            rec['d_people_to_plant_median'] = np.median(np.repeat(d[:, 0], np.round(P / 100).astype(int)))
        if fg in ('all', 'fossil', 'vre_storage', 'all_ex_hydro') and s.cap.sum() > 2000:
            k = min(len(s), 400)
            dd, ii = nearest_km(tree(s.lat.values, s.lon.values), cp.LATITUDE.values, cp.LONGITUDE.values, k=k)
            cum = np.cumsum(s.cap.values[ii], axis=1)
            idx = np.argmax(cum >= 1000, axis=1); ok = cum[:, -1] >= 1000
            d1 = np.where(ok, dd[np.arange(len(dd)), idx], np.nan)
            rec['d_people_to_1GW'] = np.nansum(d1 * P) / P[ok].sum()
        pp.append(rec)
pp = pd.DataFrame(pp)

# ---- generation-weighted (2005-2025) ----
gen = pd.read_csv(os.path.join(PROC, 'plant_generation.csv'))
gw = []
for y in sorted(gen.year.unique()):
    py = min((y // 10) * 10, 2020)
    gy = gen[(gen.year == y) & (gen.net_gen_mwh > 0)].merge(pl, on='plant_id')
    gy = gy.merge(g.groupby('plant_id').state.first().reset_index(), on='plant_id')
    for fg, fl in FUEL_GROUPS.items():
        s = gy[gy.fuel.isin(fl)]
        if len(s) == 0: continue
        rec = dict(year=y, fuel=fg, twh=s.net_gen_mwh.sum() / 1e6)
        for name, col in [('pop50', f'pop50_{py}'), ('grav', f'grav_{py}'), ('d_ua', 'd_ua_km')]:
            e, lo, hi = wmean_ci(s[col].values, s.net_gen_mwh.values, s.plant_id.values, n_boot=300)
            rec[name], rec[name + '_lo'], rec[name + '_hi'] = e, lo, hi
        rec['share_ua_25km'] = np.average(s.d_ua_km <= 25, weights=s.net_gen_mwh)
        gw.append(rec)
gw = pd.DataFrame(gw)

os.makedirs(OUT, exist_ok=True)
res.to_csv(os.path.join(OUT, 'c1_capacity_weighted_metrics.csv'), index=False)
pp.to_csv(os.path.join(OUT, 'c1_people_to_plants.csv'), index=False)
gw.to_csv(os.path.join(OUT, 'c1_generation_weighted_metrics.csv'), index=False)
json.dump({'units_without_open_year_excluded': int(n_noyear)}, open(os.path.join(OUT, 'c1_notes.json'), 'w'))
pd.set_option('display.width', 250)
print(res[(res.kind == 'stock') & res.fuel.isin(['all', 'coal', 'gas', 'gas_peaker', 'nuclear', 'hydro', 'wind', 'solar', 'storage'])]
      .pivot(index='year', columns='fuel', values='pop50').round(4))
print(res[(res.kind == 'stock')].pivot(index='year', columns='fuel', values='d_ua').round(1))
print(res[(res.kind == 'vintage')].pivot(index='year', columns='fuel', values='d_ua').round(1))
print(pp.pivot(index='year', columns='fuel', values='d_people_to_plant').round(1))
print(pp[['year', 'fuel', 'd_people_to_1GW']].dropna().pivot(index='year', columns='fuel', values='d_people_to_1GW').round(1))
print(gw.pivot(index='year', columns='fuel', values='d_ua').round(1))
