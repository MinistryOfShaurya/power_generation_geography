# Generation Sprawl in the United States, 1950–2025

**How generating capacity shifted relative to urban areas**

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2b6cb0?style=for-the-badge" alt="MIT License"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13"></a>
  <img src="https://img.shields.io/badge/period-1950%E2%80%932025-e5751f?style=for-the-badge" alt="1950–2025">
  <img src="https://img.shields.io/badge/units-38%2C477-555555?style=for-the-badge" alt="38,477 generating units">
</p>

<p align="center">
  <img src="assets/concept.png" alt="Cities, generating capacity moving away from them along a lengthening transmission line, a tape measure comparing the distance then and now, and the households of the counties that host the plants, whose electricity bills are no lower than elsewhere" width="760">
</p>

<p align="center"><em>Replication code and data for measuring how far US generating capacity sits from cities and their residents, every decade from 1950 to 2025.</em></p>

---

## Main Findings

| | 1970 | 2025 | File |
|---|---|---|---|
| Distance from the average megawatt to the nearest urban area (≥50,000 people) | 20.6 km | 32.2 km | `results/c1_capacity_weighted_metrics.csv` |
| The same, capacity-weighted median (half of capacity lies within this distance) | 2.0 km | 17.2 km | `results/c1_median_and_storage.csv` |
| The same, excluding hydro | 13.9 km | 30.7 km | `results/c1_capacity_weighted_metrics.csv` |
| The same, weighted by the electricity each unit produces | 21.0 km | 31.2 km | `results/c1_generation_weighted_series.csv` |
| Distance to the Census urbanized areas of each census (about three-fifths of the fall comes from places newly classed as urbanized, most of it at the 2000 change of criteria; urban growth after 2010 is not observed) | 33.2 km (1990) | 26.0 km (2010) | `results/c1_same_year_footprints.csv`, `results/c1_urbanized_area_split.csv` |
| Distance to the built-up urban land of the same year, two rules for urban land | 38.6–52.2 km | 23.1–29.4 km (2010) | `results/c1_same_year_footprints.csv` |
| Least distance that the year's output must travel to reach the year's demand, within interconnections (higher in 1990 than in 1970 and has not risen since; the later fall is in the Western Interconnection) | 97 km | 103 km (124 km in 1990) | `results/c1_supply_demand_distance.csv`, `results/c1_haul_intervals.csv` |
| Relative sprawl: plants' move minus people's move, since 1970 | | 14.4 km (19.5 km excl. hydro) | `results/c1_relative_sprawl.csv` |
| Share of the fall in proximity caused by plants moving, not people | | about 80% | `results/c1_plants_vs_people.csv` |
| Median data centre vs median resident to a ≥230 kV substation | | 4.0 km vs 7.4 km | `results/c2_datacenter_distance_summary.csv` |
| Relative sprawl since 1970 with modelled electricity demand, not population, as the weight (the sign is robust; the size depends on the demand model) | | 11.9 km | `results/c1_demand_weighted_metrics.csv` |
| Mean distance counting plants, not megawatts: all plants (plants of 20 MW or more) | 43.2 km (27.2 km) | 29.7 km (39.1 km) | `results/validation_sensitivity.csv` |
| Share of US capacity in counties holding more than twice their share of US demand (their share of population) | 60% (11%) | 62% (11%) | `results/c3_capacity_concentration.csv` |
| Annual household electricity spending in counties generating over twice their own demand, minus comparable counties in the same state and with the same metro status, every county given the national mix of tenure, building type and heating fuel (2020) | | −$9 (not different from zero; +$54 before the household mix is equalised) | `results/c3_host_costs_specifications.csv` |

<p align="center">
  <img src="figures/fig02_distance_to_urban_by_fuel.png" alt="Distance to the nearest urban area by fuel" width="46%">
  <img src="figures/fig21_relative_sprawl.png" alt="Mean distance from capacity and from residents to the nearest urban area, and relative generation sprawl" width="46%">
</p>
<p align="center"><sub>Left: distance from capacity to the nearest urban area, by fuel (paper Figure 3). Right: capacity against population, and relative generation sprawl since 1970 (paper Figure 6).</sub></p>

<p align="center">
  <img src="figures/fig28_host_counties.png" alt="Concentration of generation in surplus counties and household energy costs" width="760">
</p>
<p align="center"><sub>Counties whose share of US capacity exceeds their share of US electricity demand, and household energy costs in the counties that host generation (paper Figure 13).</sub></p>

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
| scipy | 1.18.1 | connected urban patches, nearest-neighbour search |
| rasterio | 1.5.2 | HISDAC-US built-up rasters |
| POT | 0.9.7 | optimal transport: least distance from output to demand |
| matplotlib | 3.11.2 | figures |
| openpyxl, xlrd | 3.1.5, 2.0.2 | EIA and Census Excel files (.xlsx, .xls) |
| pyarrow | 26.0.1 | Parquet files |
| requests | 2.34.2 | fetching the Census and DOE LEAD files that are too big for GitHub |
| statsmodels | 0.15.0 | host-county regressions (weighted least squares, clustered errors) |
| plotly | 5.24.1 | interactive figures on this page |
| playwright (optional) | 1.63.0 | PNG previews of the interactive figures |
| python-pptx (optional) | 1.0.2 | the drawing at the top of this page as editable PowerPoint shapes |

Pinned versions are in `requirements.txt`.

**Tested on:** macOS 27 (arm64) and Ubuntu 24.04 LTS (x86_64), Python 3.13: full run from raw data.
**Hardware:** a normal laptop. No GPU.
**Internet:** needed once, on the first run, to fetch two Census files (about 300 MB) and the DOE LEAD county files (about 780 MB unzipped) that are over GitHub's file-size limit. Everything else is in the repository, including the eight HISDAC-US built-up layers that `03d` reads (48 MB in `data_raw/hisdac/BUA/`).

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

To make them yourself, run the full reproduction below. It takes 30 to 70 minutes.

## 4. Full reproduction

Run from the repository root:

```bash
bash run_all.sh
```

This runs seven pipelines in order. Later steps read the outputs of earlier ones, so keep the order.

**Expected run time:** 30 to 70 minutes on a laptop, depending on what else it is doing, plus the one-time downloads. Two steps take most of it: `05i` (200 redraws of the plants for the least distance) 13 to 36 minutes and `05e` (optimal transport) 4 to 13 minutes.

**Checking your run against ours:** copy the shipped tables first, run, then compare:

```bash
cp -r results results_shipped
bash run_all.sh
python 06b_rerun_compare.py results_shipped
```

The script compares the list of files, the columns, the positions of missing values and every cell. It prints a table, writes `results/validation_rerun.csv`, and exits with status 1 if any table differs by more than the tolerance (relative 1e-9 by default; set it with `--rtol` and `--atol`). Two runs gave 52 identical tables and five that agree within the tolerance (the data-centre tables, where the order of a spatial join changes the last digits).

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
| `01_build_plants.py` | **Rebuilds the US generating fleet as a unit panel, 1950–2025**: every EIA-860 file from 1990 to 2025 is one observation of each unit, so retired units are restored and each unit carries the fuel and capacity listed nearest to each year (see the note in the script) |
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
| `03g_centroid_plants.py` | Plants with no coordinates in any file, which 01 places at the population centre of their county: share of capacity and of plants by year and fuel; the resident distance with and without them (lower and upper bound); the same distance from census tracts for 2020 and 2025 | `c1_centroid_plants.csv`, `c1_resident_distance_bounds.csv` |
| `03c_decomposition_historical.py` | Kitagawa split into fuel mix and siting within fuels; counterfactuals; test against each census year's own cities | `c1_decomposition.csv`, `c1_counterfactual_series.csv`, `c1_historical_geography.csv`, `c1_fuel_shares_and_means.csv`, `c1_decomposition_groupings.csv` (the same split with fuel classes merged and with other entry thresholds) |
| `03d_same_year_footprints.py` | The same distance against each year's own urban land: built-up land from HISDAC-US (rule calibrated to the 2010 urbanized areas, and refitted to those of 1990 and 2000 as a check), Census urbanized areas of each census from 1990, fixed city centres and the edges of the largest cities | `c1_same_year_footprints.csv`, `c1_same_year_decomposition.csv`, `c1_footprint_calibration.csv` |
| `03e_generation_weighted.py` | The series weighted by electricity produced: nameplate × the capacity factor of the fuel in its state and year; checked against plant output for 2005–2025 | `c1_generation_weighted_series.csv`, `c1_generation_decomposition.csv`, `c1_capacity_factors.csv`, `c1_capacity_factors_state.csv` |
| `03f_change_intervals.py` | 95% intervals for changes between years (paired bootstrap over plants) | `c1_change_intervals.csv` |
| `03h_urbanized_area_split.py` | The fall in distance against the Census urbanized areas of 1990, 2000 and 2010, split between areas that overlap a 1990 area (growth of existing areas) and areas that do not (newly designated); the headline and relative sprawl against two other fixed references (edges of the 1990 urbanized areas, centres of the 2020 urban areas); the capacity-weighted median and the mean without storage | `c1_urbanized_area_split.csv`, `c1_reference_checks.csv`, `c1_median_and_storage.csv` |

### Pipeline 3: data centres and the queue

| Script | What it does | Outputs |
|---|---|---|
| `04_component2_datacenters.py` | Data centres against substations, plants and residents; queue and planned units against today's fleet | `c2_*.csv`, `c1_queue_vs_fleet.csv`, `c1_eia860m_planned_metrics.csv` |
| `04b_queue_decomposition.py` | Queue against fleet, split into resource mix and siting within resources (matched categories); gas, solar, wind and storage requests by the year they entered the queue | `c1_queue_decomposition.csv`, `c1_queue_by_request_year.csv` |

### Pipeline 4: relative sprawl, plants vs people, host-county income

| Script | What it does | Outputs |
|---|---|---|
| `13_extensions.py` | Relative sprawl, plants-vs-people (Shapley) split, barycentre, host-county income before opening, data centres inside urban areas | `c1_relative_sprawl.csv`, `c1_plants_vs_people.csv`, `c1_barycentre.csv`, `c3_preopening_income.csv`, `c2_within_ua.csv` |
| `13b_income_sensitivity.py` | The income comparison with other ring sizes, status rules and plant sizes | `c3_preopening_income_sensitivity.csv` |

### Pipeline 5: checks

| Script | What it does | Outputs |
|---|---|---|
| `03b_survivorship.py` | Rebuilt fleet against EIA's published capacity totals; the same comparison like with like (utility units against the utility-only series before 1989) and what the shortfall would do to the headline | `validation_capacity_vs_eia.csv`, `validation_coverage_like_for_like.csv` |
| `06_validation.py` | Second method (tracts, geodesic distances), coordinate spot checks, sensitivity tests, comparison with Cirillo et al. (1977) | `validation_*.csv` |
| `06b_rerun_compare.py` | Compares a re-run with a saved set of results | `validation_rerun.csv` |

### Pipeline 6: electricity demand, distance from plant to demand, host counties

People are not the same as electricity demand, so this pipeline rebuilds county electricity demand for 1960–2024, repeats the population-based measures with demand as the weight, and asks what the counties that host generation look like.

| Script | What it does | Outputs |
|---|---|---|
| `05a_demand_by_county.py` | County electricity demand by customer class, 1960–2024: each state's sales by class (EIA SEDS) shared to counties by population, industrial sales by manufacturing and mining employment (County Business Patterns). Checked against reported zone loads (PJM, MISO, CAISO, 2019–2023), against the change in PJM zone loads (2015–2023), and against each state's net interstate electricity flow | `data_processed/county_demand_1960_2024.parquet`, `validation_demand_zone_loads.csv`, `validation_demand_zone_trends.csv`, `validation_state_flows.csv` (and `_detail` files) |
| `02d_utilities_eia861.py` | Utility type (cooperative, public, investor-owned) and residential price by county, 2020 (Form EIA-861) |
| `02e_utilities_eia861_years.py` | The same for 2000, 2005, 2010, 2015, 2020 and 2023: county residential price, use and bill per customer, and utility type (Form EIA-861 files `f86100`, `f86105`, `f86110`, `f8612015`, `f8612020`, `f8612023` in `data_raw/eia861/`) | `data_processed/county_utilities_by_year.csv` |
| `05b_demand_weighted_metrics.py` | Relative sprawl, people within 50 km and distance to the nearest plant ≥50 MW, with total, residential, commercial or industrial demand as the weight; the plants-versus-demand split | `c1_demand_weighted_metrics.csv`, `c1_demand_plants_vs_demand.csv` |
| `05c_host_counties.py` | Concentration of capacity relative to demand, 1970–2025; 2020 county net generation (signed, so pumped storage and station use count against it) ÷ own demand against household income, electricity spending and energy burden (DOE LEAD 2022), within state and metro status, eight specifications, by ratio band and by main fuel. Connecticut enters as the nine planning regions that LEAD 2022 and RUCC 2023 use, with its demand moved from the old counties by 2020 tract population | `c3_capacity_concentration.csv`, `c3_host_county_profile_2020.csv`, `c3_host_costs_specifications.csv`, `c3_host_costs_by_export_ratio.csv`, `c3_host_costs_by_table_group.csv` (the groups of the paper's table: 0.5–2, 2–10, above 10), `c3_host_costs_by_fuel.csv` |
| `05f_host_evolution.py` | Host counties over time: county output ÷ own demand in 1960–2025 under four definitions; persistence of host counties; fuel mix of their output; rurality; income and poverty against counties of the same state and metro status, 1989–2023 (SAIPE); residential price, use and bill against the same counties in six years, 2000–2023 (from `02e`); counties that became hosts against counties that did not | `c3_host_evolution.csv`, `c3_host_persistence.csv`, `c3_host_fuel_mix.csv`, `c3_host_rurality.csv`, `c3_host_income_by_year.csv`, `c3_host_entry_effects.csv`, `c3_host_prices_by_year.csv`, `data_processed/county_export_ratio_panel.csv` |
| `05d_figures_demand_hosts.py` | Figures for this pipeline | `figures/fig27_distance_to_demand`, `figures/fig28_host_counties`, `figures/supp/S21_zone_trends_pjm.png` |
| `05g_figures_host_evolution.py` | Figures for the host-county results over time: who hosts, and income against comparable counties | `figures/fig31_host_evolution`, `figures/fig32_host_income` |
| `05e_supply_demand_distance.py` | Least distance from plant output to county demand (optimal transport within interconnections; national, NERC and balancing-authority checks), by interconnection and by fuel, and the split of each change between the fleet and demand | `c1_supply_demand_distance.csv`, `c1_supply_demand_by_region.csv`, `c1_supply_demand_plants_vs_demand.csv`, `c1_supply_demand_by_fuel.csv`; `figures/fig29_supply_demand_separation` |
| `05i_haul_checks.py` | Checks on the least distance: capacity factors averaged over five years; plant-resampling ranges (200 redraws, about half an hour); each change split into siting, utilisation and demand | `c1_haul_averaged_factors.csv`, `c1_haul_intervals.csv`, `c1_haul_three_way.csv` |

### Pipeline 7: figures

| Script | Outputs |
|---|---|
| `07_figures.py` | `figures/fig*.png` and `.pdf` |
| `14_supplement_figures.py` | `figures/supp/` (map atlas) and the remaining paper figures |

### Front-page figures (run last)

| Script | Outputs |
|---|---|
| `08a_concept_diagram.py` | `assets/concept.png` (the drawing at the top of this page; schematic, not to scale) and `assets/concept_editable.pptx` (the same drawing as editable PowerPoint shapes, one group per element) |
| `08b_interactive_figures.py` | `figures/interactive/` (Sankey diagram and county map as HTML, with PNG previews) |

The county map reads the county table written by `05c_host_counties.py`. Both HTML pages are self-contained and open offline.

### Where each figure and table in the paper comes from

Every figure is also saved as PDF (vector) beside the PNG. `figstyle.py` holds the page widths (90, 140 and 190 mm) and the finishing: no gridlines, a letter on each panel and no title, and no notes or sources in the image (they are in the captions). It also sets the type (Helvetica or Arial, 5.5 to 7 pt), the line weights and the palette: red for the subject of a figure, blue for the comparison, then teal, ochre and purple; each fuel keeps one colour in every figure (`common.py`).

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
| Figure 11 | `figures/fig29_supply_demand_separation.png` |
| Figure 12 | `figures/fig06_queue_vs_fleet.png` |
| Figure 13 | `figures/fig28_host_counties.png` |
| Figure 14 | `figures/fig31_host_evolution.png` |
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
| Figures S35–S36 | Method diagrams (drawn, not computed) |
| Figure S37 | `figures/fig30_footprint_sensitivity.png` |
| Figure S38 | `figures/fig25_within_ua_datacentres.png` |
| Figure S39 | `figures/fig24_preopening_income.png` |
| Figure S40 | `figures/fig32_host_income.png` |
| Figure S41 | `figures/fig09_datacentre_ecdf.png` |
| Table 2a, Table 2b | `c1_capacity_weighted_metrics.csv`, `c1_resident_distance_bounds.csv`, `c1_generation_weighted_series.csv`, `c1_people_to_plants.csv`, `c1_relative_sprawl.csv` |
| Table 3, Table S7 | `c1_decomposition.csv` |
| Table 4 | `c3_host_county_profile_2020.csv` |
| Table S9, Table S26 | `c3_preopening_income.csv`, `c3_preopening_income_county_events.csv` |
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
| Table S18 | `c1_change_intervals.csv` |
| Table S19 | `c1_same_year_footprints.csv`, `c1_footprint_calibration.csv` |
| Table S20 | `c1_generation_weighted_series.csv`, `c1_generation_decomposition.csv` |
| Table S21 | `c1_supply_demand_distance.csv`, `c1_supply_demand_by_region.csv`, `c1_supply_demand_plants_vs_demand.csv`, `c1_supply_demand_by_fuel.csv` |
| Table S22 | `validation_fleet_reconstruction.csv`, `validation_link_placebo.csv` |
| Table S23 | `c2_datacenter_sensitivity.csv` |
| Table S24 | `c3_host_utilities.csv` |
| Table S25 | `c3_preopening_income_county_events.csv` |
| Table S27 | `c3_host_evolution.csv` |
| Table S28 | `c3_host_persistence.csv` |
| Table S29 | `c3_host_fuel_mix.csv` |
| Table S30 | `c3_host_income_by_year.csv` |
| Table S31 | `c3_host_entry_effects.csv` |
| Table S32 | `c3_host_prices_by_year.csv` |
| Tables S33, S34 | `c1_centroid_plants.csv`, `c1_resident_distance_bounds.csv` |
| Table S35 | `validation_coverage_like_for_like.csv` |
| Table S36 | `c1_footprint_calibration_by_year.csv` |
| Tables S37–S39 | `c1_haul_averaged_factors.csv`, `c1_haul_intervals.csv`, `c1_haul_three_way.csv` |
| Tables S40, S41 | `c1_queue_decomposition.csv`, `c1_queue_by_request_year.csv` |
| Table S42 | `c3_host_income_change.csv` |
| Tables S43, S44 | data sources and evidence behind each result (text tables; see Data sources below) |
| Table S45 | `c2_datacenter_distance_summary.csv` |
| Table S46 | `c1_urbanized_area_split.csv` |
| Table S47 | `c1_decomposition_groupings.csv` |
| Table S48 | `c1_reference_checks.csv` |
| Table S49 | `c3_host_evolution.csv`, `c3_host_county_profile_2020.csv`, `c3_capacity_concentration.csv` |
| Table S6 (rows without storage and for the median), Table 2a (median) | `c1_median_and_storage.csv`, `c1_capacity_weighted_metrics.csv` |

All result files are in `results/`. `figures/supp/` also holds regional close-up maps (S07–S13) that are not in the paper.

## Directory structure

```
.
├── paths.py                  # Where the project lives (found automatically)
├── common.py                 # Shared helpers: fuel classes and colours, distance functions
├── figstyle.py               # How figures are finished and saved (page widths, no notes in the image)
├── run_all.sh                # Runs everything in order
├── 01_*.py, 02*_*.py         # Pipeline 1: build the inputs
├── 03*_*.py, 04_*.py, 13*_*.py   # Pipelines 2–4: the analysis
├── 03b_*.py, 06*_*.py        # Pipeline 5: checks
├── 07_figures.py, 14_*.py    # Pipeline 7: figures
├── 05*_*.py                  # Pipeline 6: electricity demand, plant-to-demand distance, host counties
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
├── CHANGELOG.md              # What changed between versions of the paper, and every correction to the code
└── LICENSE
```

## Changes

`CHANGELOG.md` lists what changed in each version of the paper and every correction made to the code, with its effect on the results.

## Data sources

All sources are public. Files were downloaded again on 15-16 November 2026.

### Power plants: `data_raw/eia860_2025/`, `eia860_hist/`, `eia860a/`, `eia860b/`, `eia923/`, `eia860m/`, `mer_t0707a.csv`, `mer_t0702a.csv`

| Item | Description | Source |
|---|---|---|
| `eia860_2025/` | EIA-860 2025 final: every unit operating, planned or retired, and plant coordinates | https://www.eia.gov/electricity/data/eia860/ |
| `eia860_hist/e2001 … e2024/` | EIA-860 releases of 2001, 2005, 2008, 2010, 2013, 2016, 2019, 2022 and 2024: each is one observation of every unit (fuel, nameplate, status), with retired-unit records and the coordinates of plants since dropped | same page, archive |
| `eia860a/`, `eia860b/` | EIA-860A (utilities, 1990–1997) and EIA-860B (non-utilities, 1998): one observation of every unit per file, and units retired before 2001 | same page, archive |
| `eia923/` | Plant net generation (EIA-906/920 for 2005, EIA-923 for 2010–2025) | https://www.eia.gov/electricity/data/eia923/ |
| `eia860m/october_generator2026.xlsx` | Monthly generator inventory: planned units and retirement records | https://www.eia.gov/electricity/data/eia860m/ |
| `mer_t0707a.csv` | EIA Monthly Energy Review Table 7.7a: published capacity totals, for the coverage check | https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T07.07A |
| `mer_t0702a.csv` | EIA Monthly Energy Review Table 7.2a: net generation by source since 1949, for the capacity factors | https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T07.02A |

### Population and places: `data_raw/census/`, `data_raw/socio/`

| Item | Description | Source |
|---|---|---|
| `census/cencounts.csv` | County population 1900–1990 | https://data.nber.org/census/population/cencounts/cencounts.csv |
| `census/CenPop20*_Mean_*.txt` | County and tract population centres, 2010 and 2020 | https://www2.census.gov/geo/docs/reference/cenpop2020/ |
| `socio/popest/` | County population estimates 1970–2020 (intercensal) | https://www2.census.gov/programs-surveys/popest |
| `socio/urban_areas/` | 2020 and 2010 Census urban areas and their population lists; urbanized areas of 1990 and 2000 (`ua99_d00_shp.zip` and the 1990 file) | https://www2.census.gov/geo/tiger/ |
| `hisdac/BUA/BUA_1950.tif` … `BUA_2015.tif` (the eight layers used, stored; the full archive is `BUA.tar.gz` at the link) | HISDAC-US built-up areas, 250 m grid, every five years (Uhl and Leyk) | https://doi.org/10.7910/DVN/J6CYUJ |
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

### Electricity demand, household energy costs and utilities: `data_raw/eia_seds/`, `cbp/`, `zone_loads/`, `lead/`, `eia861/`

| Item | Description | Source |
|---|---|---|
| `eia_seds/use_all_phy.csv`, `use_all_btu.csv`, `codes.csv` | State Energy Data System, 1960–2024: electricity sales by customer class, and net interstate flows | https://www.eia.gov/state/seds/ |
| `cbp/cbp86co.zip` … `cbp19co.zip` | County Business Patterns, 1986, 1990, 2000, 2010 and 2019: manufacturing and mining employment (read from the zip files) | https://www.census.gov/programs-surveys/cbp.html |
| `zone_loads/{PJM,MISO,CAISO,ERCOT}/02_load_by_zone_and_class.xlsx`, `zone_loads/county_to_iso_or_city.csv` | Annual load by zone and customer class, and the share of each county in each zone, from Feng and You's Data-Center-Equality v1.0.0. The ERCOT file has no reported totals for 2019–2023, so the check uses PJM, MISO and CAISO | https://doi.org/10.5281/zenodo.23019736 |
| `lead/` (not stored; downloaded on the first run) | DOE Low-Income Energy Affordability Data (LEAD) Tool, 2022 update: county household income and energy spending by area-median-income band | https://data.openei.org/submissions/6219 |
| `eia861/f8612020.zip` | Form EIA-861, 2020: utility service territories, ownership, residential sales and revenue | https://www.eia.gov/electricity/data/eia861/ |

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
