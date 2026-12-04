#!/usr/bin/env python3
"""02a_socio_saipe.py

SAIPE county median household income and poverty (all ages) for every income year
Census has published (1989, 1993, 1995 and each year from 1997 to 2023), plus conversion
to 2023 dollars. The annual series lets the pre-opening test use the year before a plant opened.

Deflator: U.S. Census Bureau "Annual Index Value and Annual Percent Change in
Price Series Used to Adjust Historical Income Estimates: 1947 to 2024"
(P60-286 table, Dec 1999=100): R-CPI-U-RS for 1978-1999 spliced to C-CPI-U for
2000-2024 -- the series Census itself uses to express historical income in
constant dollars. The Census series is used
rather than BLS files because it is the one Census applies to its own income tables.
A pure R-CPI-U-RS column (Census P60-276 table, Dec 1977=100, ends 2021) is
also downloaded and reported in the README for reference.

Output: data_processed/county_saipe.csv, data_processed/saipe_deflators.csv
Run:  python 02a_socio_saipe.py   (after 02a_socio_county_pop.py)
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
SA = "https://www2.census.gov/programs-surveys/saipe"
YEARS = [1989, 1993, 1995] + list(range(1997, 2024))
LAYOUT_YEARS = [1989, 1993, 1995, 1999, 2009, 2019, 2023]   # layout notes kept for reference; the columns used are the same in every year
BASE = 2023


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


# fixed-width layout (identical for all years used; see *-estimate-layout.txt), 1-based inclusive
LAYOUT = {
    "st": (1, 2), "co": (4, 6),
    "pov_all_n": (8, 15), "pov_all_n_lb90": (17, 24), "pov_all_n_ub90": (26, 33),
    "pov_all_pct": (35, 38), "pov_all_pct_lb90": (40, 43), "pov_all_pct_ub90": (45, 48),
    "mhi": (134, 139), "mhi_lb90": (141, 146), "mhi_ub90": (148, 153),
    "name": (194, 238), "stabbr": (240, 241),
}


def read_saipe(p, year):
    cs = [(a - 1, b) for a, b in LAYOUT.values()]
    d = pd.read_fwf(p, colspecs=cs, names=list(LAYOUT), dtype=str, encoding="latin1")
    d = d[d.co.astype(int) != 0].copy()  # county records only
    d["fips"] = d.st.str.zfill(2) + d.co.str.zfill(3)
    for c in LAYOUT:
        if c not in ("st", "co", "name", "stabbr"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
    d["year"] = year
    return d.drop(columns=["st", "co"])


def main():
    sa = RAW / "saipe"
    files = {}
    for y in YEARS:
        yy = str(y)[2:]
        ext = "dat" if y < 2004 else "txt"
        files[y] = dl(f"{SA}/datasets/{y}/{y}-state-and-county/est{yy}all.{ext}", sa / f"est{yy}all.{ext}")
        if y in LAYOUT_YEARS:
            dl(f"{SA}/technical-documentation/file-layouts/state-county/{y}-estimate-layout.txt",
               sa / f"{y}-estimate-layout.txt")
    cpi_p = dl("https://www2.census.gov/programs-surveys/demo/tables/p60/286/annual-index-value_annual-percent-change.xls",
               RAW / "cpi" / "p60-286_annual-index-value_annual-percent-change.xls")
    rs_p = dl("https://www2.census.gov/programs-surveys/demo/tables/p60/276/R_CPI_U_RS.xlsx",
              RAW / "cpi" / "p60-276_R_CPI_U_RS.xlsx")

    cpi = pd.read_excel(cpi_p, header=None, usecols=[0, 1])
    cpi = cpi[pd.to_numeric(cpi[0], errors="coerce").notna()]
    cpi = pd.Series(cpi[1].astype(float).values, index=cpi[0].astype(int).values)
    rs = pd.read_excel(rs_p, header=None, usecols=[0, 1])
    rs = rs[pd.to_numeric(rs[0], errors="coerce").notna()]
    rs = pd.Series(rs[1].astype(float).values, index=rs[0].astype(int).values)
    defl = pd.DataFrame({"year": YEARS,
                         "census_splice_index_dec1999eq100": [cpi[y] for y in YEARS],
                         "r_cpi_u_rs_dec1977eq100": [rs.get(y) for y in YEARS]})
    defl["factor_to_2023usd"] = cpi[BASE] / defl.census_splice_index_dec1999eq100
    defl.to_csv(OUT / "saipe_deflators.csv", index=False)
    print(defl)

    d = pd.concat([read_saipe(files[y], y) for y in YEARS], ignore_index=True)
    d = d[~d.fips.str.startswith("72", na=False)]
    leg = pd.read_csv(OUT / "county_fips_legacy_direct_map.csv", dtype=str)
    cw = pd.read_csv(OUT / "county_fips_crosswalk_to2020.csv", dtype=str)
    direct = dict(zip(leg.legacy_fips, leg.fips))
    f2020 = set(cw.fips)
    d["fips2020"] = d.fips.map(lambda x: direct.get(x, x if x in f2020 else pd.NA))
    d["harm_group"] = d.fips2020.map(cw.set_index("fips").harm_group)
    d.loc[d.harm_group.isna() & d.fips.str.startswith("02", na=False), "harm_group"] = "G02-AK"
    n_target = d.dropna(subset=["fips2020"]).groupby(["year", "fips2020"]).fips.transform("size")
    d["fips_note"] = ""
    d.loc[d.fips != d.fips2020, "fips_note"] = "legacy FIPS renamed/absorbed (see county_fips_legacy_direct_map.csv)"
    d.loc[d.fips == "30113", "harm_group"] = d.loc[d.fips == "30113", "harm_group"].fillna(
        cw.set_index("fips").harm_group["30031"])
    d.loc[d.fips2020.isna(), "fips_note"] = "legacy unit with no single 2020 county (AK / Yellowstone NP); use harm_group"
    d.loc[d.fips.str.match(r"^091[1-9]0$", na=False), "fips_note"] = (
        "CT planning region (county-equivalent since 2022); no 1:1 match to the 8 pre-2022 CT counties")
    d.loc[n_target.index[n_target > 1], "fips_note"] = ("several published units map to this 2020 county in this year; "
                                                         "medians cannot be summed - keep separate rows")
    f = d.year.map(defl.set_index("year").factor_to_2023usd)
    for c in ["mhi", "mhi_lb90", "mhi_ub90"]:
        d[f"{c}_2023usd"] = (d[c] * f).round(0).astype("Int64")
        d[c] = d[c].astype("Int64")
    d["pov_all_n"] = d.pov_all_n.astype("Int64")
    d["deflator_series"] = "Census P60-286 index (R-CPI-U-RS<=1999, C-CPI-U>=2000), 2023=" + str(cpi[BASE])
    cols = ["fips", "fips2020", "harm_group", "year", "stabbr", "name", "mhi", "mhi_lb90", "mhi_ub90",
            "mhi_2023usd", "mhi_lb90_2023usd", "mhi_ub90_2023usd", "pov_all_pct", "pov_all_pct_lb90",
            "pov_all_pct_ub90", "pov_all_n", "fips_note", "deflator_series"]
    d = d[cols].sort_values(["fips", "year"])
    d.to_csv(OUT / "county_saipe.csv", index=False)
    print(d.groupby("year").agg(n=("fips", "size"), mhi_na=("mhi", lambda s: s.isna().sum()),
                                pov_na=("pov_all_pct", lambda s: s.isna().sum()),
                                mhi_med=("mhi", "median"), mhi23_med=("mhi_2023usd", "median")))
    print(d[d.fips_note != ""].groupby(["year", "fips_note"]).size())


if __name__ == "__main__":
    main()
