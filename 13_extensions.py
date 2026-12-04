"""13_extensions.py -- analyses added after the full literature read (JTG framing).
(1) Relative generation sprawl: change in capacity-weighted distance to the nearest 2020 urban area (>=50k) minus
    change in the population-weighted distance of residents (same-year county populations) to the same urban areas
    (after Sakai et al. 2015's facilities-versus-population comparison).
(2) Plants vs people: Shapley split of the change in neighbours-per-MW (share of US population within 50 km of the
    average MW) into a plant-relocation term (fleet changes, population fixed) and a population-redistribution term
    (population changes, fleet fixed), 1970 -> 2020.
(3) Barycentre metric (appendix, for comparability with the logistics-sprawl literature): capacity-weighted and
    population-weighted mean distance to the US population barycentre of the same year.
(4) Pre-opening host-area income: for plants >=20 MW opened 1990-2025, host-county SAIPE median household income
    (2023 $) and poverty rate in the last SAIPE year BEFORE opening, relative to counties whose centroid lies 50-150 km
    away and that share the host's metro/non-metro RUCC status in that vintage (unweighted mean; >=3 ring counties).
    The all-county population-weighted ring is kept as mhi_ratio_all (confounded by rurality). Tests whether new wind/solar went to poorer-than-surrounding places, and whether that
    changed over time, without using post-opening (ACS) residents.
(5) Data centres vs residents within the same urban area (median distance to >=230 kV substations), urban areas with
    >=3 data centres and >=10 tracts.
Outputs: results/c1_relative_sprawl.csv, c1_plants_vs_people.csv, c1_barycentre.csv, c3_preopening_income.csv, c3_preopening_income_county_events.csv,
         c2_within_ua.csv"""
import os, sys, warnings
import numpy as np, pandas as pd, geopandas as gpd
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(__file__)); from common import *

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & g.cap_mw.gt(0) & ~g.state.isin(['AK', 'HI'])]
pl = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))
G = g.merge(pl, on='plant_id', suffixes=('', '_p'))
cp = pd.read_csv(os.path.join(PROC, 'county_pop_1950_2020.csv'), dtype={'fips': str})
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
cen['fips'] = cen.STATEFP + cen.COUNTYFP
cp = cp.merge(cen[['fips', 'LATITUDE', 'LONGITUDE']], on='fips').query("state_fips not in [2, 15]").reset_index(drop=True)
ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')); ua = ua[ua.pop2020 >= 50000].to_crs(5070)
uau = ua.geometry.union_all()
cp['d_ua'] = gpd.GeoSeries(gpd.points_from_xy(cp.LONGITUDE, cp.LATITUDE), crs=4326).to_crs(5070).distance(uau).values / 1000
PY = [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020]
def py(y): return min(y, 2020)

# (1) relative sprawl
R = []
for y in YEARS:
    st = operating(G, y); P = cp[f'pop{py(y)}'].fillna(0)
    for grp, fl in [('all', FUELS), ('all_ex_hydro', [f for f in FUELS if f != 'hydro'])]:
        s = st[st.fuel.isin(fl)]
        R.append(dict(year=y, group=grp, cap_d_ua=np.average(s.d_ua_km, weights=s.cap_mw), pop_d_ua=np.average(cp.d_ua, weights=P)))
R = pd.DataFrame(R)
for grp in R.group.unique():
    m = R.group == grp; b = R[m & (R.year == 1970)].iloc[0]
    R.loc[m, 'cap_change_since_1970'] = R.loc[m, 'cap_d_ua'] - b.cap_d_ua
    R.loc[m, 'pop_change_since_1970'] = R.loc[m, 'pop_d_ua'] - b.pop_d_ua
    R.loc[m, 'relative_sprawl_since_1970'] = R.loc[m, 'cap_change_since_1970'] - R.loc[m, 'pop_change_since_1970']
    R.loc[m, 'ratio_cap_to_pop'] = R.loc[m, 'cap_d_ua'] / R.loc[m, 'pop_d_ua']
R.to_csv(os.path.join(OUT, 'c1_relative_sprawl.csv'), index=False)

# (2) plants vs people (Shapley, 2x2)
def pop50(y_fleet, y_pop, fl):
    st = operating(G, y_fleet); s = st[st.fuel.isin(fl)]
    return np.average(s[f'pop50_{y_pop}'], weights=s.cap_mw)
V = []
for grp, fl in [('all', FUELS), ('all_ex_hydro', [f for f in FUELS if f != 'hydro'])]:
    for a, b in [(1970, 2020), (1950, 2020), (1970, 1990), (1990, 2020)]:
        f00, f10, f01, f11 = pop50(a, a, fl), pop50(b, a, fl), pop50(a, b, fl), pop50(b, b, fl)
        plant = 0.5 * ((f10 - f00) + (f11 - f01)); people = 0.5 * ((f01 - f00) + (f11 - f10))
        V.append(dict(group=grp, y0=a, y1=b, pop50_start=f00, pop50_end=f11, change=f11 - f00, plant_relocation=plant, population_redistribution=people,
                      fleet_end_pop_start=f10, fleet_start_pop_end=f01))
V = pd.DataFrame(V); V.to_csv(os.path.join(OUT, 'c1_plants_vs_people.csv'), index=False)

# (3) barycentre
Bc = []
for y in YEARS:
    P = cp[f'pop{py(y)}'].fillna(0).values
    lat0 = np.average(cp.LATITUDE, weights=P); lon0 = np.average(cp.LONGITUDE, weights=P)
    bt = tree(np.array([lat0]), np.array([lon0]))
    dp = nearest_km(bt, cp.LATITUDE.values, cp.LONGITUDE.values)[0][:, 0]
    st = operating(G, y); s = st[~st.fuel.isin(['hydro'])]
    dc_ = nearest_km(bt, s.lat.values, s.lon.values)[0][:, 0]
    Bc.append(dict(year=y, bary_lat=lat0, bary_lon=lon0, pop_mean_km=np.average(dp, weights=P), cap_mean_km_ex_hydro=np.average(dc_, weights=s.cap_mw)))
Bc = pd.DataFrame(Bc); Bc.to_csv(os.path.join(OUT, 'c1_barycentre.csv'), index=False)

# (4) pre-opening host-area income
sai = pd.read_csv(os.path.join(PROC, 'county_saipe.csv'), dtype={'fips': str, 'fips2020': str})
SY = sorted(int(y) for y in sai.year.unique())     # 1989, 1993, 1995 and every year from 1997
SAI_BY = {y: sai[sai.year == y].dropna(subset=['fips2020']).drop_duplicates('fips2020').set_index('fips2020') for y in SY}
def sai_year(oy):
    """The latest SAIPE income year before the opening year: the year before for openings from 1998, at most four years earlier before that."""
    c = [s for s in SY if s < oy]
    return c[-1] if c else None
cnt = gpd.read_file(os.path.join(PROC, 'counties_2020.gpkg')).to_crs(4326)
# a site opens with its first unit, whatever its date: expansions of sites that had a unit before 1990 are not new sites
built = g[g.status_class.isin(['operable', 'retired']) & g.open_year.notna()]
first = built.groupby('plant_id').open_year.min()
plants = built[built.plant_id.isin(first[first.between(1990, 2025)].index)].copy()
plants['fgrp'] = plants.fuel.replace({'gas_peaker': 'gas'})
pf = plants.groupby('plant_id').agg(cap=('cap_mw', 'sum'), open_year=('open_year', 'min'), lat=('lat', 'first'), lon=('lon', 'first'),
                                    fuel=('fgrp', lambda s: s.value_counts().index[0]), coord=('coord_source', 'first')).reset_index()
pf = pf[(pf.cap >= 20) & ~pf.coord.str.startswith('county', na=False)]
pts = gpd.GeoDataFrame(pf, geometry=gpd.points_from_xy(pf.lon, pf.lat), crs=4326)
pf = gpd.sjoin(pts, cnt[['fips', 'geometry']], predicate='within', how='inner').drop(columns='index_right')
ru = pd.read_csv(os.path.join(PROC, 'county_rucc.csv'), dtype={'fips': str, 'fips2020': str})
RU = {}; VC = ['rucc1993', 'rucc2003', 'rucc2013', 'rucc2023']
for rr_ in ru.itertuples():
    k = rr_.fips2020 if isinstance(rr_.fips2020, str) else rr_.fips
    RU[k] = {c: ('metro' if pd.notna(getattr(rr_, c)) and int(getattr(rr_, c)) <= 3 else 'nonmetro' if pd.notna(getattr(rr_, c)) else None) for c in VC}
    # a vintage with no code for this county (Connecticut's old counties in RUCC 2023, renamed or merged counties) takes the
    # status from the nearest vintage that has one, so every host is compared with counties of its own status
    st_ = [RU[k][c] for c in VC]
    for i, c in enumerate(VC):
        if st_[i] is None:
            near = [st_[j] for j in sorted(range(4), key=lambda j: (abs(j - i), j)) if st_[j] is not None]
            RU[k][c] = near[0] if near else None
ctr = cp[['fips', 'LATITUDE', 'LONGITUDE', 'pop2020', 'pop2000', 'pop1990', 'pop2010']].copy()
ctree = tree(ctr.LATITUDE.values, ctr.LONGITUDE.values)
first_host = pf.groupby(['fuel', 'fips']).open_year.min().to_dict()     # year a county first hosted a plant of each technology
rows = []
for r in pf.itertuples():
    sy = sai_year(r.open_year)
    if sy is None: continue
    sy_tab = SAI_BY[sy]
    if r.fips not in sy_tab.index: continue
    host = sy_tab.loc[[r.fips]].iloc[0]
    ind, dist = ctree.query_radius(np.radians([[r.lat, r.lon]]), r=150 / R_EARTH, return_distance=True)
    ind, dist = ind[0], dist[0] * R_EARTH
    ring = ctr.iloc[ind[dist >= 50]]
    rv = sy_tab.reindex(ring.fips)
    popcol = 'pop1990' if sy < 1995 else 'pop2000' if sy < 2005 else 'pop2010' if sy < 2015 else 'pop2020'
    w = ring[popcol].fillna(0).values; ok = rv.mhi_2023usd.notna().values & (w > 0)
    if ok.sum() < 3: continue
    # like-for-like comparison: ring counties with the same metro/non-metro status (RUCC 1-3 vs 4-9, nearest vintage), unweighted
    rc = 'rucc1993' if sy < 1998 else 'rucc2003' if sy < 2008 else 'rucc2013' if sy < 2018 else 'rucc2023'
    hm = RU.get(r.fips, {}).get(rc); rm = np.array([RU.get(f, {}).get(rc) for f in ring.fips])
    same = ok & (rm == hm) if hm is not None else ok
    # ring counties that host the same technology later: sites developers also chose, so resource and land are closer to the host's
    later = same & np.array([first_host.get((r.fuel, f), -1) > r.open_year for f in ring.fips])
    rows.append(dict(plant_id=r.plant_id, fips=r.fips, fuel=r.fuel, cap=r.cap, open_year=r.open_year, saipe_year=sy, host_mhi=host.mhi_2023usd, host_pov=host.pov_all_pct,
                     ring_later_mhi=rv.mhi_2023usd.values[later].mean() if later.sum() >= 3 else np.nan, n_ring_later=int(later.sum()),
                     host_metro=hm, ring_mhi=np.average(rv.mhi_2023usd.values[ok], weights=w[ok]), ring_pov=np.average(rv.pov_all_pct.values[ok], weights=w[ok]),
                     ring_same_mhi=rv.mhi_2023usd.values[same].mean() if same.sum() >= 3 else np.nan,
                     ring_same_pov=rv.pov_all_pct.values[same].mean() if same.sum() >= 3 else np.nan))
X = pd.DataFrame(rows)
X['mhi_ratio_all'] = X.host_mhi / X.ring_mhi; X['pov_diff_all'] = X.host_pov - X.ring_pov
X['mhi_ratio'] = X.host_mhi / X.ring_same_mhi; X['pov_diff'] = X.host_pov - X.ring_same_pov
X = X.dropna(subset=['mhi_ratio'])
X['period'] = pd.cut(X.open_year, [1989, 2000, 2010, 2020, 2025], labels=['1990–2000', '2001–2010', '2011–2020', '2021–2025'])
X['mhi_ratio_later'] = X.host_mhi / X.ring_later_mhi
X.to_csv(os.path.join(PROC, 'preopening_income_plants.csv'), index=False)
rng = np.random.default_rng(5); NB = 1000

def cluster_ci(v, grp, w=None):
    """Mean of v (weighted by w) with a percentile interval from resampling whole groups (counties), 1,000 draws."""
    v = np.asarray(v, float); w = np.ones(len(v)) if w is None else np.asarray(w, float); ok = np.isfinite(v); v, w, grp = v[ok], w[ok], np.asarray(grp)[ok]
    if len(v) == 0: return np.nan, np.nan, np.nan
    u, inv = np.unique(grp, return_inverse=True); sx = np.bincount(inv, weights=v * w); sw = np.bincount(inv, weights=w)
    bs = [sx[k].sum() / sw[k].sum() for k in (rng.integers(0, len(u), len(u)) for _ in range(NB))]
    return sx.sum() / sw.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)

S = []
for (f, p), s in X.groupby(['fuel', 'period'], observed=True):      # every plant, intervals resampled by county
    if len(s) < 8: continue
    m, lo, hi = cluster_ci(s.mhi_ratio, s.fips); pm_, plo, phi = cluster_ci(s.pov_diff, s.fips); cw, cwl, cwh = cluster_ci(s.mhi_ratio, s.fips, s.cap)
    S.append(dict(fuel=f, period=str(p), n_plants=len(s), n_counties=s.fips.nunique(), mean_income_ratio=m, lo=lo, hi=hi,
                  share_host_poorer=np.mean(s.mhi_ratio < 1), share_nonmetro_host=np.mean(s.host_metro == 'nonmetro'), mean_income_ratio_vs_all_ring=s.mhi_ratio_all.mean(),
                  mean_poverty_diff_pp=pm_, pov_lo=plo, pov_hi=phi, capacity_weighted_income_ratio=cw, cw_lo=cwl, cw_hi=cwh,
                  mean_years_between_income_and_opening=(s.open_year - s.saipe_year).mean()))
# the county as the event: only the first plant of a technology in a county, so that income is measured before any plant of that kind
E = X.sort_values(['open_year', 'cap'], ascending=[True, False]).drop_duplicates(['fuel', 'fips'])
E.to_csv(os.path.join(PROC, 'preopening_income_county_events.csv'), index=False)
Ev = []
for (f, p), s in E.groupby(['fuel', 'period'], observed=True):
    if len(s) < 8: continue
    m, lo, hi = cluster_ci(s.mhi_ratio, s.fips); cw, cwl, cwh = cluster_ci(s.mhi_ratio, s.fips, s.cap); pm_, plo, phi = cluster_ci(s.pov_diff, s.fips)
    l = s.dropna(subset=['mhi_ratio_later']); lm, ll, lh = cluster_ci(l.mhi_ratio_later, l.fips) if len(l) >= 8 else (np.nan, np.nan, np.nan)
    Ev.append(dict(fuel=f, period=str(p), n_counties=len(s), mean_income_ratio=m, lo=lo, hi=hi, share_host_poorer=np.mean(s.mhi_ratio < 1),
                   capacity_weighted_income_ratio=cw, cw_lo=cwl, cw_hi=cwh, mean_poverty_diff_pp=pm_, pov_lo=plo, pov_hi=phi,
                   n_with_later_hosts_in_ring=len(l), income_ratio_vs_later_hosts=lm, later_lo=ll, later_hi=lh))
Ev = pd.DataFrame(Ev); Ev.to_csv(os.path.join(OUT, 'c3_preopening_income_county_events.csv'), index=False)
S = pd.DataFrame(S); S.to_csv(os.path.join(OUT, 'c3_preopening_income.csv'), index=False)

# (5) data centres within the same urban area
dcf = pd.read_csv(os.path.join(OUT, 'c2_datacenter_features.csv'))
tr = pd.read_csv(os.path.join(PROC, 'tract_acs2023.csv'), dtype={'state_fips': str})
tr = tr[~tr.state_fips.isin(['02', '15', '72'])]
tr['plat'] = tr.cenpop2020_lat.fillna(tr.intpt_lat); tr['plon'] = tr.cenpop2020_lon.fillna(tr.intpt_lon); tr = tr[tr.plat.notna()]
ss = gpd.read_file(os.path.join(PROC, 'substations_hv.gpkg')); ss = ss[~ss.STATE.isin(['AK', 'HI'])]
st_ = tree(ss.lat.values, ss.lon.values)
tr['d_sub230'] = nearest_km(st_, tr.plat.values, tr.plon.values)[0][:, 0]
uaj = ua[['UACE', 'NAME', 'geometry']]
tj = gpd.sjoin(gpd.GeoDataFrame(tr[['pop_total', 'd_sub230']], geometry=gpd.points_from_xy(tr.plon, tr.plat), crs=4326).to_crs(5070), uaj, predicate='within')
dj = gpd.sjoin(gpd.GeoDataFrame(dcf[['d_sub230']], geometry=gpd.points_from_xy(dcf.lon, dcf.lat), crs=4326).to_crs(5070), uaj, predicate='within')
W = []
wmed = wmedian
for u, d in dj.groupby('UACE'):
    t = tj[tj.UACE == u]
    if len(d) < 3 or len(t) < 10: continue
    W.append(dict(UACE=u, name=d.NAME.iloc[0], n_dc=len(d), dc_median=d.d_sub230.median(), res_median=wmed(t.d_sub230.values, t.pop_total.fillna(0).values)))
W = pd.DataFrame(W); W['diff'] = W.dc_median - W.res_median
W.to_csv(os.path.join(OUT, 'c2_within_ua.csv'), index=False)
pd.set_option('display.width', 220)
print(R[R.group == 'all_ex_hydro'].round(2).to_string()); print(V.round(5).to_string()); print(Bc.round(1).to_string())
print(S.round(3).to_string()); print('within-UA:', len(W), 'UAs; DC closer in', (W['diff'] < 0).mean().round(2), 'median diff', W['diff'].median().round(2), 'DC-weighted', np.average(W['diff'], weights=W.n_dc).round(2))
