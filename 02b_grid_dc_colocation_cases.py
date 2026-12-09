"""
Data-centre / power-plant co-location cases
Each row cites its two sources (press releases and trade press, accessed 2 December 2026).
Plant coordinates come from the EIA-860 plant files.
"""
import pandas as pd, pathlib
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT_PATH
RAW = ROOT_PATH / "data_raw"; OUT = ROOT_PATH / "data_processed"
cases = [
 dict(case="Susquehanna / AWS Cumulus campus", eia_plant_code=6103, fuel="nuclear", partner="Amazon Web Services", developer="Talen Energy",
      announced_mw=960, mw_note="960 MW Cumulus data center campus sold to AWS (directly connected to plant); minimum power commitments in 120 MW steps",
      announcement_date="2024-03-05", arrangement="co-located (behind-the-meter campus adjacent to plant)", deal_status="campus sold; arrangement later restructured (see next row)",
      source_url="https://world-nuclear-news.org/articles/talen-sells-carbon-free-data-centre-to-amazon-clou", source_url_2="https://www.spglobal.com/market-intelligence/en/news-insights/articles/2024/3/talen-energy-sells-pa-datacenter-campus-to-amazon-web-services-for-650m-80711401"),
 dict(case="Susquehanna / Amazon expanded PPA", eia_plant_code=6103, fuel="nuclear", partner="Amazon", developer="Talen Energy",
      announced_mw=1920, mw_note="1,920 MW through 2042; transitions the existing co-located arrangement to a front-of-the-meter structure",
      announcement_date="2025-06-11", arrangement="PPA serving adjacent data center campus (front-of-meter)", deal_status="announced",
      source_url="https://www.globenewswire.com/news-release/2025/06/11/3097385/0/en/Talen-Energy-Expands-Nuclear-Energy-Relationship-with-Amazon.html", source_url_2="https://www.utilitydive.com/news/talen-amazon-aws-susquehanna-nuclear-data-center-t/750440/"),
 dict(case="Crane Clean Energy Center (Three Mile Island Unit 1) / Microsoft", eia_plant_code=8011, fuel="nuclear (restart)", partner="Microsoft", developer="Constellation",
      announced_mw=835, mw_note="~835 MW, 20-year PPA; restart expected 2028 (per release)", announcement_date="2024-09-20",
      arrangement="grid-delivered PPA (not physically co-located)", deal_status="announced; restart in progress",
      source_url="https://www.constellationenergy.com/newsroom/2024/Constellation-to-Launch-Crane-Clean-Energy-Center-Restoring-Jobs-and-Carbon-Free-Power-to-The-Grid.html", source_url_2="https://sec.gov/Archives/edgar/data/0001868275/000186827524000058/ceg-202409208kexh991.htm"),
 dict(case="Homer City Energy Campus (former coal plant site)", eia_plant_code=3122, fuel="natural gas (new) on retired coal site", partner="Kiewit; GE Vernova (turbines); AWS campus proposed later",
      developer="Homer City Redevelopment", announced_mw=4500, mw_note="up to 4.5 GW gas generation, seven GE Vernova turbines, 3,200-acre campus; first turbine deliveries expected 2026",
      announcement_date="2025-04-02", arrangement="co-located generation + data center campus on former coal plant site", deal_status="announced; AWS campus application tabled by county planning commission 2026-09-09 (per Data Center Frontier)",
      source_url="https://gevernova.com/news/press-releases/homer-city-redevelopment-kiewit-announce-country-largest-natural-gas-powered-data-center-support-ai-hpc-demand", source_url_2="https://www.datacenterfrontier.com/energy/article/55404954/from-coal-to-compute-how-pennsylvania-is-rebuilding-power-for-ai-data-centers"),
 dict(case="Clinton Clean Energy Center / Meta", eia_plant_code=204, fuel="nuclear", partner="Meta", developer="Constellation",
      announced_mw=1121, mw_note="1,121 MW, 20-year deal beginning June 2027; power continues to flow onto local grid (virtual PPA, not co-located)",
      announcement_date="2025-06-03", arrangement="grid-delivered PPA (not physically co-located)", deal_status="announced",
      source_url="https://www.constellationenergy.com/newsroom/2025/constellation-meta-sign-20-year-deal-for-clean-reliable-nuclear-energy-in-illinois.html", source_url_2="https://about.fb.com/news/2025/06/meta-constellation-partner-clean-energy-project/"),
 dict(case="Duane Arnold Energy Center restart / Google", eia_plant_code=1060, fuel="nuclear (restart)", partner="Google", developer="NextEra Energy",
      announced_mw=615, mw_note="615 MW plant; 25-year PPA; operations as soon as early 2029 (per POWER)", announcement_date="2025-10-27",
      arrangement="grid-delivered PPA (not physically co-located)", deal_status="announced; restart in progress",
      source_url="https://www.powermag.com/google-has-deal-with-nextera-to-restart-duane-arnold-nuclear-plant/", source_url_2="https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/102725-nextera-deals-with-google-power-co-ops-allow-for-restart-of-iowa-nuclear-plant"),
 dict(case="Project Phoenix at former Bruce Mansfield coal plant (Shippingport, PA)", eia_plant_code=6094, fuel="retired coal site; separate 2.55 GW repowering by Frontier Group",
      partner="Aligned Data Centers", developer="Frontier Group (site owner)", announced_mw=2000, mw_note="2 GW campus across three data center facilities (not stated whether IT load); groundbreaking 2026-09-10",
      announcement_date="2026", arrangement="data center campus on retired coal plant site with on-site repowering", deal_status="groundbreaking Sept 2026 (per Data Center Frontier)",
      source_url="https://www.datacenterfrontier.com/energy/article/55404954/from-coal-to-compute-how-pennsylvania-is-rebuilding-power-for-ai-data-centers", source_url_2=""),
]
df = pd.DataFrame(cases); df["year_announced"] = df["announcement_date"].str[:4].astype(int)
files = [("2025", RAW / "eia860_2025" / "2___Plant_Y2025.xlsx")] + [(y, RAW / "eia860_hist" / f"e{y}" / f"2___Plant_Y{y}.xlsx") for y in ["2024", "2022", "2019"]]
df["plant_name_eia"] = None; df["state"] = None; df["lat"] = None; df["lon"] = None; df["coord_source"] = None
for y, f in files:
    p = pd.read_excel(f, skiprows=1, usecols=["Plant Code", "Plant Name", "State", "Latitude", "Longitude"]).drop_duplicates("Plant Code").set_index("Plant Code")
    need = df["lat"].isna() & df["eia_plant_code"].isin(p.index)
    for c, s in [("plant_name_eia", "Plant Name"), ("state", "State"), ("lat", "Latitude"), ("lon", "Longitude")]:
        df.loc[need, c] = df.loc[need, "eia_plant_code"].map(p[s])
    df.loc[need, "coord_source"] = f"EIA-860 {y} plant file"
assert df["lat"].notna().all()
cols = ["case", "eia_plant_code", "plant_name_eia", "state", "lat", "lon", "coord_source", "fuel", "developer", "partner", "announced_mw", "mw_note",
        "announcement_date", "year_announced", "arrangement", "deal_status", "source_url", "source_url_2"]
df[cols].to_csv(OUT / "colocation_cases.csv", index=False); print(df[cols[:7]].to_string())

# state of the source check, from review/colocation_case_review.csv
import review_records
from paths import OUT as RES
chk = review_records.attach(df[["case", "eia_plant_code", "announced_mw", "announcement_date", "source_url", "source_url_2"]].rename(
    columns={"source_url": "cited_source_1", "source_url_2": "cited_source_2"}), "colocation_case_review", "case")
os.makedirs(RES, exist_ok=True); chk.to_csv(os.path.join(RES, "validation_colocation_review.csv"), index=False)
print("co-location cases:", review_records.tally(chk))
