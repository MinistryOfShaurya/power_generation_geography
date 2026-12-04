# Generation Sprawl in the United States, 1950–2025

**How generating capacity shifted relative to urban areas**

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2b6cb0?style=for-the-badge" alt="MIT License"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13"></a>
  <img src="https://img.shields.io/badge/period-1950%E2%80%932025-e5751f?style=for-the-badge" alt="1950–2025">
  <img src="https://img.shields.io/badge/units-36%2C351-555555?style=for-the-badge" alt="36,351 generating units">
</p>

<p align="center">
  <img src="assets/concept.png" alt="Cities, generating capacity moving away from them along a lengthening transmission line, a tape measure comparing the distance then and now, and households beside the plants carrying the energy burden" width="760">
</p>

<p align="center"><em>Replication code and data for measuring how far US generating capacity sits from cities and their residents, every decade from 1950 to 2025.</em></p>

---

## Main Findings

| | 1970 | 2025 | File |
|---|---|---|---|
| Distance from the average megawatt to the nearest urban area (≥50,000 people) | 21.2 km | 32.2 km | `results/c1_capacity_weighted_metrics.csv` |
| The same, excluding hydro | 14.0 km | 30.7 km | `results/c1_capacity_weighted_metrics.csv` |
| Relative sprawl: plants' move minus people's move, since 1970 | | 13.8 km (19.5 km excl. hydro) | `results/c1_relative_sprawl.csv` |
| Share of the fall in proximity caused by plants moving, not people | | about 80% | `results/c1_plants_vs_people.csv` |
| Median data centre vs median resident to a ≥230 kV substation | | 4.0 km vs 7.3 km | `results/c2_datacenter_distance_summary.csv` |
| Relative sprawl since 1970 with modelled electricity demand, not population, as the weight (the sign is robust; the size depends on the demand model) | | 11.3 km | `results/c1_demand_weighted_metrics.csv` |
| Mean distance counting plants, not megawatts: all plants (plants of 20 MW or more) | 43.2 km (27.6 km) | 29.7 km (39.1 km) | `results/validation_sensitivity.csv` |
| Share of US capacity in counties holding more than twice their share of US demand (their share of population) | 60% (10%) | 62% (11%) | `results/c3_capacity_concentration.csv` |
| Energy burden of households ≤80% of area median income: counties generating over 20× their own demand minus counties generating under half, same state and metro status (2020) | | +1.4 percentage points | `results/c3_host_costs_by_export_ratio.csv` |

<p align="center">
  <img src="figures/fig02_distance_to_urban_by_fuel.png" alt="Distance to the nearest urban area by fuel" width="46%">
  <img src="figures/fig21_relative_sprawl.png" alt="Mean distance from capacity and from residents to the nearest urban area, and relative generation sprawl" width="46%">
</p>
<p align="center"><sub>Left: distance from capacity to the nearest urban area, by fuel (paper Figure 3). Right: capacity against population, and relative generation sprawl since 1970 (paper Figure 6).</sub></p>

<p align="center">
  <img src="figures/fig28_host_counties.png" alt="Concentration of generation in surplus counties and household energy costs" width="760">
</p>
<p align="center"><sub>Counties whose share of US capacity exceeds their share of US electricity demand, and household energy costs in the counties that host generation (paper Figure 14).</sub></p>

---

## 1. System requirements

| Package | Version | Used for |
|---|---|---|
| Python | 3.13 | runtime |
| numpy | 2.5.3 | arrays |
| pandas | 3.0.5 | tables |
| geopandas | 1.2.0 | spatial data |
| shapely | 2.2.0 | geometry |
| pyproj | 3.8.0 | projections and geodesic distances |
| pyogrio | 0.13.0 | reading GeoPackage, GeoJSON and zipped shapefiles |
| scikit-learn | 1.9.1 | nearest-neighbour search (BallTree) |
| matplotlib | 3.11.2 | figures |
| openpyxl, xlrd | 3.1.5, 2.0.2 | EIA and Census Excel files (.xlsx, .xls) |
| pyarrow | 26.0.1 | Parquet files |
| requests | 2.34.2 | fetching the Census and DOE LEAD files that are too big for GitHub |
| statsmodels | 0.15.0 | host-county regressions (weighted least squares, clustered errors) |
| plotly | 5.24.1 | interactive figures on this page |
| playwright (optional) | 1.63.0 | PNG previews of the interactive figures |
| python-pptx (optional) | 1.0.2 | the drawing at the top of this page as editable PowerPoint shapes |

Pinned versions are in `requirements.txt`.

**Tested on:** Ubuntu 24.04 LTS (x86_64), Python 3.13: full run from raw data.
**Hardware:** a normal laptop. No GPU.
**Internet:** needed once, on the first run, to fetch two Census files (about 300 MB) and the DOE LEAD county files (about 780 MB unzipped) that are over GitHub's file-size limit. Everything else is in the repository.

## 2. Installation

```bash
# 1. Create an environment
conda create -n power_plants python=3.13 -y
conda activate power_plants

# 2. Get the repository
git clone https://github.com/MinistryOfShaurya/power_generation_geography.git
cd power_generation_geography

# 3. Install the packages
pip install -r requirements.txt
```

No paths need editing. The scripts find the project folder by themselves (see `paths.py` if your data live somewhere else).

## 3. Quick look

Every number and figure in the paper is already in the repository:

- `results/`: the result tables (CSV), one per analysis step.
- `figures/`: every figure in the paper and the supplement, as PNG and PDF.

To make them yourself, run the full reproduction below. It takes about 15 minutes.

## 4. Full reproduction

Run from the repository root:

```bash
bash run_all.sh
```

This runs seven pipelines in order. Later steps read the outputs of earlier ones, so keep the order.

**Expected run time:** about 20 minutes on a normal computer (Pipeline 7 takes about a minute and a half of that), plus the one-time downloads.

**Checking your run against ours:** copy the shipped tables first, run, then compare:

```bash
cp -r results results_shipped
bash run_all.sh
python 06b_rerun_compare.py results_shipped
```

The script compares the list of files, the columns, the positions of missing values and every cell. It prints a table, writes `results/validation_rerun.csv`, and exits with status 1 if any table differs by more than the tolerance (relative 1e-9 by default; set it with `--rtol` and `--atol`). Two runs of the corrected pipeline gave identical tables.

### Pipeline 1: build the inputs

Cleans the raw files into `data_processed/`.

| Script | What it does |
|---|---|
| `02a_socio_county_pop.py` | County population 1950–2020 on today's county boundaries, and county population centres |
| `02a_socio_county_race.py` | County population by race, 1970–2020 |
| `02a_socio_saipe.py` | County median household income and poverty (SAIPE), in 2023 dollars |
| `02a_socio_acs2023.py` | Tract and county profiles from the 2019–23 American Community Survey |
| `02a_socio_urban_areas.py` | 2020 and 2010 Census urban areas |
| `02a_socio_rucc.py` | USDA Rural-Urban Continuum Codes, 1974–2023 |
| `02a_socio_boundaries.py` | County and state boundaries |
| `01_build_plants.py` | **Rebuilds the US generating fleet unit by unit, 1950–2025** (see the note in the script) |
| `01b_plant_generation.py` | Plant net generation, 2005–2025, for generation weighting |
| `02b_grid_dc_process_hifld.py` | Substations and transmission lines |
| `02b_grid_dc_process_eia860m_lbnl.py` | Planned units (EIA-860M) and the interconnection queue (LBNL) |
| `02b_grid_dc_process_uswtdb_uspvdb.py` | Wind turbine and solar databases |
| `02b_grid_dc_process_datacenters.py` | Data centres from OpenStreetMap and Wikidata |
| `02c_datacenters_merge_im3.py` | Merges them with the PNNL IM3 data-centre atlas (1,337 sites) |
| `02b_grid_dc_retired_coal.py` | Retired coal plant sites |
| `02b_grid_dc_colocation_cases.py` | Documented data-centre / power-plant deals |

### Pipeline 2: generation sprawl

| Script | What it does | Outputs |
|---|---|---|
| `03_component1_distance.py` | Capacity-weighted distance to the nearest urban area, people within 50 km of each megawatt, residents' distance to the nearest plant; 95% bootstrap intervals | `c1_capacity_weighted_metrics.csv`, `c1_generation_weighted_metrics.csv`, `c1_people_to_plants.csv` |
| `03c_decomposition_historical.py` | Kitagawa split into fuel mix and siting within fuels; counterfactuals; test against each census year's own cities | `c1_decomposition.csv`, `c1_counterfactual_series.csv`, `c1_historical_geography.csv`, `c1_fuel_shares_and_means.csv` |

### Pipeline 3: data centres and the queue

| Script | What it does | Outputs |
|---|---|---|
| `04_component2_datacenters.py` | Data centres against substations, plants and residents; queue and planned units against today's fleet | `c2_*.csv`, `c1_queue_vs_fleet.csv`, `c1_eia860m_planned_metrics.csv` |

### Pipeline 4: relative sprawl, plants vs people, host-county income

| Script | What it does | Outputs |
|---|---|---|
| `13_extensions.py` | Relative sprawl, plants-vs-people (Shapley) split, barycentre, host-county income before opening, data centres inside urban areas | `c1_relative_sprawl.csv`, `c1_plants_vs_people.csv`, `c1_barycentre.csv`, `c3_preopening_income.csv`, `c2_within_ua.csv` |
| `13b_income_sensitivity.py` | The income comparison with other ring sizes, status rules and plant sizes | `c3_preopening_income_sensitivity.csv` |

### Pipeline 5: checks

| Script | What it does | Outputs |
|---|---|---|
| `03b_survivorship.py` | Rebuilt fleet against EIA's published capacity totals | `validation_capacity_vs_eia.csv` |
| `06_validation.py` | Second method (tracts, geodesic distances), coordinate spot checks, sensitivity tests, comparison with Cirillo et al. (1977) | `validation_*.csv` |
| `06b_rerun_compare.py` | Compares a re-run with a saved set of results | `validation_rerun.csv` |

### Pipeline 6: figures

| Script | Outputs |
|---|---|
| `07_figures.py` | `figures/fig*.png` and `.pdf` |
| `14_supplement_figures.py` | `figures/supp/` (map atlas) and the remaining paper figures |

### Pipeline 7: electricity demand and host counties

People are not the same as electricity demand, so this pipeline rebuilds county electricity demand for 1960–2024, repeats the population-based measures with demand as the weight, and asks what the counties that host generation look like.

| Script | What it does | Outputs |
|---|---|---|
| `05a_demand_by_county.py` | County electricity demand by customer class, 1960–2024: each state's sales by class (EIA SEDS) shared to counties by population, industrial sales by manufacturing and mining employment (County Business Patterns). Checked against reported zone loads (PJM, MISO, CAISO, 2019–2023), against the change in PJM zone loads (2015–2023), and against each state's net interstate electricity flow | `data_processed/county_demand_1960_2024.parquet`, `validation_demand_zone_loads.csv`, `validation_demand_zone_trends.csv`, `validation_state_flows.csv` (and `_detail` files) |
| `05b_demand_weighted_metrics.py` | Relative sprawl, people within 50 km and distance to the nearest plant ≥50 MW, with total, residential, commercial or industrial demand as the weight; the plants-versus-demand split | `c1_demand_weighted_metrics.csv`, `c1_demand_plants_vs_demand.csv` |
| `05c_host_counties.py` | Concentration of capacity relative to demand, 1970–2025; 2020 county net generation (signed, so pumped storage and station use count against it) ÷ own demand against household income, electricity spending and energy burden (DOE LEAD 2022), within state and metro status, eight specifications, by ratio band and by main fuel. Connecticut enters as the nine planning regions that LEAD 2022 and RUCC 2023 use, with its demand moved from the old counties by 2020 tract population | `c3_capacity_concentration.csv`, `c3_host_county_profile_2020.csv`, `c3_host_costs_specifications.csv`, `c3_host_costs_by_export_ratio.csv`, `c3_host_costs_by_fuel.csv` |
| `05d_figures_demand_hosts.py` | Figures for this pipeline | `figures/fig27_distance_to_demand`, `figures/fig28_host_counties`, `figures/supp/S21_zone_trends_pjm.png` |

### Front-page figures (run after Pipeline 7)

| Script | Outputs |
|---|---|
| `08a_concept_diagram.py` | `assets/concept.png` (the drawing at the top of this page; schematic, not to scale) and `assets/concept_editable.pptx` (the same drawing as editable PowerPoint shapes, one group per element) |
| `08b_interactive_figures.py` | `figures/interactive/` (Sankey diagram and county map as HTML, with PNG previews) |

The county map reads the county table written by `05c_host_counties.py`. Both HTML pages are self-contained and open offline.

### Where each figure and table in the paper comes from

| Paper | File |
|---|---|
| Figure 1, Figures S1–S10 | Method diagrams (drawn, not computed) |
| Figure 2 | `figures/fig26_new_capacity_by_distance.png` |
| Figure 3 | `figures/fig02_distance_to_urban_by_fuel.png` |
| Figure 4 | `figures/fig22_cdf_capacity_population.png` |
| Figure 5 | `figures/fig19_decomposition.png` |
| Figure 6 | `figures/fig21_relative_sprawl.png` |
| Figure 7 | `figures/fig23_plants_vs_people.png` |
| Figure 8 | `figures/fig03_three_distance_views.png` |
| Figure 9 | `figures/fig20_historical_geography.png` |
| Figure 10 | `figures/fig27_distance_to_demand.png` |
| Figure 11 | `figures/fig06_queue_vs_fleet.png` |
| Figure 12 | `figures/fig09_datacentre_ecdf.png` |
| Figure 13 | `figures/fig25_within_ua_datacentres.png` |
| Figure 14 | `figures/fig28_host_counties.png` |
| Figure 15 | `figures/fig24_preopening_income.png` |
| Figure S11 | `figures/fig01_fleet_maps.png` |
| Figures S12–S17 | `figures/supp/S01_decades_coal.png` … `S06_decades_solar.png` |
| Figure S18 | `figures/supp/S14_distance_bands.png` |
| Figure S19 | `figures/supp/S15_fleet2025_by_vintage.png` |
| Figure S20 | `figures/supp/S20_county_pop_change.png` |
| Figure S21 | `figures/fig17_generation_weighted.png` |
| Figure S22 | `figures/fig04_capacity_share_bands.png` |
| Figure S23 | `figures/fig05_vintage_heatmap.png` |
| Figure S24 | `figures/fig08_datacentre_map.png` |
| Figures S25–S27 | `figures/supp/S17_dc_NorthernVirginia.png`, `S18_dc_Phoenix.png`, `S19_dc_Dallas.png` |
| Figure S28 | `figures/fig10_datacentre_matched.png` |
| Figure S29 | `figures/fig18_pa_cases.png` |
| Figure S30 | `figures/fig07_queue_maps.png` |
| Figure S31 | `figures/supp/S16_preopening_income_map.png` |
| Figure S32 | `figures/fig15_survivorship.png` |
| Figure S33 | `figures/fig16_sensitivity.png` |
| Figure S34 | `figures/supp/S21_zone_trends_pjm.png` |
| Table 2 | `c1_capacity_weighted_metrics.csv`, `c1_people_to_plants.csv`, `c1_relative_sprawl.csv` |
| Table 3, Table S7 | `c1_decomposition.csv` |
| Table 4 | `c2_datacenter_distance_summary.csv` |
| Table 5 | `c3_host_county_profile_2020.csv` |
| Table 6, Table S9 | `c3_preopening_income.csv` |
| Table S2 | `validation_capacity_vs_eia.csv` |
| Tables S3, S4 | `c1_capacity_weighted_metrics.csv` (`kind` = vintage / stock) |
| Table S5 | `c2_colocation_case_features.csv` |
| Table S6 | `validation_sensitivity.csv` |
| Table S8 | `validation_cirillo_check.csv` |
| Table S10 | `c1_barycentre.csv` |
| Table S11 | `c3_preopening_income_sensitivity.csv` |
| Table S12 | `validation_demand_zone_loads.csv`, `validation_demand_zone_trends.csv` |
| Table S13 | `c1_demand_weighted_metrics.csv`, `c1_demand_plants_vs_demand.csv` |
| Table S14 | `validation_state_flows.csv` |
| Table S15 | `c3_capacity_concentration.csv` |
| Table S16 | `c3_host_costs_specifications.csv` |
| Table S17 | `c3_host_costs_by_export_ratio.csv`, `c3_host_costs_by_fuel.csv` |

All result files are in `results/`. `figures/supp/` also holds regional close-up maps (S07–S13) that are not in the paper.

## Directory structure

```
.
├── paths.py                  # Where the project lives (found automatically)
├── common.py                 # Shared helpers: fuel classes and colours, distance functions
├── run_all.sh                # Runs everything in order
├── 01_*.py, 02*_*.py         # Pipeline 1: build the inputs
├── 03*_*.py, 04_*.py, 13*_*.py   # Pipelines 2–4: the analysis
├── 03b_*.py, 06*_*.py        # Pipeline 5: checks
├── 07_figures.py, 14_*.py    # Pipeline 6: figures
├── 05*_*.py                  # Pipeline 7: electricity demand and host counties
├── 08*_*.py                  # Front-page figures
│
├── data_raw/                 # Source files, as downloaded (see Data sources)
├── data_processed/           # Built by Pipeline 1 (not stored in git)
├── results/                  # Result tables behind every number in the paper
├── figures/                  # Paper and supplement figures (PNG + PDF)
│   ├── supp/                 # Supplementary map atlas
│   └── interactive/          # Interactive HTML figures and their previews
├── assets/                   # Fonts used in the figures (SIL Open Font Licence) and the drawing at the top of this page
├── requirements.txt
└── LICENSE
```

## Corrections after an independent code validation (December 2026)

An independent reviewer rebuilt every table and figure from the raw files and found twelve defects. All are fixed and the full pipeline was re-run; a second run of the corrected scripts reproduced all 39 result tables exactly.

| Fix | Script | Effect on the results |
|---|---|---|
| The front-page figures now run after the county table they read | `run_all.sh` | none |
| A site opens with its first unit at any date, so expansions of pre-1990 plants are no longer new sites in the income comparison | `13_extensions.py` | 360 sites dropped; wind samples 22 → 21 (1990–2000) and 172 → 168 (2021–2025); solar unchanged |
| Every site with an operating reactor counts as a nuclear site | `04_component2_datacenters.py` | data-centre distance to nuclear (result files only) |
| The ≥100 MW sensitivity variant sizes plants by their capacity in each year | `06_validation.py` | 1970 distance 19.4 → 19.3 km |
| Connecticut enters the household analysis as its nine planning regions | `05c_host_counties.py` | 3,100 → 3,109 county units |
| The re-run checker compares text, missing values and every file, and fails on a difference | `06b_rerun_compare.py` | none |
| Counties created after 1970 carry zero 1970 population in Figure 4 | `14_supplement_figures.py` | the 1970 population curve is drawn |
| The population share of the counties holding half of capacity includes the last county | `05c_host_counties.py` | at most 0.4 points |
| The county map embeds its base geography | `08b_interactive_figures.py` | opens offline |
| Generator IDs that differ only in leading zeros stay distinct | `01_build_plants.py` | none |
| County net generation keeps negative plant balances (pumped storage, station use) | `05c_host_counties.py` | baseline spending difference $60 → $54 a year |
| Weighted medians use exact weights | `03_component1_distance.py`, `common.py` | medians quoted in the paper unchanged |

## Data sources

All sources are public. Files were downloaded on 2–3 December 2026.

### Power plants: `data_raw/eia860_2025/`, `eia860_hist/`, `eia860a/`, `eia860b/`, `eia923/`, `eia860m/`, `mer_t0707a.csv`

| Item | Description | Source |
|---|---|---|
| `eia860_2025/` | EIA-860 2025 final: every unit operating, planned or retired, and plant coordinates | https://www.eia.gov/electricity/data/eia860/ |
| `eia860_hist/e2013 … e2024/` | Older EIA-860 years: retired-unit sheets and coordinates of plants since dropped | same page, archive |
| `eia860a/`, `eia860b/` | EIA-860A (utilities, 1990–2000) and EIA-860B (non-utilities, 1998–2000): units retired before 2001 | same page, archive |
| `eia923/` | Plant net generation (EIA-906/920 for 2005, EIA-923 for 2010–2025) | https://www.eia.gov/electricity/data/eia923/ |
| `eia860m/october_generator2026.xlsx` | Monthly generator inventory: planned units | https://www.eia.gov/electricity/data/eia860m/ |
| `mer_t0707a.csv` | EIA Monthly Energy Review Table 7.7a: published capacity totals, for the coverage check | https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T07.07A |

### Population and places: `data_raw/census/`, `data_raw/socio/`

| Item | Description | Source |
|---|---|---|
| `census/cencounts.csv` | County population 1900–1990 | https://data.nber.org/census/population/cencounts/cencounts.csv |
| `census/CenPop20*_Mean_*.txt` | County and tract population centres, 2010 and 2020 | https://www2.census.gov/geo/docs/reference/cenpop2020/ |
| `socio/popest/` | County population estimates 1970–2020 (intercensal) | https://www2.census.gov/programs-surveys/popest |
| `socio/urban_areas/` | 2020 and 2010 Census urban areas and their population lists | https://www2.census.gov/geo/tiger/ |
| `socio/tiger/` | County and state boundaries (2020), and the 2023 county file for Connecticut's nine planning regions (`cb_2023_us_county_500k.zip`, downloaded by `05c` if missing) | https://www2.census.gov/geo/tiger/ |
| `socio/gazetteer/` | County and tract land areas | https://www2.census.gov/geo/docs/maps-data/data/gazetteer |
| `socio/acs2023/` | American Community Survey 2019–2023 5-year tables | https://www2.census.gov/programs-surveys/acs/summary_file/2023/table-based-SF |
| `socio/saipe/` | County income and poverty, 1989–2023 | https://www2.census.gov/programs-surveys/saipe |
| `socio/cpi/` | Census price index used to put income in 2023 dollars | https://www2.census.gov/programs-surveys/demo/tables/p60/ |
| `socio/rucc/` | Rural-Urban Continuum Codes, 1974–2023 | https://www.ers.usda.gov/data-products/rural-urban-continuum-codes |

Two files are not stored because they are over 100 MB. The scripts download them on the first run: `socio/popest/cc-est2020int-alldata.csv` and `socio/acs2023/acsdt5y2023-b17001.dat`.

### Grid, queue and data centres

| Item | Description | Source |
|---|---|---|
| `hifld/substations.geojson` | Electric substations | HIFLD (archived ArcGIS service) |
| `hifld/transmission_lines.geojson.gz` | Transmission lines (gzipped; read as is) | HIFLD (archived ArcGIS service) |
| `lbnl/lbnl_ix_queue_data_file_thru2025.xlsx` | Interconnection queue to the end of 2025 | LBNL *Queued Up* 2026: https://emp.lbl.gov/queues |
| `uswtdb/csv/` | US Wind Turbine Database V9.1 | https://energy.usgs.gov/uswtdb/ |
| `uspvdb/gj/` | US Large-Scale Solar Photovoltaic Database v4.0 | https://energy.usgs.gov/uspvdb/ |
| `osm/osm_datacenters_us_geom.json` | Data centres in OpenStreetMap (Overpass API) | © OpenStreetMap contributors |
| `wikidata/wikidata_datacenters_us.json` | Data centres in Wikidata (SPARQL) | https://query.wikidata.org |
| `im3/…/im3_open_source_data_center_atlas_v2026.11.02.csv` | PNNL IM3 Open Source Data Center Atlas | MSD-LIVE (record qxpk8-yae09) |

OpenStreetMap and Wikidata change every day, so the saved extracts are the ones the paper used.

### Electricity demand and household energy costs: `data_raw/eia_seds/`, `cbp/`, `zone_loads/`, `lead/`

| Item | Description | Source |
|---|---|---|
| `eia_seds/use_all_phy.csv`, `use_all_btu.csv`, `codes.csv` | State Energy Data System, 1960–2024: electricity sales by customer class, and net interstate flows | https://www.eia.gov/state/seds/ |
| `cbp/cbp86co.zip` … `cbp19co.zip` | County Business Patterns, 1986, 1990, 2000, 2010 and 2019: manufacturing and mining employment (read from the zip files) | https://www.census.gov/programs-surveys/cbp.html |
| `zone_loads/{PJM,MISO,CAISO,ERCOT}/02_load_by_zone_and_class.xlsx`, `zone_loads/county_to_iso_or_city.csv` | Annual load by zone and customer class, and the share of each county in each zone, from Feng and You's Data-Center-Equality v1.0.0. The ERCOT file has no reported totals for 2019–2023, so the check uses PJM, MISO and CAISO | https://doi.org/10.5281/zenodo.23019736 |
| `lead/` (not stored; downloaded on the first run) | DOE Low-Income Energy Affordability Data (LEAD) Tool, 2022 update: county household income and energy spending by area-median-income band | https://data.openei.org/submissions/6219 |

---

## Interactive figures

Static previews are shown below. Click a preview to open the **interactive version**: the Sankey diagram has a fuel selector and the county map has a layer selector (generation against own demand, household electricity spending, low-income energy burden).

If the hosted links do not open, download the files from [`figures/interactive/`](figures/interactive/) and open them in a browser. They are self-contained HTML and need no server.

<p align="center">
  <a href="https://rawcdn.githack.com/MinistryOfShaurya/power_generation_geography/main/figures/interactive/capacity_added_sankey.html">
    <img src="figures/interactive/capacity_added_sankey.png" alt="Capacity added by period and distance band" width="48%">
  </a>
  <a href="https://rawcdn.githack.com/MinistryOfShaurya/power_generation_geography/main/figures/interactive/host_counties_map.html">
    <img src="figures/interactive/host_counties_map.png" alt="County net generation against own demand, 2020" width="48%">
  </a>
</p>

---

## License

The code is released under the [MIT License](LICENSE).

The data come from public sources, and their own terms apply. EIA, Census, USDA and USGS data are US government works. The OpenStreetMap extract and the IM3 atlas are under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/), and so is any data-centre layer built from them. Wikidata is CC0. SEDS and County Business Patterns are US government works. The zone-load files come from Feng and You's Data-Center-Equality repository under the MIT License (notice in `data_raw/zone_loads/LICENSE_Data-Center-Equality.txt`). The DOE LEAD data are under CC BY 4.0. The figure font, Source Sans 3, is under the SIL Open Font License (`assets/fonts/OFL.txt`). The base geography embedded in the county map (`assets/topojson/usa_110m.json`, from sane-topojson, built on Natural Earth) is under the MIT License (`assets/topojson/LICENSE_sane-topojson.txt`).


## Contact

Questions about the data or code: please open a GitHub issue, or contact Shaurya Prakash, Virginia Tech.
