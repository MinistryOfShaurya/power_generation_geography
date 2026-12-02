#!/usr/bin/env python3
"""02a_socio_county_race.py

County race/ethnicity panel 1970-2020 (decennial reference years) from Census
Population Estimates Program (PEP) bulk files on www2.census.gov, mapped to
2020 county FIPS with the crosswalk written by 02a_socio_county_pop.py.

Year  file                                   reference date / column used
1970  co-asr-7079.csv                         July 1 1970 estimate (race: white / black / other; no Hispanic)
1980  pe-02.csv (1980-1989 intercensal)       July 1 1980 estimate (race: white / black / other; no Hispanic)
1990  co-99-10.txt                            July 1 1990 estimate (race x Hispanic origin, 4 races)
2000  co-est00int-sexracehisp.csv             April 1 2000 estimates base (ESTIMATESBASE2000; race alone)
2010  cc-est2020int-alldata.csv (YEAR=1)      April 1 2010 estimates base (race alone; 2020 geography incl. old CT counties)
2020  cc-est2020int-alldata.csv (YEAR=12)     April 1 2020 Census population (race alone)

Outputs: data_processed/county_race_panel.csv, county_race_panel_groups.csv
Run:  python 02a_socio_county_race.py   (after 02a_socio_county_pop.py)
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
PE = "https://www2.census.gov/programs-surveys/popest"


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


VALS = ["total", "white", "black", "other_race", "hispanic", "nh_white", "nh_black"]


def y1970(p):
    a = pd.read_csv(p, header=None, dtype={1: str})
    a = a[a[0] == 1970]
    a["n"] = a.iloc[:, 3:21].sum(axis=1)
    a["fips"] = a[1].str.zfill(5)
    w = a.pivot_table(index="fips", columns=2, values="n", aggfunc="sum").fillna(0)
    return pd.DataFrame({"total": w.sum(axis=1), "white": w[1] + w[2], "black": w[3] + w[4],
                         "other_race": w[5] + w[6]}).reset_index()


def y1980(p):
    a = pd.read_csv(p, skiprows=7, header=None, dtype={1: str})
    a = a[a[0] == 1980]
    a["n"] = a.iloc[:, 3:21].sum(axis=1)
    a["fips"] = a[1].str.zfill(5)
    a["race"] = a[2].str.replace(r" (male|female)$", "", regex=True)
    w = a.pivot_table(index="fips", columns="race", values="n", aggfunc="sum").fillna(0)
    return pd.DataFrame({"total": w.sum(axis=1), "white": w["White"], "black": w["Black"],
                         "other_race": w["Other races"]}).reset_index()


def y1990(p):
    cs = [(0, 4), (5, 10)] + [(10 + 9 * i, 19 + 9 * i) for i in range(8)]
    names = ["year", "fips", "nhw", "nhb", "nhi", "nha", "hw", "hb", "hi", "ha"]
    r = pd.read_fwf(p, colspecs=cs, names=names, skiprows=17, dtype={"fips": str})
    r = r[r.year == 1990].copy()
    for c in names[2:]:
        r[c] = pd.to_numeric(r[c])
    return pd.DataFrame({"fips": r.fips, "total": r[names[2:]].sum(axis=1), "white": r.nhw + r.hw,
                         "black": r.nhb + r.hb, "hispanic": r[["hw", "hb", "hi", "ha"]].sum(axis=1),
                         "nh_white": r.nhw, "nh_black": r.nhb})


def y2000(p):
    d = pd.read_csv(p, dtype={"STATE": str, "COUNTY": str}, encoding="latin1")
    d = d[(d.SUMLEV == 50) & (d.SEX == 0)]
    d["fips"] = d.STATE.str.zfill(2) + d.COUNTY.str.zfill(3)
    v = d.pivot_table(index="fips", columns=["ORIGIN", "RACE"], values="ESTIMATESBASE2000", aggfunc="sum")
    return pd.DataFrame({"total": v[(0, 0)], "white": v[(0, 1)], "black": v[(0, 2)], "hispanic": v[(2, 0)],
                         "nh_white": v[(1, 1)], "nh_black": v[(1, 2)]}).reset_index()


def y2010_2020(p):
    cols = ["SUMLEV", "STATE", "COUNTY", "YEAR", "AGEGRP", "TOT_POP", "WA_MALE", "WA_FEMALE", "BA_MALE",
            "BA_FEMALE", "H_MALE", "H_FEMALE", "NHWA_MALE", "NHWA_FEMALE", "NHBA_MALE", "NHBA_FEMALE"]
    d = pd.read_csv(p, usecols=cols, dtype={"STATE": str, "COUNTY": str}, encoding="latin1")
    d = d[(d.AGEGRP == 0) & (d.SUMLEV == 50)]
    d["fips"] = d.STATE.str.zfill(2) + d.COUNTY.str.zfill(3)
    out = {}
    for y, code in [(2010, 1), (2020, 12)]:
        x = d[d.YEAR == code]
        out[y] = pd.DataFrame({"fips": x.fips, "total": x.TOT_POP, "white": x.WA_MALE + x.WA_FEMALE,
                               "black": x.BA_MALE + x.BA_FEMALE, "hispanic": x.H_MALE + x.H_FEMALE,
                               "nh_white": x.NHWA_MALE + x.NHWA_FEMALE, "nh_black": x.NHBA_MALE + x.NHBA_FEMALE})
    return out


META = {
    1970: ("co-asr-7079.csv", "1970-07-01", "PEP July 1 1970 county estimate by age/sex/race (white, black, other)"),
    1980: ("pe-02.csv", "1980-07-01", "PEP 1980-89 intercensal July 1 1980 county estimate by age/sex/race (white, black, other)"),
    1990: ("co-99-10.txt", "1990-07-01", "PEP July 1 1990 county estimate by race x Hispanic origin (4 races, modified race)"),
    2000: ("co-est00int-sexracehisp.csv", "2000-04-01", "PEP 2000-2010 intercensal April 1 2000 estimates base (race alone, modified race)"),
    2010: ("cc-est2020int-alldata.csv", "2010-04-01", "PEP 2010-2020 intercensal April 1 2010 estimates base (YEAR=1; race alone)"),
    2020: ("cc-est2020int-alldata.csv", "2020-04-01", "PEP 2010-2020 intercensal April 1 2020 Census population (YEAR=12; race alone)"),
}


def main():
    pe = RAW / "popest"
    f = {
        1970: dl(f"{PE}/tables/1900-1980/counties/asrh/co-asr-7079.csv", pe / "co-asr-7079.csv"),
        1980: dl(f"{PE}/datasets/1980-1990/counties/asrh/pe-02.csv", pe / "pe-02.csv"),
        1990: dl(f"{PE}/datasets/1990-2000/counties/asrh/co-99-10.txt", pe / "co-99-10.txt"),
        2000: dl(f"{PE}/datasets/2000-2010/intercensal/county/co-est00int-sexracehisp.csv", pe / "co-est00int-sexracehisp.csv"),
        2010: dl(f"{PE}/datasets/2010-2020/intercensal/county/asrh/cc-est2020int-alldata.csv", pe / "cc-est2020int-alldata.csv"),
    }
    for u in [f"{PE}/technical-documentation/file-layouts/1900-1980/co-asr-7079-layout.txt",
              f"{PE}/technical-documentation/file-layouts/1990-2000/co-99-10-rl.txt",
              f"{PE}/technical-documentation/file-layouts/2000-2010/intercensal/county/co-est00int-sexracehisp.pdf",
              f"{PE}/technical-documentation/file-layouts/2010-2020/intercensal/county/CC-EST2020INT-ALLDATA.pdf"]:
        dl(u, pe / u.rsplit("/", 1)[1])

    data = {1970: y1970(f[1970]), 1980: y1980(f[1980]), 1990: y1990(f[1990]), 2000: y2000(f[2000])}
    data.update(y2010_2020(f[2010]))

    cw = pd.read_csv(OUT / "county_fips_crosswalk_to2020.csv", dtype=str)
    leg = pd.read_csv(OUT / "county_fips_legacy_direct_map.csv", dtype=str)
    direct = dict(zip(leg.legacy_fips, leg.fips))
    f2020 = set(cw.fips)
    grp = cw.set_index("fips").harm_group
    legacy_group = {"30113": grp["30031"], "56047": grp["56039"]}

    cty_rows, grp_rows = [], []
    for y, d in data.items():
        d = d.copy()
        d = d[~d.fips.str.startswith("72", na=False)]
        for c in VALS:
            if c not in d:
                d[c] = pd.NA
            d[c] = pd.to_numeric(d[c]).astype("Float64")
        d["fips2020"] = d.fips.map(lambda x: direct.get(x, x if x in f2020 else None))
        d["harm_group"] = d.fips2020.map(grp)
        m = d.harm_group.isna()
        d.loc[m & d.fips.str.startswith("02", na=False), "harm_group"] = "G02-AK"
        m = d.harm_group.isna()
        d.loc[m, "harm_group"] = d.loc[m, "fips"].map(legacy_group)
        bad = d[d.harm_group.isna() & (d.total > 0)]
        assert bad.empty, (y, bad)
        c = d.dropna(subset=["fips2020"]).groupby("fips2020")[VALS].sum(min_count=1).reset_index()
        c = c.rename(columns={"fips2020": "fips"})
        c["n_source_units"] = c.fips.map(d.dropna(subset=["fips2020"]).groupby("fips2020").size())
        g = d.groupby("harm_group")[VALS].sum(min_count=1).reset_index()
        for t in (c, g):
            t.insert(1, "year", y)
            t["ref_date"] = META[y][1]
            t["source_file"] = META[y][0]
        cty_rows.append(c)
        grp_rows.append(g)
        print(y, "units", len(d), "-> counties", len(c), "total", int(d.total.sum()))

    def finish(df, key):
        for c in ["white", "black", "other_race", "hispanic", "nh_white", "nh_black"]:
            df[f"{c}_share"] = (df[c] / df.total).astype("Float64").round(5)
        for c in VALS:
            df[c] = df[c].round().astype("Int64")
        df["race_definition"] = df.year.map(lambda y: "single race, 3 categories (white/black/other)" if y < 1990 else
                                           ("4 races (W/B/AIAN/API), modified race" if y == 1990 else
                                            "race alone (6 categories), modified race"))
        return df.sort_values([key, "year"]).reset_index(drop=True)

    cty = finish(pd.concat(cty_rows), "fips")
    cty["harm_group"] = cty.fips.map(grp)
    cty.to_csv(OUT / "county_race_panel.csv", index=False)
    g = finish(pd.concat(grp_rows), "harm_group")
    g.to_csv(OUT / "county_race_panel_groups.csv", index=False)
    print("county_race_panel rows", len(cty), "groups rows", len(g))
    print(cty.groupby("year")[["total", "white", "black", "hispanic"]].sum())


if __name__ == "__main__":
    main()
