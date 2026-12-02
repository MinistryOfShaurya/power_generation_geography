"""02c_datacenters_merge_im3.py -- merge the PNNL IM3 Open Source Data Center Atlas (v2026.11.02, OSM-derived,
supplied by Shaurya as qxpk8-yae09.zip) with this project's own OSM + Wikidata extract.
Input:  data_raw/im3/qxpk8-yae09/im3_open_source_data_center_atlas_v2026.11.02/*.csv
        data_processed/data_centers_osm_wikidata.gpkg (copy of the 02b output)
Rules:  (1) IM3 rows are collapsed to one record per OSM id (county-straddling duplicates); (2) an IM3 record and an
        own-extract record are the same facility if they share the OSM id, or lie within 500 m with matching
        operator or name, or lie within 150 m; (3) remaining IM3 campus/building/point records within 500 m with the
        same operator are merged (IM3 keeps overlapping campus and building footprints).
Output: data_processed/data_centers.gpkg layer 'data_centers' (same schema as before + in_im3, in_own, im3_type, im3_sqft)."""
import os, re, sys, shutil
import numpy as np, pandas as pd, geopandas as gpd
sys.path.insert(0, os.path.dirname(__file__)); from common import RAW, PROC

src = os.path.join(PROC, 'data_centers_osm_wikidata.gpkg')
_cur = os.path.join(PROC, 'data_centers.gpkg')
if os.path.exists(_cur) and 'in_im3' not in gpd.read_file(_cur, layer='data_centers', rows=1).columns:
    shutil.copy(_cur, src)   # fresh 02b output: keep it as the own-extract input
own = gpd.read_file(src, layer='data_centers').to_crs(5070)
own['osm_num'] = own.member_ids.fillna(own.id).astype(str).str.findall(r'osm_(?:node|way|relation)_(\d+)')
im = pd.read_csv(os.path.join(RAW, 'im3', 'qxpk8-yae09', 'im3_open_source_data_center_atlas_v2026.11.02', 'im3_open_source_data_center_atlas_v2026.11.02.csv'))
n_raw = len(im)
im = im.sort_values('sqft', ascending=False).drop_duplicates('id')
im = gpd.GeoDataFrame(im, geometry=gpd.points_from_xy(im.lon, im.lat), crs=4326).to_crs(5070)
def norm(s):
    if not isinstance(s, str) or not s.strip(): return None
    s = re.sub(r'[^a-z0-9 ]', ' ', s.lower()); s = re.sub(r'\b(inc|llc|corp|corporation|company|co|ltd|data ?cent(er|re)s?|campus|the)\b', ' ', s)
    return re.sub(r'\s+', ' ', s).strip() or None
def same(a, b): return isinstance(a, str) and isinstance(b, str) and (a == b or (len(a) >= 4 and len(b) >= 4 and (a in b or b in a)))
im['n_op'] = im.operator.map(norm); im['n_nm'] = im.name.map(norm)
own['n_op'] = own.operator.map(norm); own['n_nm'] = own.name.map(norm)
# (3) collapse IM3 overlapping campus/building/points
parent = list(range(len(im)))
def find(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
pts = im.geometry.reset_index(drop=True); imr = im.reset_index(drop=True)
pairs = gpd.sjoin(gpd.GeoDataFrame(geometry=pts.buffer(500), crs=5070), gpd.GeoDataFrame(geometry=pts, crs=5070), predicate='intersects')
for i, j in zip(pairs.index, pairs.index_right):
    if i >= j: continue
    a, b = imr.iloc[i], imr.iloc[j]
    if same(a.n_op, b.n_op) or same(a.n_nm, b.n_nm) or a.geometry.distance(b.geometry) < 150:
        ri, rj = find(i), find(j)
        if ri != rj: parent[rj] = ri
imr['cl'] = [find(i) for i in range(len(imr))]
im1 = imr.sort_values('sqft', ascending=False).groupby('cl').agg(im3_id=('id', lambda s: ';'.join(map(str, s))), name=('name', 'first'), operator=('operator', 'first'),
        im3_type=('type', 'first'), im3_sqft=('sqft', 'max'), n_op=('n_op', 'first'), n_nm=('n_nm', 'first'), geometry=('geometry', 'first')).reset_index(drop=True)
im1 = gpd.GeoDataFrame(im1, geometry='geometry', crs=5070)
# (2) match to own extract
own_ids = {}
for k, ids in enumerate(own.osm_num):
    for x in ids: own_ids[x] = k
match = {}
for i, r in im1.iterrows():
    hit = [own_ids[x] for x in r.im3_id.split(';') if x in own_ids]
    if hit: match[i] = hit[0]; continue
    d = own.geometry.distance(r.geometry); j = int(d.idxmin())
    if d[j] < 150 or (d[j] < 500 and (same(r.n_op, own.n_op[j]) or same(r.n_nm, own.n_nm[j]))): match[i] = j
own['in_own'] = True; own['in_im3'] = False; own['im3_type'] = None; own['im3_sqft'] = np.nan
for i, j in match.items():
    own.loc[j, 'in_im3'] = True; own.loc[j, 'im3_type'] = im1.im3_type[i]; own.loc[j, 'im3_sqft'] = im1.im3_sqft[i]
new = im1.drop(index=list(match)).copy()
new = gpd.GeoDataFrame({'id': 'im3_' + new.im3_id.str.split(';').str[0], 'name': new.name, 'operator': new.operator, 'opening_year': np.nan,
                        'it_power_mw': np.nan, 'input_power_mw': np.nan, 'footprint_sqft_max': new.im3_sqft, 'footprint_sqft_sum': new.im3_sqft,
                        'status': 'operating', 'n_records': 1, 'sources': 'IM3', 'member_ids': new.im3_id, 'in_own': False, 'in_im3': True,
                        'im3_type': new.im3_type, 'im3_sqft': new.im3_sqft}, geometry=new.geometry, crs=5070)
own['sources'] = np.where(own.in_im3, own.sources + ';IM3', own.sources)
cols = [c for c in new.columns if c != 'geometry']
out = pd.concat([own[cols + ['geometry']], new], ignore_index=True)
out = gpd.GeoDataFrame(out, geometry='geometry', crs=5070)
ll = out.to_crs(4326); out['lon'] = ll.geometry.x; out['lat'] = ll.geometry.y
out.to_file(os.path.join(PROC, 'data_centers.gpkg'), layer='data_centers', driver='GPKG')
summ = dict(im3_raw_rows=n_raw, im3_unique_osm_ids=len(im), im3_facilities_after_collapse=len(im1), matched_to_own=len(match),
            im3_only_added=len(new), own_only=int((~out.in_im3).sum()), merged_total=len(out))
pd.Series(summ).to_csv(os.path.join(PROC, 'data_centers_merge_summary.csv')); print(summ)
