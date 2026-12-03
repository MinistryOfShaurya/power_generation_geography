# Generation Sprawl: Have US Power Plants Moved Away From Where People Live?

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2b6cb0?style=for-the-badge" alt="MIT License"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13"></a>
  <img src="https://img.shields.io/badge/period-1950%E2%80%932025-e5751f?style=for-the-badge" alt="1950–2025">
  <img src="https://img.shields.io/badge/units-36%2C351-555555?style=for-the-badge" alt="36,351 generating units">
</p>

<p align="center">
  <img src="assets/generation_sprawl.gif" alt="US generating capacity 1950–2025 by fuel, and the mean distance of capacity and of population to the nearest urban area" width="900">
</p>

<p align="center"><em>Replication code and data for measuring how far US electricity generation sits from the people it serves, every decade from 1950 to 2025, using the tools transport geographers built for logistics sprawl.</em></p>

---

## What the study finds

| | 1970 | 2025 | File |
|---|---|---|---|
| Distance from the average megawatt to the nearest urban area (≥50,000 people) | 21.2 km | 32.2 km | `results/c1_capacity_weighted_metrics.csv` |
| The same, excluding hydro | 14.0 km | 30.7 km | `results/c1_capacity_weighted_metrics.csv` |
| Relative sprawl: plants' move minus people's move, since 1970 | | 13.8 km (19.5 km excl. hydro) | `results/c1_relative_sprawl.csv` |
| Share of the fall in proximity caused by plants moving, not people | | about 80% | `results/c1_plants_vs_people.csv` |
| Median data centre vs median resident to a ≥230 kV substation | | 4.0 km vs 7.3 km | `results/c2_datacenter_distance_summary.csv` |

<p align="center">
  <img src="figures/fig02_distance_to_urban_by_fuel.png" alt="Distance to the nearest urban area by fuel" width="46%">
  <img src="figures/fig21_relative_sprawl.png" alt="Relative generation sprawl" width="46%">
</p>
<p align="center"><sub>Left: distance from capacity to the nearest urban area, by fuel (paper Figure 3). Right: plants against people (paper Figure 6).</sub></p>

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
| requests | 2.34.2 | fetching the two Census files that are too big for GitHub |

Pinned versions are in `requirements.txt`.

**Tested on:** Ubuntu 24.04 LTS (x86_64), Python 3.13: full run from raw data.
**Hardware:** a normal laptop. No GPU.
**Internet:** needed once, on the first run, to fetch two Census files (about 300 MB) that are over GitHub's file-size limit. Everything else is in the repository.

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

This runs six pipelines in order. Later steps read the outputs of earlier ones, so keep the order.

**Expected run time:** about 15 minutes on a normal computer, plus the one-time download of two Census files.

**Checking your run against ours:** copy the shipped tables first, run, then compare:

```bash
cp -r results results_shipped
bash run_all.sh
python 06b_rerun_compare.py results_shipped
```

In our test, starting from a fresh copy of this repository, every result table came out identical (largest difference 0).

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
| `08_readme_animation.py` | `assets/generation_sprawl.gif`, the animation at the top of this page (last frame also as `.png`) |

### Where each figure and table in the paper comes from

| Paper | File |
|---|---|
| Figure 1, Figures S1–S10 | Method diagrams (drawn, not computed) |
| Figure 2 | `figures/fig01_fleet_maps.png` |
| Figure 3 | `figures/fig02_distance_to_urban_by_fuel.png` |
| Figure 4 | `figures/fig22_cdf_capacity_population.png` |
| Figure 5 | `figures/fig19_decomposition.png` |
| Figure 6 | `figures/fig21_relative_sprawl.png` |
| Figure 7 | `figures/fig23_plants_vs_people.png` |
| Figure 8 | `figures/fig03_three_distance_views.png` |
| Figure 9 | `figures/fig20_historical_geography.png` |
| Figure 10 | `figures/fig06_queue_vs_fleet.png` |
| Figure 11 | `figures/fig09_datacentre_ecdf.png` |
| Figure 12 | `figures/fig25_within_ua_datacentres.png` |
| Figure 13 | `figures/fig24_preopening_income.png` |
| Figures S11–S16 | `figures/supp/S01_decades_coal.png` … `S06_decades_solar.png` |
| Figure S17 | `figures/supp/S14_distance_bands.png` |
| Figure S18 | `figures/supp/S15_fleet2025_by_vintage.png` |
| Figure S19 | `figures/supp/S20_county_pop_change.png` |
| Figure S20 | `figures/fig17_generation_weighted.png` |
| Figure S21 | `figures/fig04_capacity_share_bands.png` |
| Figure S22 | `figures/fig05_vintage_heatmap.png` |
| Figure S23 | `figures/fig08_datacentre_map.png` |
| Figures S24–S26 | `figures/supp/S17_dc_NorthernVirginia.png`, `S18_dc_Phoenix.png`, `S19_dc_Dallas.png` |
| Figure S27 | `figures/fig10_datacentre_matched.png` |
| Figure S28 | `figures/fig18_pa_cases.png` |
| Figure S29 | `figures/fig07_queue_maps.png` |
| Figure S30 | `figures/supp/S16_preopening_income_map.png` |
| Figure S31 | `figures/fig15_survivorship.png` |
| Figure S32 | `figures/fig16_sensitivity.png` |
| Table 2 | `c1_capacity_weighted_metrics.csv`, `c1_people_to_plants.csv`, `c1_relative_sprawl.csv` |
| Table 3, Table S7 | `c1_decomposition.csv` |
| Table 4 | `c2_datacenter_distance_summary.csv` |
| Table 5, Table S9 | `c3_preopening_income.csv` |
| Table S2 | `validation_capacity_vs_eia.csv` |
| Tables S3, S4 | `c1_capacity_weighted_metrics.csv` (`kind` = vintage / stock) |
| Table S5 | `c2_colocation_case_features.csv` |
| Table S6 | `validation_sensitivity.csv` |
| Table S8 | `validation_cirillo_check.csv` |
| Table S10 | `c1_barycentre.csv` |
| Table S11 | `c3_preopening_income_sensitivity.csv` |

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
├── 07_figures.py, 14_*.py, 08_readme_animation.py   # Pipeline 6: figures
│
├── data_raw/                 # Source files, as downloaded (see Data sources)
├── data_processed/           # Built by Pipeline 1 (not stored in git)
├── results/                  # Result tables behind every number in the paper
├── figures/                  # Paper and supplement figures (PNG + PDF)
│   └── supp/                 # Supplementary map atlas
├── assets/                   # Fonts used in the figures (SIL Open Font Licence) and the README animation
├── requirements.txt
└── LICENSE
```

## Data sources

All sources are public. Files were downloaded on 2 December 2026.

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
| `socio/tiger/` | County and state boundaries | https://www2.census.gov/geo/tiger/ |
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

## License

The code is released under the [MIT License](LICENSE).

The data come from public sources, and their own terms apply. EIA, Census, USDA and USGS data are US government works. The OpenStreetMap extract and the IM3 atlas are under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/), and so is any data-centre layer built from them. Wikidata is CC0. The figure font, Source Sans 3, is under the SIL Open Font License (`assets/fonts/OFL.txt`).


## Contact

Questions about the data or code: please open a GitHub issue, or contact Shaurya Prakash, Virginia Tech.
