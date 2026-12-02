"""Retired coal plant sites from EIA-860 2025: plants with >=1 retired coal generator and no operable
coal generator. Coordinates from 2___Plant_Y2025; if a plant is absent there (fully retired plants
drop out of the plant file), fall back to the most recent earlier EIA-860 plant file that lists it."""
import geopandas as gpd, pandas as pd, pathlib
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT_PATH  # project folder: set once in paths.py
RAW = ROOT_PATH / "data_raw"; OUT = ROOT_PATH / "data_processed"
COAL = {"BIT", "SUB", "LIG", "RC", "ANT", "WC", "SC"}
G = RAW / "eia860_2025" / "3_1_Generator_Y2025.xlsx"
op = pd.read_excel(G, sheet_name="Operable", skiprows=1)
rc = pd.read_excel(G, sheet_name="Retired and Canceled", skiprows=1); rc["gen_source"] = "EIA-860 2025"
# Supplement: plants whose generators were retired long ago drop out of the 2025 frame. Add retired coal
# generators reported in earlier EIA-860 vintages for plants NOT present anywhere in the 2025 file.
plants_2025 = set(pd.to_numeric(pd.concat([op["Plant Code"], rc["Plant Code"]]), errors="coerce"))
extra = []
for y in ["2024", "2022", "2019", "2016", "2013"]:
    h = pd.read_excel(RAW / "eia860_hist" / f"e{y}" / f"3_1_Generator_Y{y}.xlsx", sheet_name="Retired and Canceled", skiprows=1)
    h["Plant Code"] = pd.to_numeric(h["Plant Code"], errors="coerce")
    h = h[~h["Plant Code"].isin(plants_2025)]; h["gen_source"] = f"EIA-860 {y}"
    extra.append(h)
extra = pd.concat(extra).drop_duplicates(["Plant Code", "Generator ID"], keep="first")  # newest vintage first
rc = pd.concat([rc, extra[[c for c in rc.columns if c in extra.columns]]], ignore_index=True)
for d in (op, rc): d["Plant Code"] = pd.to_numeric(d["Plant Code"], errors="coerce")
print("Retired/Canceled status values:", rc["Status"].value_counts().to_dict())
ret = rc[rc["Energy Source 1"].isin(COAL) & (rc["Status"] == "RE")].copy()
op_coal_plants = set(op.loc[op["Energy Source 1"].isin(COAL), "Plant Code"])
ret = ret[~ret["Plant Code"].isin(op_coal_plants)]
ret["Nameplate Capacity (MW)"] = pd.to_numeric(ret["Nameplate Capacity (MW)"], errors="coerce")
ret["Retirement Year"] = pd.to_numeric(ret["Retirement Year"], errors="coerce")
agg = ret.groupby("Plant Code").agg(plant_name=("Plant Name", "first"), state=("State", "first"), county=("County", "first"),
    utility_name=("Utility Name", "first"), retired_coal_mw=("Nameplate Capacity (MW)", "sum"),
    n_retired_coal_gens=("Generator ID", "size"), first_retirement_year=("Retirement Year", "min"),
    last_retirement_year=("Retirement Year", "max"), coal_fuels=("Energy Source 1", lambda s: ",".join(sorted(set(s)))),
    gen_source=("gen_source", "first")).reset_index()
agg["in_eia860_2025"] = agg["gen_source"].eq("EIA-860 2025")
# other operable generation remaining at the site (e.g. repowered to gas)
o = op.copy(); o["Nameplate Capacity (MW)"] = pd.to_numeric(o["Nameplate Capacity (MW)"], errors="coerce")
oth = o.groupby("Plant Code").agg(operable_other_mw=("Nameplate Capacity (MW)", "sum"),
    operable_other_fuels=("Energy Source 1", lambda s: ",".join(sorted(set(map(str, s)))))).reset_index()
agg = agg.merge(oth, on="Plant Code", how="left"); agg["operable_other_mw"] = agg["operable_other_mw"].fillna(0)
# coordinates
plant_files = [("2025", RAW / "eia860_2025" / "2___Plant_Y2025.xlsx")] + [
    (y, RAW / "eia860_hist" / f"e{y}" / f"2___Plant_Y{y}.xlsx") for y in ["2024", "2022", "2019", "2016", "2013"]]
agg["lat"] = pd.NA; agg["lon"] = pd.NA; agg["coord_source"] = pd.NA
for y, pf in plant_files:
    pl = pd.read_excel(pf, skiprows=1, usecols=["Plant Code", "Latitude", "Longitude"])
    pl["Plant Code"] = pd.to_numeric(pl["Plant Code"], errors="coerce")
    pl["Latitude"] = pd.to_numeric(pl["Latitude"], errors="coerce"); pl["Longitude"] = pd.to_numeric(pl["Longitude"], errors="coerce")
    pl = pl.dropna().drop_duplicates("Plant Code").set_index("Plant Code")
    need = agg["lat"].isna() & agg["Plant Code"].isin(pl.index)
    agg.loc[need, "lat"] = agg.loc[need, "Plant Code"].map(pl["Latitude"])
    agg.loc[need, "lon"] = agg.loc[need, "Plant Code"].map(pl["Longitude"])
    agg.loc[need, "coord_source"] = f"EIA-860 {y} plant file"
    print(y, "filled", int(need.sum()))
agg = agg.rename(columns={"Plant Code": "plant_code"})
miss = agg["lat"].isna(); print("plants", len(agg), "no coords", int(miss.sum()), agg.loc[miss, ["plant_code", "plant_name", "state"]].to_dict("records")[:20])
agg["lat"] = agg["lat"].astype(float); agg["lon"] = agg["lon"].astype(float)
agg.to_csv(OUT / "retired_coal_sites_all.csv", index=False)
g = gpd.GeoDataFrame(agg[~miss], geometry=gpd.points_from_xy(agg.loc[~miss, "lon"], agg.loc[~miss, "lat"]), crs=4326).to_crs(5070)
g.to_file(OUT / "retired_coal_sites.gpkg", layer="retired_coal_sites", driver="GPKG")
print("written", len(g), "MW", round(g.retired_coal_mw.sum()), "retire yr range", g.last_retirement_year.min(), g.last_retirement_year.max(),
      "with other operable gen", int((g.operable_other_mw > 0).sum()))
