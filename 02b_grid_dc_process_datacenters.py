"""
Build data_centers.gpkg from OpenStreetMap (Overpass extract) + Wikidata

Records within 500 m with a matching operator or name are merged. Area = the OSM footprint (sq ft), not floor area.
Status is 'operating' unless tagged construction or proposed, or opening after 2026. For most records that is an
assumption, status_basis says which ones have an opening date and which have no status information.
All records of the US extract are kept (Hawaii and Puerto Rico too), 04 restricts to the contiguous states.
"""
import json, re, pathlib, datetime
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import polygonize, unary_union
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT_PATH
RAW = ROOT_PATH / "data_raw"; OUT = ROOT_PATH / "data_processed"
SQFT_PER_M2 = 10.7639104
DATED, NO_BASIS = "opening date on record", "no status information: assumed operating"
osm = json.load(open(RAW / "osm" / "osm_datacenters_us_geom.json"))
def ring(geom): return [(p["lon"], p["lat"]) for p in geom]
rows = []
for e in osm["elements"]:
    t = e.get("tags", {}); g = None
    if e["type"] == "node": g = Point(e["lon"], e["lat"])
    elif e["type"] == "way":
        pts = ring(e["geometry"])
        g = Polygon(pts) if len(pts) >= 4 and pts[0] == pts[-1] else LineString(pts)
    else:  # relation multipolygon -> polygonize the outer member ways
        lines = [LineString(ring(m["geometry"])) for m in e.get("members", []) if m.get("type") == "way" and m.get("role", "outer") in ("outer", "") and len(m.get("geometry", [])) > 1]
        polys = list(polygonize(unary_union(lines))) if lines else []
        g = unary_union(polys) if polys else None
    if g is None: continue
    def num(v):
        m = re.search(r"([\d.]+)\s*(k?W|MW|GW)?", v or "", re.I)
        if not m: return np.nan
        x = float(m.group(1)); u = (m.group(2) or "MW").upper()
        return x / 1000 if u == "KW" else x * 1000 if u == "GW" else x / 1e6 if u == "W" else x
    sd = t.get("start_date", ""); yr = re.match(r"(\d{4})", sd)
    status = "operating"
    if t.get("building") == "construction" or "construction" in t or t.get("landuse") == "construction": status = "under_construction"
    if any(k.startswith("proposed") for k in t) or t.get("building") == "proposed": status = "planned"
    basis = "construction or proposed tag" if status != "operating" else (DATED if yr else NO_BASIS)
    if yr and int(yr.group(1)) > 2026:
        if status == "operating": basis = "opening date after 2026"
        status = "planned"
    rows.append(dict(id=f"osm_{e['type']}_{e['id']}", name=t.get("name"), operator=t.get("operator") or t.get("owner"),
        opening_year=float(yr.group(1)) if yr else np.nan, it_power_mw=num(t.get("it_power")) if t.get("it_power") else np.nan,
        input_power_mw=num(t.get("input:electricity")) if t.get("input:electricity") else np.nan,
        osm_building=t.get("building"), osm_telecom=t.get("telecom"), status=status, status_basis=basis, source="OSM", geometry=g))
osm_df = gpd.GeoDataFrame(rows, crs=4326)
wd = json.load(open(RAW / "wikidata" / "wikidata_datacenters_us.json"))["results"]["bindings"]
wrows = {}
for b in wd:
    m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", b["coord"]["value"]); qid = b["item"]["value"].rsplit("/", 1)[-1]
    if not m or qid in wrows: continue
    inc = b.get("inception", {}).get("value", "")
    wrows[qid] = dict(id=f"wikidata_{qid}", name=b["itemLabel"]["value"], operator=b.get("operatorLabel", {}).get("value"),
        opening_year=float(inc[:4]) if re.match(r"\d{4}", inc) else np.nan, it_power_mw=np.nan, input_power_mw=np.nan,
        osm_building=None, osm_telecom=None, status="operating", status_basis=DATED if re.match(r"\d{4}", inc) else NO_BASIS,
        source="Wikidata", geometry=Point(float(m.group(1)), float(m.group(2))))
dc = pd.concat([osm_df, gpd.GeoDataFrame(list(wrows.values()), crs=4326)], ignore_index=True)
dc = gpd.GeoDataFrame(dc, geometry="geometry", crs=4326).to_crs(5070)
dc["geom_type"] = dc.geom_type
dc["footprint_sqft"] = np.where(dc.geom_type.isin(["Polygon", "MultiPolygon"]), dc.area * SQFT_PER_M2, np.nan)
pts = dc.geometry.representative_point()
dc["x"], dc["y"] = pts.x, pts.y
def norm(s):
    if not isinstance(s, str) or not s.strip(): return None
    s = re.sub(r"[^a-z0-9 ]", " ", s.lower())
    s = re.sub(r"\b(inc|llc|corp|corporation|company|co|ltd|data ?cent(er|re)s?|campus|the)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip() or None
dc["n_op"] = dc["operator"].map(norm); dc["n_nm"] = dc["name"].map(norm)
# union-find within 500 m
parent = list(range(len(dc)))
def find(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
sidx = gpd.GeoSeries(gpd.points_from_xy(dc.x, dc.y), crs=5070)
pairs = gpd.sjoin(gpd.GeoDataFrame(geometry=sidx.buffer(500)), gpd.GeoDataFrame(geometry=sidx), predicate="intersects")
def same(a, b):
    if not isinstance(a, str) or not isinstance(b, str): return False
    return (a == b or (len(a) >= 4 and len(b) >= 4 and (a in b or b in a)))
nmerge = 0
for i, j in zip(pairs.index, pairs["index_right"]):
    if i >= j: continue
    a, b = dc.iloc[i], dc.iloc[j]
    if same(a.n_op, b.n_op) or same(a.n_nm, b.n_nm):
        ri, rj = find(i), find(j)
        if ri != rj: parent[rj] = ri; nmerge += 1
dc["cluster"] = [find(i) for i in range(len(dc))]
def first(s): s = s.dropna(); return s.iloc[0] if len(s) else None
def pick(g):
    g = g.sort_values("footprint_sqft", ascending=False, na_position="last")   # largest polygon (campus) first
    st = "operating" if (g.status == "operating").any() else ("under_construction" if (g.status == "under_construction").any() else "planned")
    basis = g.status_basis[g.status == st]  # basis of the members that give the facility its status
    basis = DATED if (basis == DATED).any() else basis.iloc[0]
    return pd.Series(dict(id="dc_" + g.id.iloc[0], name=first(g.name), operator=first(g.operator), x=g.x.iloc[0], y=g.y.iloc[0],
        opening_year=g.opening_year.min(), it_power_mw=g.it_power_mw.max(), input_power_mw=g.input_power_mw.max(),
        footprint_sqft_max=g.footprint_sqft.max(), footprint_sqft_sum=g.footprint_sqft.sum(min_count=1),
        status=st, status_basis=basis, n_records=len(g), sources=";".join(sorted(set(g.source))), member_ids=";".join(g.id)))
out = dc.groupby("cluster", sort=False).apply(pick).reset_index(drop=True)
out = gpd.GeoDataFrame(out, geometry=gpd.points_from_xy(out.x, out.y), crs=5070)
ll = out.to_crs(4326); out["lon"] = ll.geometry.x; out["lat"] = ll.geometry.y
out = out.drop(columns=["x", "y"])
# no geographic filter here (see 04)
out.to_file(OUT / "data_centers.gpkg", layer="data_centers", driver="GPKG")
raw = dc.drop(columns=["n_op", "n_nm", "x", "y"])
raw.to_file(OUT / "data_centers.gpkg", layer="raw_records_with_footprints", driver="GPKG")
print("raw records", len(dc), "(OSM", len(osm_df), ", Wikidata", len(wrows), ") merges", nmerge, "-> facilities", len(out))
print(out.status.value_counts().to_dict(), out.sources.value_counts().to_dict())
print("with name", int(out.name.notna().sum()), "operator", int(out.operator.notna().sum()), "opening_year", int(out.opening_year.notna().sum()),
      "it_power", int(out.it_power_mw.notna().sum()), "footprint", int(out.footprint_sqft_max.notna().sum()))
print("lon range", out.lon.min(), out.lon.max(), "lat", out.lat.min(), out.lat.max())
print("status basis:", out.groupby(["status", "status_basis"]).size().to_dict())
