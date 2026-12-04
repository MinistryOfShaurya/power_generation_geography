"""06_validation.py -- checks (a) second method, (c) coordinate/year spot checks, (d) sensitivity tests.
(b) EIA totals are in 03b_survivorship.py; (e) full re-run: run_all.sh, then 06b_rerun_compare.py.
and (g) the Cirillo et al. (1977) comparison. Writes results/validation_*.csv"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd
from pyproj import Geod
from shapely.ops import nearest_points
sys.path.insert(0, os.path.dirname(__file__))
from common import *

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & g.cap_mw.gt(0) & ~g.state.isin(['AK', 'HI'])]
pl = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))
G = g.merge(pl, on='plant_id', suffixes=('', '_p'))
out = []

# (a1) population within 50 km of the 2020/2025 fleet using TRACT centroids (85k points) instead of county centroids
tr = pd.read_csv(os.path.join(PROC, 'tract_acs2023.csv'), dtype={'state_fips': str})
tr = tr[~tr.state_fips.isin(['02', '15', '72'])]
lat = tr.cenpop2020_lat.fillna(tr.intpt_lat); lon = tr.cenpop2020_lon.fillna(tr.intpt_lon)
P = tr.cenpop2020_pop.fillna(tr.pop_total).fillna(0).values; m = lat.notna().values
tt = tree(lat.values[m], lon.values[m]); P = P[m]
pl['pop50_tract_2020'] = radius_sum(tt, P, pl.lat.values, pl.lon.values, 50) / P.sum()
pl['grav_tract_2020'] = gravity(tt, P, pl.lat.values, pl.lon.values, 50) / P.sum()
G = G.merge(pl[['plant_id', 'pop50_tract_2020', 'grav_tract_2020']], on='plant_id')
for y in (2020, 2025):
    st = operating(G, y)
    for fu in ['all', 'coal', 'gas', 'nuclear', 'wind', 'solar']:
        s = st if fu == 'all' else st[st.fuel == fu]
        w = s.cap_mw
        out.append(dict(check='a1 tract vs county centroids', year=y, fuel=fu,
                        county_method=np.average(s.pop50_2020, weights=w), tract_method=np.average(s.pop50_tract_2020, weights=w),
                        metric='share of US pop within 50 km (cap-weighted)'))
        out.append(dict(check='a1 tract vs county centroids', year=y, fuel=fu,
                        county_method=np.average(s.grav_2020, weights=w), tract_method=np.average(s.grav_tract_2020, weights=w),
                        metric='gravity index (cap-weighted)'))

# (a2) distance to urban areas: EPSG:5070 planar vs geodesic distance (pyproj Geod) on a random sample of 400 plants
ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')); ua = ua[ua.pop2020 >= 50000]
ua4326 = ua.to_crs(4326); uu = ua4326.geometry.union_all()
geod = Geod(ellps='WGS84')
samp = pl.sample(400, random_state=3)
from shapely.geometry import Point
gd = []
for r in samp.itertuples():
    p = Point(r.lon, r.lat)
    if uu.contains(p): gd.append(0.0); continue
    q = nearest_points(p, uu)[1]
    gd.append(geod.inv(r.lon, r.lat, q.x, q.y)[2] / 1000)
samp['d_geod'] = gd
out.append(dict(check='a2 planar(5070) vs geodesic distance to UA', year=2020, fuel='sample400', county_method=samp.d_ua_km.mean(),
                tract_method=samp.d_geod.mean(), metric='mean km; corr=%.4f; max abs diff=%.2f km' % (np.corrcoef(samp.d_ua_km, samp.d_geod)[0, 1], np.abs(samp.d_ua_km - samp.d_geod).max())))
A = pd.DataFrame(out); A.to_csv(os.path.join(OUT, 'validation_second_method.csv'), index=False)

# (c) spot checks
st = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg')).to_crs(4326)
gp = gpd.GeoDataFrame(g.drop_duplicates('plant_id'), geometry=gpd.points_from_xy(g.drop_duplicates('plant_id').lon, g.drop_duplicates('plant_id').lat), crs=4326)
sj = gpd.sjoin(gp, st[['STUSPS', 'geometry']], how='left', predicate='within')
mism = sj[(sj.STUSPS != sj.state) & sj.STUSPS.notna()]
offshore = sj[sj.STUSPS.isna()]
cvals = dict(n_plants=len(gp), state_mismatch=len(mism), outside_any_state=len(offshore),
             open_after_retire=int((g.open_year > g.retire_year).sum()), open_before_1880=int((g.open_year < 1880).sum()),
             open_missing_oper_or_retired=int((g.status_class.isin(['operable', 'retired']) & g.open_year.isna()).sum()),
             county_centroid_coords_units=int((g.coord_source.str.startswith('county', na=False)).sum()),
             county_centroid_coords_gw=g.loc[g.coord_source.str.startswith('county', na=False), 'cap_mw'].sum() / 1000)
mism[['plant_id', 'plant_name', 'state', 'STUSPS', 'lat', 'lon', 'coord_source']].to_csv(os.path.join(OUT, 'validation_state_mismatch.csv'), index=False)
# cross-vintage coordinate drift (2013 vs 2025 plant files)
def plantfile(path):
    d = pd.read_excel(path, skiprows=1); d = d[pd.to_numeric(d['Plant Code'], errors='coerce').notna()]
    return d[['Plant Code', 'Latitude', 'Longitude']].apply(pd.to_numeric, errors='coerce').dropna()
import glob
a = plantfile(os.path.join(RAW, 'eia860_2025', '2___Plant_Y2025.xlsx')); b = plantfile(glob.glob(os.path.join(RAW, 'eia860_hist', 'e2013', '2___Plant*'))[0])
ab = a.merge(b, on='Plant Code', suffixes=('_25', '_13'))
dd = geod.inv(ab.Longitude_25.values, ab.Latitude_25.values, ab.Longitude_13.values, ab.Latitude_13.values)[2] / 1000
cvals.update(coord_drift_pairs=len(ab), coord_drift_median_km=float(np.median(dd)), coord_drift_gt5km=int((dd > 5).sum()), coord_drift_gt50km=int((dd > 50).sum()))
# random spot-check sample written for manual review against EIA plant pages / satellite imagery
spot = g[g.status_class.isin(['operable', 'retired'])].drop_duplicates('plant_id').sample(30, random_state=11)[['plant_id', 'plant_name', 'state', 'county', 'fuel', 'cap_mw', 'open_year', 'retire_year', 'lat', 'lon', 'coord_source', 'source']]
spot.to_csv(os.path.join(OUT, 'validation_spotcheck_sample.csv'), index=False)
pd.Series(cvals).to_csv(os.path.join(OUT, 'validation_spotchecks.csv'))

# (d) sensitivity of the headline series: capacity-weighted distance to UA and pop within 50 km
S = []
ua10 = gpd.read_file(os.path.join(PROC, 'urban_areas_2010.gpkg'))
ua10 = ua10[ua10['type'].astype(str).str.contains('Urbanized', case=False, na=False)] if 'type' in ua10 else ua10
pts = gpd.GeoSeries(gpd.points_from_xy(pl.lon, pl.lat), crs=4326).to_crs(5070)
pl['d_ua10'] = pts.distance(ua10.to_crs(5070).geometry.union_all()).values / 1000
uaall = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')).to_crs(5070)
pl['d_uaall'] = pts.distance(uaall.geometry.union_all()).values / 1000
G = G.merge(pl[['plant_id', 'd_ua10', 'd_uaall']], on='plant_id')
variants = {
    'baseline (all fuels, UA>=50k 2020, backfill on)': lambda d: d,
    'excluding hydro': lambda d: d[d.fuel != 'hydro'],
    'no backfilled units': lambda d: d[~d.backfilled],
    'plants >=100 MW only': lambda d: d[d.groupby('plant_id').cap_mw.transform('sum') >= 100],   # plant size in that year
    'exclude county-centroid coordinates': lambda d: d[~d.coord_source.str.startswith('county', na=False)],
}
for y in YEARS:
    py = min(y, 2020)
    st_ = operating(G, y)
    for name, f in variants.items():
        s = f(st_)
        S.append(dict(year=y, variant=name, gw=s.cap_mw.sum() / 1000, d_ua=np.average(s.d_ua_km, weights=s.cap_mw),
                      pop50=np.average(s[f'pop50_{py}'], weights=s.cap_mw), pop25=np.average(s[f'pop25_{py}'], weights=s.cap_mw),
                      pop100=np.average(s[f'pop100_{py}'], weights=s.cap_mw), share_within_25km_ua=np.average(s.d_ua_km <= 25, weights=s.cap_mw)))
    s = operating(G, y, as_listed=False)      # every unit with the fuel class and nameplate of its last listing, as in the first version
    S.append(dict(year=y, variant='fuel class and nameplate as last reported', gw=s.cap_mw.sum() / 1000, d_ua=np.average(s.d_ua_km, weights=s.cap_mw),
                  pop50=np.average(s[f'pop50_{py}'], weights=s.cap_mw), pop25=np.average(s[f'pop25_{py}'], weights=s.cap_mw),
                  pop100=np.average(s[f'pop100_{py}'], weights=s.cap_mw), share_within_25km_ua=np.average(s.d_ua_km <= 25, weights=s.cap_mw)))
    s = st_
    S.append(dict(year=y, variant='2010 urbanized areas instead of 2020 UA>=50k', gw=s.cap_mw.sum() / 1000, d_ua=np.average(s.d_ua10, weights=s.cap_mw)))
    S.append(dict(year=y, variant='all 2020 urban areas (incl. <50k)', gw=s.cap_mw.sum() / 1000, d_ua=np.average(s.d_uaall, weights=s.cap_mw)))
    S.append(dict(year=y, variant='unweighted plant mean (count, not MW)', gw=s.cap_mw.sum() / 1000,
                  d_ua=s.drop_duplicates('plant_id').d_ua_km.mean(), pop50=s.drop_duplicates('plant_id')[f'pop50_{py}'].mean()))
    # the same count-based mean for plants of at least 20 MW in that year: the fall above comes from plants under 5 MW
    big = s[s.groupby('plant_id').cap_mw.transform('sum') >= 20].drop_duplicates('plant_id')
    S.append(dict(year=y, variant='unweighted plant mean, plants >=20 MW', gw=s[s.plant_id.isin(big.plant_id)].cap_mw.sum() / 1000,
                  d_ua=big.d_ua_km.mean(), pop50=big[f'pop50_{py}'].mean()))
S = pd.DataFrame(S); S.to_csv(os.path.join(OUT, 'validation_sensitivity.csv'), index=False)
pd.set_option('display.width', 250)
print(A.round(4).to_string()); print(pd.Series(cvals))
print(S.pivot(index='year', columns='variant', values='d_ua').round(1).to_string())
print(S.pivot(index='year', columns='variant', values='pop50').round(4).to_string())

# (g) External check against Cirillo et al. (1977): capacity-weighted percentiles of distance (miles) to the
#     nearest urban area for units that came online in 1975-1984 (Supplementary Table S8).
#     Cirillo's values are for planned additions and 1970 urbanized areas, copied from their report.
def wpct(x, w, q):
    o = np.argsort(x); x, w = x[o], w[o]; c = np.cumsum(w) / w.sum(); return x[np.searchsorted(c, q)]
gc = g[~g.state.isin(['AK', 'HI'])].merge(pl[['plant_id', 'd_ua_km']], on='plant_id', how='left')
rows = [dict(series='Cirillo et al. 1977, fossil (planned)', gw=np.nan, p50=21, p75=50, p90=135, max=225),
        dict(series='Cirillo et al. 1977, nuclear (planned)', gw=np.nan, p50=16, p75=30, p90=47, max=125)]
for name, fuels in [('This study, fossil (built)', ['coal', 'gas', 'gas_peaker', 'oil']), ('This study, nuclear (built)', ['nuclear'])]:
    s = gc[gc.open_year.between(1975, 1984) & gc.fuel.isin(fuels) & (gc.status_class != 'canceled')].dropna(subset=['d_ua_km'])
    d, w = s.d_ua_km.values / 1.609344, s.cap_mw.values
    rows.append(dict(series=name, gw=round(w.sum() / 1000), p50=round(wpct(d, w, .5)), p75=round(wpct(d, w, .75)),
                     p90=round(wpct(d, w, .9)), max=round(d.max())))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'validation_cirillo_check.csv'), index=False)
print(pd.DataFrame(rows).to_string(index=False))
