#!/usr/bin/env python3
"""02a_socio_rucc.py

USDA ERS Rural-Urban Continuum Codes (RUCC) 1974, 1983, 1993, 2003, 2013, 2023
from https://www.ers.usda.gov/data-products/rural-urban-continuum-codes

Output: data_processed/county_rucc.csv (one row per FIPS as published by ERS,
wide by vintage) with fips2020 / harm_group from county_fips_crosswalk_to2020.csv.
Run:  python 02a_socio_rucc.py   (after 02a_socio_county_pop.py)
"""
import csv
import datetime as dt
from pathlib import Path

import pandas as pd
import requests

import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT_PATH  # project folder: set once in paths.py
ROOT = ROOT_PATH
RAW = ROOT / "data_raw" / "socio"
OUT = ROOT / "data_processed"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"}
ERS = "https://www.ers.usda.gov/media"
FILES = {
    "2023": "5767/2023-rural-urban-continuum-codes.xlsx",
    "2023csv": "5768/2023-rural-urban-continuum-codes.csv",
    "2013": "5769/2013-rural-urban-continuum-codes.xls",
    "2003": "5770/2003-rural-urban-continuum-codes.xls",
    "1993": "5772/1993-rural-urban-continuum-codes.xls",
    "1983_1993": "5773/1983-and-1993-rural-urban-continuum-codes.xls",
    "1974": "5774/1974-rural-urban-continuum-codes.xls",
}


def dl(url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    with requests.get(url, headers=UA, stream=True, timeout=600) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.rename(dest)
    log = RAW / "download_log.csv"
    new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["url", "file", "bytes", "downloaded_utc"])
        w.writerow([url, str(dest.relative_to(ROOT)), dest.stat().st_size,
                    dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")])
    return dest


def rd(p, cols):
    """cols: mapping from output name -> column position."""
    x = pd.read_excel(p, dtype=str)
    o = pd.DataFrame({k: x.iloc[:, v].str.strip() for k, v in cols.items()})
    o["fips"] = o.fips.str.zfill(5)
    return o[o.fips.str.match(r"^\d{5}$", na=False)]


def main():
    p = {k: dl(f"{ERS}/{v}", RAW / "rucc" / v.split("/", 1)[1]) for k, v in FILES.items()}
    a74 = rd(p["1974"], {"fips": 0, "state": 1, "name": 2, "rucc1974": 3})
    a8393 = rd(p["1983_1993"], {"fips": 0, "state": 1, "name": 2, "rucc1983": 3, "rucc1993_from8393file": 4})
    a93 = rd(p["1993"], {"fips": 0, "state": 1, "name": 2, "rucc1993": 3})
    a03 = rd(p["2003"], {"fips": 0, "state": 1, "name": 2, "rucc2003": 4})
    a13 = rd(p["2013"], {"fips": 0, "state": 1, "name": 2, "rucc2013": 4})
    a23 = rd(p["2023"], {"fips": 0, "state": 1, "name": 2, "rucc2023": 4})
    out = None
    for d in [a23, a13, a03, a93, a8393, a74]:
        out = d if out is None else out.merge(d, on="fips", how="outer", suffixes=("", "_y"))
        for c in ["state", "name"]:
            if f"{c}_y" in out:
                out[c] = out[c].fillna(out[f"{c}_y"])
                out = out.drop(columns=f"{c}_y")
    yrs = ["1974", "1983", "1993", "2003", "2013", "2023"]
    for y in yrs + ["1993_from8393file"]:
        out[f"rucc{y}"] = pd.to_numeric(out[f"rucc{y}"], errors="coerce").astype("Int64")
    mism = out.rucc1993.notna() & out.rucc1993_from8393file.notna() & (out.rucc1993 != out.rucc1993_from8393file)
    print("1993 code mismatches between the two ERS files:", int(mism.sum()))
    out["rucc1993"] = out.rucc1993.fillna(out.rucc1993_from8393file)
    out = out.drop(columns="rucc1993_from8393file")

    cw = pd.read_csv(OUT / "county_fips_crosswalk_to2020.csv", dtype=str)
    leg = pd.read_csv(OUT / "county_fips_legacy_direct_map.csv", dtype=str)
    direct = dict(zip(leg.legacy_fips, leg.fips))
    f2020 = set(cw.fips)
    out["fips2020"] = out.fips.map(lambda x: direct.get(x, x if x in f2020 else pd.NA))
    out["harm_group"] = out.fips2020.map(cw.set_index("fips").harm_group)
    out.loc[out.harm_group.isna() & out.fips.str.startswith("02", na=False), "harm_group"] = "G02-AK"
    out["note"] = ""
    out.loc[out.fips.str.match(r"^091[1-9]0$", na=False), "note"] = "CT planning region (RUCC 2023 only)"
    out.loc[out.fips.str.startswith("72", na=False), "note"] = "Puerto Rico"
    out.loc[out.fips.str[:2].isin(["60", "66", "69", "78"]), "note"] = "Island Area (AS/GU/MP/VI)"
    out.loc[(out.fips2020 != out.fips) & out.fips2020.notna(), "note"] = "legacy FIPS -> fips2020 (renamed/absorbed)"
    out.loc[out.fips2020.isna() & (out.note == ""), "note"] = "legacy unit, no single 2020 county"
    out = out[["fips", "state", "name"] + [f"rucc{y}" for y in yrs] + ["fips2020", "harm_group", "note"]]
    out = out.sort_values("fips")
    out.to_csv(OUT / "county_rucc.csv", index=False)
    print("rows", len(out))
    print(out[[f"rucc{y}" for y in yrs]].notna().sum())
    print(out.note.value_counts())


if __name__ == "__main__":
    main()
