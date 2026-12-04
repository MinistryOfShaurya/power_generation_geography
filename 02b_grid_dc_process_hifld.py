"""Process raw HIFLD substations / transmission lines GeoJSON -> GeoPackages in EPSG:5070."""
import geopandas as gpd, numpy as np, pandas as pd, pathlib
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT_PATH  # project folder: set once in paths.py
RAW = ROOT_PATH / "data_raw" / "hifld"; OUT = ROOT_PATH / "data_processed"; OUT.mkdir(exist_ok=True)
# --- substations
s = gpd.read_file(RAW / "substations.geojson")
s = s.set_crs(4326, allow_override=True)
keep = ["ID","NAME","CITY","STATE","COUNTY","COUNTYFIPS","TYPE","STATUS","LINES","MAX_VOLT","MIN_VOLT","MAX_INFER","MIN_INFER","SOURCE","SOURCEDATE","VAL_METHOD","VAL_DATE","LATITUDE","LONGITUDE"]
s = s[[c for c in keep if c in s.columns] + ["geometry"]].copy()
for c in ["MAX_VOLT","MIN_VOLT","LINES"]:
    s[c] = pd.to_numeric(s[c], errors="coerce")
    s.loc[s[c] < 0, c] = np.nan   # HIFLD uses -999999 for 'not available'
s["lon"] = s.geometry.x; s["lat"] = s.geometry.y
s = s.to_crs(5070)
s.to_file(OUT / "substations.gpkg", layer="substations", driver="GPKG")
# high-voltage set: substations in service with a recorded maximum voltage of 230 kV or more. Records that are proposed, under
# construction, inactive or of unknown status are left out; the sensitivity to that and to the records with no voltage is in 04.
hv = s[(s["MAX_VOLT"] >= 230) & (s["STATUS"] == "IN SERVICE")].copy()
hv["ge345kv"] = hv["MAX_VOLT"] >= 345
hv.to_file(OUT / "substations_hv.gpkg", layer="substations_hv", driver="GPKG")
print("substations", len(s), "hv>=230", len(hv), ">=345", int(hv.ge345kv.sum()))
print(s["STATUS"].value_counts(dropna=False).to_dict()); print("MAX_VOLT missing", int(s.MAX_VOLT.isna().sum()))
# --- transmission lines
# The lines file is stored gzipped (it is over GitHub's 100 MB limit unzipped); either form is read.
_lines = RAW / "transmission_lines.geojson"
t = gpd.read_file(_lines if _lines.exists() else f"/vsigzip/{RAW / 'transmission_lines.geojson.gz'}").set_crs(4326, allow_override=True)
keep = ["ID","TYPE","STATUS","OWNER","VOLTAGE","VOLT_CLASS","INFERRED","SUB_1","SUB_2","SOURCE","SOURCEDATE","VAL_DATE"]
t = t[[c for c in keep if c in t.columns] + ["geometry"]].copy()
t["VOLTAGE"] = pd.to_numeric(t["VOLTAGE"], errors="coerce"); t.loc[t["VOLTAGE"] < 0, "VOLTAGE"] = np.nan
t = t[t.geometry.notna() & ~t.geometry.is_empty]
t = t.to_crs(5070); t["length_km"] = t.length / 1000
t.to_file(OUT / "transmission_lines.gpkg", layer="transmission_lines", driver="GPKG")
print("lines", len(t), t["VOLT_CLASS"].value_counts(dropna=False).to_dict(), t["STATUS"].value_counts(dropna=False).to_dict())
