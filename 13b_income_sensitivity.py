"""13b_income_sensitivity.py -- sensitivity of the pre-opening income comparison (13_extensions part 4) to its design choices.
Re-uses the plant-level file written by 13 (data_processed/preopening_income_plants.csv gives plant, fuel, open year, SAIPE year)
and recomputes the host/ring income ratio for wind, solar and gas under:
  ring radii 30-100 km, 50-150 km (baseline), 100-200 km; same-status vs all-status rings (unweighted);
  plants >=20 MW (baseline) vs >=100 MW. Intervals resample counties (1,000 draws).
Output: results/c3_preopening_income_sensitivity.csv"""
import os, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(__file__)); from common import *

X = pd.read_csv(os.path.join(PROC, 'preopening_income_plants.csv'), dtype={'saipe_year': int, 'fips': str})
pm = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))[['plant_id', 'lat', 'lon']]
X = X.merge(pm, on='plant_id', how='left')
sai = pd.read_csv(os.path.join(PROC, 'county_saipe.csv'), dtype={'fips': str, 'fips2020': str})
SAI = {y: d.dropna(subset=['fips2020']).drop_duplicates('fips2020').set_index('fips2020') for y, d in sai.groupby('year')}
cp = pd.read_csv(os.path.join(PROC, 'county_pop_1950_2020.csv'), dtype={'fips': str})
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
cen['fips'] = cen.STATEFP + cen.COUNTYFP
ctr = cp.merge(cen[['fips', 'LATITUDE', 'LONGITUDE']], on='fips').query("state_fips not in [2, 15]").reset_index(drop=True)
ct = tree(ctr.LATITUDE.values, ctr.LONGITUDE.values)
ru = pd.read_csv(os.path.join(PROC, 'county_rucc.csv'), dtype={'fips': str, 'fips2020': str})
RU = {}; VC = ['rucc1993', 'rucc2003', 'rucc2013', 'rucc2023']
for r in ru.itertuples():
    k = r.fips2020 if isinstance(r.fips2020, str) else r.fips
    RU[k] = {c: ('metro' if pd.notna(getattr(r, c)) and int(getattr(r, c)) <= 3 else 'nonmetro' if pd.notna(getattr(r, c)) else None) for c in VC}
    # a vintage with no code for this county (Connecticut's old counties in RUCC 2023, renamed or merged counties) takes the
    # status from the nearest vintage that has one, so every host is compared with counties of its own status
    st_ = [RU[k][c] for c in VC]
    for i, c in enumerate(VC):
        if st_[i] is None:
            near = [st_[j] for j in sorted(range(4), key=lambda j: (abs(j - i), j)) if st_[j] is not None]
            RU[k][c] = near[0] if near else None
# host fips: nearest county centroid is not the host; recover host from SAIPE host income match is fragile -> use point-in-county from 13
import geopandas as gpd
cnt = gpd.read_file(os.path.join(PROC, 'counties_2020.gpkg')).to_crs(4326)
hp = gpd.sjoin(gpd.GeoDataFrame(X[['plant_id']], geometry=gpd.points_from_xy(X.lon, X.lat), crs=4326), cnt[['fips', 'geometry']], predicate='within')
X['fips'] = X.plant_id.map(hp.drop_duplicates('plant_id').set_index('plant_id').fips).fillna(X.get('fips'))

def ratio(r, lo, hi, same):
    tab = SAI[r.saipe_year]
    ind, dist = ct.query_radius(np.radians([[r.lat, r.lon]]), r=hi / R_EARTH, return_distance=True)
    ring = ctr.iloc[ind[0][dist[0] * R_EARTH >= lo]]
    v = tab.reindex(ring.fips).mhi_2023usd.values
    sy = r.saipe_year; pc = 'pop1990' if sy < 1995 else 'pop2000' if sy < 2005 else 'pop2010' if sy < 2015 else 'pop2020'
    ok = np.isfinite(v) & (ring[pc].fillna(0).values > 0)   # same ring rule as 13_extensions
    if same:
        rc = 'rucc1993' if r.saipe_year < 1998 else 'rucc2003' if r.saipe_year < 2008 else 'rucc2013' if r.saipe_year < 2018 else 'rucc2023'
        hm = RU.get(r.fips, {}).get(rc); ok &= np.array([RU.get(f, {}).get(rc) == hm for f in ring.fips], dtype=bool)
    return r.host_mhi / v[ok].mean() if ok.sum() >= 3 else np.nan

rng = np.random.default_rng(7); out = []
for lo, hi in [(30, 100), (50, 150), (100, 200)]:
    for same in [True, False]:
        for mincap in [20, 100]:
            s = X[(X.cap >= mincap) & X.fuel.isin(['wind', 'solar', 'gas']) & X.fips.notna()].copy()
            s['r'] = [ratio(r, lo, hi, same) for r in s.itertuples()]
            for (f, p), t in s.dropna(subset=['r']).groupby(['fuel', 'period']):
                if len(t) < 15: continue
                u, inv = np.unique(t.fips.values, return_inverse=True); sx = np.bincount(inv, weights=t.r.values); sn = np.bincount(inv)   # counties resampled
                bs = [sx[k].sum() / sn[k].sum() for k in (rng.integers(0, len(u), len(u)) for _ in range(1000))]
                out.append(dict(ring=f'{lo}-{hi} km', same_status=same, min_mw=mincap, fuel=f, period=p, n=len(t), ratio=t.r.mean(), lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), share_poorer=(t.r < 1).mean()))
O = pd.DataFrame(out); O.to_csv(os.path.join(OUT, 'c3_preopening_income_sensitivity.csv'), index=False)
pd.set_option('display.width', 200); print(O[O.fuel.isin(['wind', 'solar'])].round(3).to_string())
