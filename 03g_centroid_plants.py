"""03g_centroid_plants.py -- plants located only by a county point, and what they do to the resident's distance.

A plant that appears in no file with coordinates (it left the record before the 2013 files and is absent from the retired
inventory) is placed by 01_build_plants.py at the 2020 population-weighted centroid of its county. County residents are
placed at the same point, so a resident of such a county is at zero distance from that plant.

1. By year: the share of operating capacity located this way, in total and by fuel, the number of plants of 50 MW or more,
   and the share of the population at zero distance from one of them.
2. The mean and median distance from residents to the nearest plant of 50 MW or more, with all plants (a lower bound for
   the early years) and with the county-located plants removed (an upper bound).
3. For 2020 and 2025: the same distance with residents placed at 2020 census-tract centroids in place of county centroids.
Outputs: results/c1_centroid_plants.csv, results/c1_resident_distance_bounds.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet')); g = g[g.lat.notna() & g.cap_mw.gt(0) & ~g.state.isin(['AK', 'HI'])]
g['cen'] = g.coord_source.astype(str).str.startswith('county')
cp = pd.read_csv(os.path.join(PROC, 'county_pop_1950_2020.csv'), dtype={'fips': str})
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str}); cen['fips'] = cen.STATEFP + cen.COUNTYFP
cp = cp.merge(cen[['fips', 'LATITUDE', 'LONGITUDE']], on='fips', how='left'); cp = cp[cp.LATITUDE.notna() & ~cp.state_fips.isin([2, 15])]
tr = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_TR.txt'), encoding='utf-8-sig', dtype={'STATEFP': str}); tr = tr[~tr.STATEFP.isin(['02', '15', '72']) & (tr.POPULATION > 0)]
popcol = lambda y: 'pop%d' % min(max(1950, (y // 10) * 10), 2020)

def plants(y):
    st = operating(g, y)
    return st.groupby('plant_id').agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first'), cen=('cen', 'any'))
def dist(s, lat, lon, w):
    d = nearest_km(tree(s.lat.values, s.lon.values), lat, lon)[0][:, 0]
    return np.average(d, weights=w), wmedian(d, w), d

rows, bounds = [], []
for y in YEARS:
    st = operating(g, y); s = plants(y); big = s[s.cap >= 50]; P = cp[popcol(y)].fillna(0).values
    m_all, md_all, d = dist(big, cp.LATITUDE.values, cp.LONGITUDE.values, P)
    rec = dict(year=y, capacity_at_county_point_pct=100 * st.cap_mw[st.cen].sum() / st.cap_mw.sum(), plants=len(s), plants_at_county_point=int(s.cen.sum()),
               plants_50mw=len(big), plants_50mw_at_county_point=int(big.cen.sum()), population_at_zero_distance_pct=100 * P[d < 0.01].sum() / P.sum())
    for f in ['coal', 'gas', 'gas_peaker', 'oil', 'nuclear', 'hydro']:
        q = st[st.fuel == f]; rec[f'{f}_at_county_point_pct'] = 100 * q.cap_mw[q.cen].sum() / q.cap_mw.sum() if q.cap_mw.sum() else np.nan
    rows.append(rec)
    b = dict(year=y, residents='county centroids', mean_all=m_all, median_all=md_all)
    if big.cen.any(): b['mean_without'], b['median_without'], _ = dist(big[~big.cen], cp.LATITUDE.values, cp.LONGITUDE.values, P)
    else: b['mean_without'], b['median_without'] = m_all, md_all
    bounds.append(b)
    if y >= 2020:
        mt, mdt, _ = dist(big, tr.LATITUDE.values, tr.LONGITUDE.values, tr.POPULATION.values)
        bounds.append(dict(year=y, residents='census-tract centroids (2020)', mean_all=mt, median_all=mdt, mean_without=mt, median_without=mdt))
A, B = pd.DataFrame(rows), pd.DataFrame(bounds)
A.to_csv(os.path.join(OUT, 'c1_centroid_plants.csv'), index=False); B.to_csv(os.path.join(OUT, 'c1_resident_distance_bounds.csv'), index=False)
print(A.round(1).to_string()); print(B.round(1).to_string())
