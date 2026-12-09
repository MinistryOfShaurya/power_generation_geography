"""
Component 2: are data centres closer to generation than ordinary load? Plus the interconnection-queue comparison

Benchmarks: every 2020 census tract weighted by its residents, and the 2025 fleet (plants of 100 MW or more,
capacity-weighted). Distances are great-circle, except to urban-area polygons (EPSG:5070).
"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd
sys.path.insert(0, os.path.dirname(__file__))
from common import *

CONUS_EXCL = ['AK', 'HI', 'PR']
g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & ~g.state.isin(CONUS_EXCL)]
op = g[g.status_class == 'operable']
plants = op.groupby('plant_id').agg(cap=('cap_mw', 'sum'), lat=('lat', 'first'), lon=('lon', 'first'),
                                    main_fuel=('fuel', lambda s: s.value_counts().index[0])).reset_index()
big = plants[plants.cap >= 100]
nuc = plants[plants.plant_id.isin(op.loc[op.fuel == 'nuclear', 'plant_id'])]   # every site with an operating reactor
rc = gpd.read_file(os.path.join(PROC, 'retired_coal_sites.gpkg'))
rc = rc[~rc.state.isin(CONUS_EXCL)]
ss = gpd.read_file(os.path.join(PROC, 'substations_hv.gpkg'))
ss = ss[~ss.STATE.isin(CONUS_EXCL)]
ss345 = ss[ss.ge345kv == True]
tr = pd.read_csv(os.path.join(PROC, 'tract_acs2023.csv'), dtype={'geoid': str, 'state_fips': str})
tr = tr[~tr.state_fips.isin(['02', '15', '72'])]
tr['plat'] = tr.cenpop2020_lat.fillna(tr.intpt_lat); tr['plon'] = tr.cenpop2020_lon.fillna(tr.intpt_lon)
tr = tr[tr.plat.notna()]
ttree = tree(tr.plat.values, tr.plon.values); POP = tr.pop_total.fillna(0).values; PT = POP.sum()
ua = gpd.read_file(os.path.join(PROC, 'urban_areas_2020.gpkg')); ua = ua[ua.pop2020 >= 50000].to_crs(5070)
ua_u = ua.geometry.union_all()

dc = gpd.read_file(os.path.join(PROC, 'data_centers.gpkg'), layer='data_centers')
# contiguous US = point inside one of the 48 states or DC (2020 boundaries), the rest are counted and left out
st48 = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg')).to_crs(4326)
st48 = st48[~st48.STUSPS.isin(CONUS_EXCL)]
in48 = gpd.GeoSeries(gpd.points_from_xy(dc.lon, dc.lat), crs=4326).within(st48.geometry.union_all()).values
print(f'data centres: {len(dc)} records, {int(in48.sum())} in the contiguous states, {int((~in48).sum())} left out')
dc = dc[in48]

def features(lat, lon):
    f = {}
    f['d_plant100'] = nearest_km(tree(big.lat, big.lon), lat, lon)[0][:, 0]
    f['d_nuclear'] = nearest_km(tree(nuc.lat, nuc.lon), lat, lon)[0][:, 0]
    f['d_retired_coal'] = nearest_km(tree(rc.lat, rc.lon), lat, lon)[0][:, 0]
    f['d_sub230'] = nearest_km(tree(ss.lat, ss.lon), lat, lon)[0][:, 0]
    f['d_sub345'] = nearest_km(tree(ss345.lat, ss345.lon), lat, lon)[0][:, 0]
    f['gw_within_50km'] = radius_sum(tree(plants.lat, plants.lon), plants.cap.values, lat, lon, 50) / 1000
    f['pop_within_25km_share'] = radius_sum(ttree, POP, lat, lon, 25) / PT
    f['pop_within_25km'] = radius_sum(ttree, POP, lat, lon, 25)
    pts = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=4326).to_crs(5070)
    f['d_ua'] = pts.distance(ua_u).values / 1000
    return pd.DataFrame(f)

F_dc = features(dc.lat.values, dc.lon.values); F_dc['group'] = 'Data centres (all, OSM/Wikidata)'
F_dc['size'] = pd.qcut(dc.footprint_sqft_max.rank(method='first'), 3, labels=['small', 'medium', 'large']).astype(str).values
F_dc['operator'] = dc.operator.values; F_dc['opening_year'] = dc.opening_year.values; F_dc['status'] = dc.status.values
# what 'operating' rests on (02b, 02c): an opening date, a listing in the IM3 atlas, or nothing
basis = dc.status_basis.values
dated = basis == 'opening date on record'
no_basis = basis == 'no status information: assumed operating'
hyper = dc.operator.fillna('').str.contains('Amazon|Google|Meta|Microsoft|Facebook|Apple|Oracle', case=False, na=False).values
F_tr = features(tr.plat.values, tr.plon.values); F_tr['w'] = POP
F_pl = features(big.lat.values, big.lon.values); F_pl['w'] = big.cap.values

def summ(F, w=None, label=''):
    out = {'group': label, 'n': len(F)}
    for c in ['d_plant100', 'd_nuclear', 'd_retired_coal', 'd_sub230', 'd_sub345', 'gw_within_50km', 'pop_within_25km', 'd_ua']:
        x = F[c].values; ww = np.ones(len(x)) if w is None else w
        e, lo, hi = wmean_ci(x, ww, n_boot=1000)
        out[c] = e; out[c + '_lo'] = lo; out[c + '_hi'] = hi
        srt = np.argsort(x); cw = np.cumsum(ww[srt]); out[c + '_median'] = x[srt][np.searchsorted(cw, cw[-1] / 2)]
    out['share_within_10km_sub230'] = np.average(F.d_sub230 <= 10, weights=w if w is not None else None)
    out['share_within_25km_plant100'] = np.average(F.d_plant100 <= 25, weights=w if w is not None else None)
    out['share_inside_ua'] = np.average(F.d_ua <= 0, weights=w if w is not None else None)
    return out
S = [summ(F_dc, label='Data centres (all)'),
     summ(F_dc[hyper], label='Data centres: hyperscaler-operated'),
     summ(F_dc[F_dc['size'] == 'large'], label='Data centres: largest footprint tercile'),
     summ(F_dc[F_dc.status != 'operating'], label='Data centres: planned/under construction'),
     summ(F_tr, F_tr.w.values, label='Ordinary load (population-weighted tracts)'),
     summ(F_pl, F_pl.w.values, label='Generation fleet 2025 (plants >=100 MW, MW-weighted)'),
     # how much the result depends on records whose operating status is assumed
     summ(F_dc[(F_dc.status == 'operating').values & ~no_basis], label='Data centres: operating, without records that have no status information'),
     summ(F_dc[dated], label='Data centres: opening date on record')]
S = pd.DataFrame(S)
S.to_csv(os.path.join(OUT, 'c2_datacenter_distance_summary.csv'), index=False)
dcF = pd.concat([dc[['id', 'name', 'operator', 'status', 'opening_year', 'footprint_sqft_max', 'lat', 'lon']].reset_index(drop=True),
                 F_dc.drop(columns=['group', 'operator', 'opening_year', 'status'])], axis=1)
dcF['hyperscaler'] = hyper
dcF['status_basis'] = basis
dcF.to_csv(os.path.join(OUT, 'c2_datacenter_features.csv'), index=False)

# ---- sensitivity: substation records, grouping into sites, weighting by footprint area ----
# Area = ground area of the mapped polygons, not floor area. OSM: outline of a building or campus (02b).
# IM3 only: the atlas's 'sqft', the surface of the facility polygon. Areas of merged polygons are added.
# Point records have no area, left out of the weighted median (n_with_footprint_area).
from sklearn.cluster import DBSCAN
sa = gpd.read_file(os.path.join(PROC, 'substations.gpkg'), ignore_geometry=True); sa = sa[~sa.STATE.isin(CONUS_EXCL)]
live = sa.STATUS == 'IN SERVICE'; v230 = sa.MAX_VOLT >= 230; nov = sa.MAX_VOLT.isna()
SUBS = {'in service, 230 kV or more (baseline)': sa[live & v230],
        'any status, 230 kV or more': sa[v230],
        'in service, 230 kV or more, plus records with no voltage and three or more lines': sa[live & (v230 | (nov & (sa.LINES >= 3)))],
        'in service, 230 kV or more, plus every record with no voltage (upper bound)': sa[live & (v230 | nov)]}
def wmed(x, w=None):
    x = np.asarray(x, float); w = np.ones(len(x)) if w is None else np.asarray(w, float); o = np.argsort(x); c = np.cumsum(w[o]); return x[o][np.searchsorted(c, c[-1] / 2)]
xy = np.c_[gpd.GeoSeries(gpd.points_from_xy(dc.lon, dc.lat), crs=4326).to_crs(5070).x, gpd.GeoSeries(gpd.points_from_xy(dc.lon, dc.lat), crs=4326).to_crs(5070).y]
area = dc.footprint_sqft_sum.fillna(dc.footprint_sqft_max).values
def sites(r_m):
    """Data-centre records closer than r_m to one another (chained) = one site at their mean position"""
    lab = DBSCAN(eps=r_m, min_samples=1).fit(xy).labels_
    d = pd.DataFrame({'lab': lab, 'lat': dc.lat.values, 'lon': dc.lon.values, 'area': area}).groupby('lab').agg(lat=('lat', 'mean'), lon=('lon', 'mean'), area=('area', 'sum'), n=('lat', 'size'))
    return d
sens = []
for sname, sub in SUBS.items():
    t = tree(sub.lat.values, sub.lon.values); dt = nearest_km(t, tr.plat.values, tr.plon.values)[0][:, 0]
    for gname, d in [('records as merged (150 to 500 m rule)', pd.DataFrame({'lat': dc.lat.values, 'lon': dc.lon.values, 'area': area, 'n': 1})),
                     ('sites: records within 1 km merged', sites(1000)), ('sites: records within 2 km merged', sites(2000))]:
        if sname != list(SUBS)[0] and not gname.startswith('records'): continue
        dd = nearest_km(t, d.lat.values, d.lon.values)[0][:, 0]; ok = d.area.notna().values & (d.area.values > 0)
        sens.append(dict(substations=sname, n_substations=len(sub), data_centres=gname, n_sites=len(d), dc_median_km=wmed(dd), dc_share_within_10km=float(np.mean(dd <= 10)),
                         dc_median_km_weighted_by_footprint_area=wmed(dd[ok], d.area.values[ok]), n_with_footprint_area=int(ok.sum()),
                         residents_median_km=wmed(dt, POP), residents_share_within_10km=float(np.average(dt <= 10, weights=POP))))
SENS = pd.DataFrame(sens); SENS.to_csv(os.path.join(OUT, 'c2_datacenter_sensitivity.csv'), index=False)

# data centres against tracts in the same decile of population within 25 km
tr_dec = pd.qcut(np.log1p(F_tr.pop_within_25km), 10, labels=False, duplicates='drop')
edges = np.quantile(np.log1p(F_tr.pop_within_25km), np.linspace(0, 1, 11))
dc_dec = np.clip(np.searchsorted(edges, np.log1p(F_dc.pop_within_25km), side='right') - 1, 0, 9)
mrows = []
for k in range(10):
    a = F_dc[dc_dec == k]; b = F_tr[tr_dec == k]
    if len(a) == 0 or len(b) == 0: continue
    for c in ['d_plant100', 'd_sub230', 'd_sub345', 'd_retired_coal', 'gw_within_50km']:
        mrows.append(dict(decile=k, var=c, n_dc=len(a), dc=a[c].median(), load=np.average(b[c], weights=b.w)))
M = pd.DataFrame(mrows); M.to_csv(os.path.join(OUT, 'c2_matched_by_density_decile.csv'), index=False)

# on-site generation at data-processing facilities (EIA-860 primary purpose NAICS 518)
p25 = pd.read_excel(os.path.join(RAW, 'eia860_2025', '2___Plant_Y2025.xlsx'), skiprows=1)
naics = p25[p25['Primary Purpose (NAICS Code)'].astype(str).str.startswith('518', na=False)][['Plant Code', 'Plant Name', 'State', 'Latitude', 'Longitude', 'Primary Purpose (NAICS Code)']]
gn = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
naics_g = gn[gn.plant_id.isin(naics['Plant Code'].astype(int))]
naics_g.to_csv(os.path.join(OUT, 'c2_naics518_onsite_generators.csv'), index=False)
print('NAICS 518 plants:', len(naics), 'generators', len(naics_g), 'MW', naics_g[naics_g.status_class.isin(['operable', 'proposed'])].groupby('status_class').cap_mw.sum().to_dict())
print(naics_g.groupby(['status_class', 'fuel']).cap_mw.sum())

# co-location cases
cc = pd.read_csv(os.path.join(PROC, 'colocation_cases.csv'))
Fc = features(cc.lat.values, cc.lon.values)
cc = pd.concat([cc, Fc], axis=1); cc.to_csv(os.path.join(OUT, 'c2_colocation_case_features.csv'), index=False)

# ===================== queue: where is FUTURE generation heading? =====================
cnt = gpd.read_file(os.path.join(PROC, 'counties_2020.gpkg')).to_crs(4326)
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
cen['fips'] = cen.STATEFP + cen.COUNTYFP
cen = cen[~cen.STATEFP.isin(['02', '15', '72'])]
cF = features(cen.LATITUDE.values, cen.LONGITUDE.values); cF['fips'] = cen.fips.values
q = pd.read_csv(os.path.join(PROC, 'lbnl_queue_thru2025.csv'), dtype={'q_id': str})
q['fips'] = pd.to_numeric(q.fips_code, errors='coerce').dropna().astype(int).astype(str).str.zfill(5).reindex(q.index)
q['mw'] = q[['mw_1', 'mw_2', 'mw_3']].apply(pd.to_numeric, errors='coerce').fillna(0).sum(axis=1)
tmap = {'Solar': 'solar', 'Wind': 'wind', 'Offshore Wind': 'offshore wind', 'Battery': 'storage', 'Solar+Battery': 'solar+storage',
        'Gas': 'gas', 'Gas+Oil': 'gas', 'Nuclear': 'nuclear', 'Coal': 'coal', 'Hydro': 'hydro', 'Wind+Battery': 'wind', 'Other Storage': 'storage'}
q['qfuel'] = q.type_clean.map(tmap).fillna('other')
q = q.merge(cF, on='fips', how='inner')
# fleet measured the same way (plant -> its county centroid)
gpts = gpd.GeoDataFrame(plants, geometry=gpd.points_from_xy(plants.lon, plants.lat), crs=4326)
gj = gpd.sjoin(gpts, cnt[['GEOID', 'geometry']] if 'GEOID' in cnt else cnt.rename(columns={'fips': 'GEOID'})[['GEOID', 'geometry']], how='left', predicate='within')
gj = gj.merge(cF, left_on='GEOID', right_on='fips', how='inner', suffixes=('', '_c'))
qrows = []
for (st, fu), s in q[q.q_status.isin(['active', 'operational', 'withdrawn'])].groupby(['q_status', 'qfuel']):
    if s.mw.sum() < 1000: continue
    qrows.append(dict(status=st, fuel=fu, gw=s.mw.sum() / 1000, n=len(s),
                      pop25_share=np.average(s.pop_within_25km_share, weights=s.mw), d_ua=np.average(s.d_ua, weights=s.mw),
                      d_sub345=np.average(s.d_sub345, weights=s.mw), share_county_in_ua=np.average(s.d_ua <= 0, weights=s.mw)))
for fu, s in gj.groupby('main_fuel'):
    qrows.append(dict(status='operating fleet 2025 (county-centroid method)', fuel=fu, gw=s.cap.sum() / 1000, n=len(s),
                      pop25_share=np.average(s.pop_within_25km_share, weights=s.cap), d_ua=np.average(s.d_ua, weights=s.cap),
                      d_sub345=np.average(s.d_sub345, weights=s.cap), share_county_in_ua=np.average(s.d_ua <= 0, weights=s.cap)))
s = gj
qrows.append(dict(status='operating fleet 2025 (county-centroid method)', fuel='all', gw=s.cap.sum() / 1000, n=len(s),
                  pop25_share=np.average(s.pop_within_25km_share, weights=s.cap), d_ua=np.average(s.d_ua, weights=s.cap),
                  d_sub345=np.average(s.d_sub345, weights=s.cap), share_county_in_ua=np.average(s.d_ua <= 0, weights=s.cap)))
for st in ['active', 'operational']:
    s = q[q.q_status == st]
    qrows.append(dict(status=st, fuel='all', gw=s.mw.sum() / 1000, n=len(s), pop25_share=np.average(s.pop_within_25km_share, weights=s.mw),
                      d_ua=np.average(s.d_ua, weights=s.mw), d_sub345=np.average(s.d_sub345, weights=s.mw), share_county_in_ua=np.average(s.d_ua <= 0, weights=s.mw)))
Q = pd.DataFrame(qrows); Q.to_csv(os.path.join(OUT, 'c1_queue_vs_fleet.csv'), index=False)
# share of the queue in very large counties, where a centroid says little
akm = cnt.set_index('fips').aland_km2 if 'fips' in cnt else cnt.set_index('GEOID').aland_km2
q['county_km2'] = q.fips.map(akm); gj['county_km2'] = gj.GEOID.map(akm); lc = []
for name, s_, w_ in [('active queue', q[q.q_status == 'active'], 'mw'), ('operational (queue records)', q[q.q_status == 'operational'], 'mw'), ('operating fleet 2025 (county-centroid method)', gj, 'cap')]:
    small = s_[s_.county_km2 <= 5000]
    lc.append(dict(group=name, gw=s_[w_].sum() / 1000, share_of_capacity_in_counties_over_5000_km2=float(s_.loc[s_.county_km2 > 5000, w_].sum() / s_[w_].sum()),
                   d_ua_all_counties=np.average(s_.d_ua, weights=s_[w_]), d_ua_counties_up_to_5000_km2=np.average(small.d_ua, weights=small[w_]),
                   pop25_share_all=np.average(s_.pop_within_25km_share, weights=s_[w_]), pop25_share_counties_up_to_5000_km2=np.average(small.pop_within_25km_share, weights=small[w_])))
pd.DataFrame(lc).to_csv(os.path.join(OUT, 'c1_queue_large_counties.csv'), index=False)
# EIA-860M planned (point locations) as a second source
pm = gpd.read_file(os.path.join(PROC, 'eia860m_planned.gpkg'))
pm = pm[~pm.plant_state.isin(CONUS_EXCL) & pm.lat.notna()]
Fp = features(pm.lat.values, pm.lon.values)
pm['fuel'] = [ {'SUN': 'solar', 'WND': 'wind', 'MWH': 'storage', 'NG': 'gas', 'NUC': 'nuclear', 'WAT': 'hydro'}.get(e, 'other') for e in pm.energy_source_code]
P2 = []
for fu, idx in pm.groupby('fuel').groups.items():
    s = Fp.loc[pm.index.get_indexer(idx)]; w = pm.loc[idx, 'nameplate_capacity_mw'].values
    P2.append(dict(fuel=fu, gw=w.sum() / 1000, d_ua=np.average(s.d_ua, weights=w), pop25_share=np.average(s.pop_within_25km_share, weights=w),
                   d_sub345=np.average(s.d_sub345, weights=w), d_plant100=np.average(s.d_plant100, weights=w)))
w = pm.nameplate_capacity_mw.values
P2.append(dict(fuel='all', gw=w.sum() / 1000, d_ua=np.average(Fp.d_ua, weights=w), pop25_share=np.average(Fp.pop_within_25km_share, weights=w),
               d_sub345=np.average(Fp.d_sub345, weights=w), d_plant100=np.average(Fp.d_plant100, weights=w)))
pd.DataFrame(P2).to_csv(os.path.join(OUT, 'c1_eia860m_planned_metrics.csv'), index=False)

pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(S[['group', 'n', 'd_plant100', 'd_plant100_median', 'd_sub230_median', 'd_sub345_median', 'd_retired_coal_median', 'gw_within_50km', 'pop_within_25km_median', 'd_ua_median', 'share_inside_ua']].round(2).to_string())
print(M.pivot(index='decile', columns='var', values=['dc', 'load']).round(1).to_string())
print(Q.round(3).to_string()); print(pd.DataFrame(P2).round(3).to_string())
print(cc[['case', 'd_sub345', 'pop_within_25km', 'd_ua']].round(1).to_string())
print(SENS.round(2).to_string()); print(pd.DataFrame(lc).round(3).to_string())
