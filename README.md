# Power plants, cities and host counties: Locational dynamics of US electricity generation, 1970–2025

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2b6cb0?style=for-the-badge" alt="MIT License"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13"></a>
  <img src="https://img.shields.io/badge/units-38%2C477-555555?style=for-the-badge" alt="38,477 generating units">
</p>

<p align="center">
  <img src="assets/concept.png" alt="Cities, generating capacity moving away from them along a lengthening transmission line, a tape measure comparing the distance then and now, and the households of the counties that host the plants, whose electricity bills are no lower than elsewhere" width="760">
</p>

<p align="center"><em>Replication code and data for measuring how far US generating capacity sits from cities and their residents, and what the counties that host it look like.</em></p>

---

## Main Findings

| | 1970 | 2025 | File |
|---|---|---|---|
| Mean distance from capacity to the nearest urban area (≥50,000 people) | 20.6 km | 32.2 km | `results/c1_capacity_weighted_metrics.csv` |
| Same, capacity-weighted median | 2.0 km | 17.2 km | `results/c1_median_and_storage.csv` |
| Same, without hydro | 13.9 km | 30.7 km | `results/c1_capacity_weighted_metrics.csv` |
| Same, weighted by the electricity each unit produces | 21.0 km | 31.2 km | `results/c1_generation_weighted_series.csv` |
| Distance to the Census urbanized areas of each census (about three-fifths of the fall is from newly designated areas) | 33.2 km (1990) | 26.0 km (2010) | `results/c1_same_year_footprints.csv`, `results/c1_urbanized_area_split.csv` |
| Distance to the built-up urban land of the same year, two rules for urban land | 38.6–52.2 km | 23.1–29.4 km (2010) | `results/c1_same_year_footprints.csv` |
| Least distance the year's output must travel to reach the year's demand, within interconnections | 97 km | 103 km (124 km in 1990) | `results/c1_supply_demand_distance.csv`, `results/c1_haul_intervals.csv` |
| Plants' shift minus residents' shift since 1970 (`relative_shift` in the files) | | 14.4 km (19.5 km without hydro) | `results/c1_relative_shift.csv` |
| Share of the fall in proximity that comes from plants moving, not people | | about 80% | `results/c1_plants_vs_people.csv` |
| Median data centre vs median resident, distance to a ≥230 kV substation | | 4.0 km vs 7.4 km | `results/c2_datacenter_distance_summary.csv` |
| Plants' shift minus the shift of modelled electricity demand since 1970 | | 11.9 km | `results/c1_demand_weighted_metrics.csv` |
| Mean distance counting plants, not megawatts: all plants (plants of 20 MW or more) | 43.2 km (27.2 km) | 29.7 km (39.1 km) | `results/validation_sensitivity.csv` |
| Share of US capacity in counties holding more than twice their share of US demand (their share of population) | 60% (11%) | 62% (11%) | `results/c3_capacity_concentration.csv` |
| Annual household electricity spending in counties generating over twice their own demand, minus comparable counties of the same state and metro status, with the national household mix (2020) | | −$9 (not different from zero; +$54 before the household mix is equalised) | `results/c3_host_costs_specifications.csv` |

<p align="center">
  <img src="figures/fig02_distance_to_urban_by_fuel.png" alt="Distance to the nearest urban area by fuel" width="46%">
  <img src="figures/fig21_relative_shift.png" alt="Mean distance from capacity and from residents to the nearest urban area" width="46%">
</p>
<p align="center"><sub>Left: distance from capacity to the nearest urban area, by fuel (paper Figure 3). Right: capacity against population since 1970 (paper Figure 6).</sub></p>

<p align="center">
  <img src="figures/fig28_host_counties.png" alt="Concentration of generation in surplus counties and household energy costs" width="760">
</p>
<p align="center"><sub>Counties whose share of US capacity exceeds their share of US electricity demand, and household energy costs in the counties that host generation (paper Figure 13).</sub></p>

---

## Interactive Figures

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

## 1. System Requirements

### Software Dependencies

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

Pinned versions are in [`requirements.txt`](requirements.txt).

### Tested On

| OS | Version |
|----|---------|
| macOS | 27 (arm64) |
| Ubuntu | 24.04 LTS (x86_64) |

Both with Python 3.13, full run from raw data.

### Hardware

- A normal laptop. No GPU needed.
- Internet is needed once, on the first run, to fetch two Census files (about 300 MB) and the DOE LEAD county files (about 780 MB unzipped), which exceed GitHub's file-size limit.
- The `02a` scripts also fetch a few small Census and USDA files if they are missing from `data_raw/socio/` (record layouts, table shells and the 2023 Rural-Urban Continuum Codes, about 6 MB together).
- Everything else is in the repository, including the eight HISDAC-US built-up layers that `03d` reads (48 MB in `data_raw/hisdac/BUA/`).

---

## 2. Installation Guide

### Instructions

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

---

## 3. Demo

Nothing to run for a quick look. Every number and figure of the paper is already in the repository:

| Folder | Contents |
|--------|----------|
| `results/` | The result tables (CSV), one or more per analysis step |
| `figures/` | Every figure of the paper and the supplement, as PNG |
| `figures/interactive/` | The two interactive figures (HTML) |

To make them yourself, run the full reproduction below.

---

## 4. Instructions for Use

### Full Reproduction

Run from the repository root:

```bash
bash run_all.sh
```

This one command runs the seven pipelines in order, from the raw files to every table and figure. Later steps read the outputs of earlier ones, keep the order if you run scripts one by one.

`run_all.sh` stops if a script fails. It saves the code commit, local changes, Python and package versions, script timings, skipped scripts, and any missing output tables in `results/run_manifest.json`. At the end, it records a SHA-256 checksum for each input file in `results/run_inputs.csv`.

Before starting, it checks for the three inputs that would require manual download if missing (they come with the repository). Only the HISDAC-US rasters are optional. To run without them, use `P5_SKIP_03D=1 bash run_all.sh`. This skips `03d` and leaves the same-year columns in `03e` and `03f` empty.

#### Pipeline 1: Build the inputs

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
| `01_build_plants.py` | **Builds the US generating fleet as a unit panel, 1950–2025.** Every EIA-860 file from 1990 to 2025 is one observation of each unit, retired units included. Each unit carries the fuel and capacity listed nearest to each year. Every join of two records into one unit is listed for review (`validation_link_review_queue.csv`, `validation_link_review_summary.csv`) |
| `01b_plant_generation.py` | Plant net generation, 2005–2025, for generation weighting |
| `02b_grid_dc_process_hifld.py` | Substations and transmission lines |
| `02b_grid_dc_process_eia860m_lbnl.py` | Planned units (EIA-860M) and the interconnection queue (LBNL) |
| `02b_grid_dc_process_uswtdb_uspvdb.py` | Wind turbine and solar databases |
| `02b_grid_dc_process_datacenters.py` | Data centres from OpenStreetMap and Wikidata |
| `02c_datacenters_merge_im3.py` | Merges them with the PNNL IM3 data-centre atlas (1,337 sites). Merges made on distance alone are listed for review (`validation_dc_merge_queue.csv`, `validation_dc_merge_rules.csv`) |
| `02b_grid_dc_retired_coal.py` | Retired coal plant sites |
| `02b_grid_dc_colocation_cases.py` | Documented data-centre / power-plant deals, with the state of the source check for each (`validation_colocation_review.csv`) |

#### Pipeline 2: Distance from capacity to urban areas

| Script | What it does | Outputs |
|---|---|---|
| `03_component1_distance.py` | Capacity-weighted distance to the nearest urban area, people within 50 km of each megawatt, residents' distance to the nearest plant. 95% bootstrap intervals | `c1_capacity_weighted_metrics.csv`, `c1_generation_weighted_metrics.csv`, `c1_people_to_plants.csv` |
| `03g_centroid_plants.py` | Plants with no coordinates in any file (placed at the population centre of their county): share of capacity and of plants, and the resident distance with and without them | `c1_centroid_plants.csv`, `c1_resident_distance_bounds.csv` |
| `03c_decomposition_historical.py` | Kitagawa split into fuel mix and siting within fuels, counterfactuals, test against each census year's own cities | `c1_decomposition.csv`, `c1_counterfactual_series.csv`, `c1_historical_geography.csv`, `c1_fuel_shares_and_means.csv`, `c1_decomposition_groupings.csv` |
| `03d_same_year_footprints.py` | Same distance against each year's own urban land: built-up land from HISDAC-US, Census urbanized areas of each census from 1990, fixed city centres and the edges of the largest cities | `c1_same_year_footprints.csv`, `c1_same_year_decomposition.csv`, `c1_footprint_calibration.csv` |
| `03e_generation_weighted.py` | The series weighted by electricity produced (nameplate × capacity factor of the fuel in its state and year), checked against plant output for 2005–2025 | `c1_generation_weighted_series.csv`, `c1_generation_decomposition.csv`, `c1_capacity_factors.csv`, `c1_capacity_factors_state.csv` |
| `03f_change_intervals.py` | 95% intervals for changes between years (paired bootstrap over plants) | `c1_change_intervals.csv` |
| `03h_urbanized_area_split.py` | The fall in distance against the Census urbanized areas of 1990, 2000 and 2010, split between growth of existing areas and newly designated ones. Also the main results against two other fixed references, the capacity-weighted median and the mean without storage | `c1_urbanized_area_split.csv`, `c1_reference_checks.csv`, `c1_median_and_storage.csv` |

#### Pipeline 3: Data centres and the queue

| Script | What it does | Outputs |
|---|---|---|
| `04_component2_datacenters.py` | Data centres against substations, plants and residents. Queue and planned units against today's fleet | `c2_*.csv`, `c1_queue_vs_fleet.csv`, `c1_eia860m_planned_metrics.csv` |
| `04b_queue_decomposition.py` | Queue against fleet, split into resource mix and siting within resources. Gas, solar, wind and storage requests by the year they entered the queue | `c1_queue_decomposition.csv`, `c1_queue_by_request_year.csv` |

#### Pipeline 4: Plants vs people, host-county income

| Script | What it does | Outputs |
|---|---|---|
| `13_extensions.py` | Plants' shift minus residents' shift, plants-vs-people (Shapley) split, barycentre, host-county income before opening, data centres inside urban areas | `c1_relative_shift.csv`, `c1_plants_vs_people.csv`, `c1_barycentre.csv`, `c3_preopening_income.csv`, `c2_within_ua.csv` |
| `13b_income_sensitivity.py` | The income comparison with other ring sizes, status rules and plant sizes | `c3_preopening_income_sensitivity.csv` |

#### Pipeline 5: Checks

| Script | What it does | Outputs |
|---|---|---|
| `03b_survivorship.py` | Fleet capacity against EIA's published totals, like with like (utility units against the utility-only series before 1989), and what the shortfall would do to the headline | `validation_capacity_vs_eia.csv`, `validation_coverage_like_for_like.csv` |
| `06_validation.py` | Second method (tracts, geodesic distance to the nearest urban area), record checks with the list of flagged records, the spot-check sample and the state of its review, sensitivity tests, comparison with Cirillo et al. (1977) | `validation_*.csv` |

#### Pipeline 6: Electricity demand, distance from plant to demand, host counties

People are not the same as electricity demand. This pipeline builds county electricity demand for 1960–2024, repeats the population-based measures with demand as the weight, and looks at the counties that host generation.

| Script | What it does | Outputs |
|---|---|---|
| `05a_demand_by_county.py` | County electricity demand by customer class, 1960–2024: state sales by class (EIA SEDS) shared to counties by population, industrial sales by manufacturing and mining employment (County Business Patterns). Checked against reported zone loads (PJM, MISO, CAISO, 2019–2023), the change in PJM zone loads (2015–2023), and each state's net interstate electricity flow | `data_processed/county_demand_1960_2024.parquet`, `validation_demand_zone_loads.csv`, `validation_demand_zone_trends.csv`, `validation_state_flows.csv` (and `_detail` files) |
| `02d_utilities_eia861.py` | Utility type (cooperative, public, investor-owned) and residential price by county, 2020 (Form EIA-861) | |
| `02e_utilities_eia861_years.py` | Same for 2000, 2005, 2010, 2015, 2020 and 2023: county residential price, use and bill per customer, and utility type | `data_processed/county_utilities_by_year.csv` |
| `05b_demand_weighted_metrics.py` | The population-based measures with total, residential, commercial or industrial demand as the weight, and the plants-versus-demand split | `c1_demand_weighted_metrics.csv`, `c1_demand_plants_vs_demand.csv` |
| `05c_host_counties.py` | Concentration of capacity relative to demand, 1970–2025. 2020 county net generation ÷ own demand against household income, electricity spending and energy burden (DOE LEAD 2022), within state and metro status, eight specifications, by ratio band and by main fuel. Connecticut enters as its nine planning regions | `c3_capacity_concentration.csv`, `c3_host_county_profile_2020.csv`, `c3_host_costs_specifications.csv`, `c3_host_costs_by_export_ratio.csv`, `c3_host_costs_by_table_group.csv`, `c3_host_costs_by_fuel.csv` |
| `05f_host_evolution.py` | Host counties over time: county output ÷ own demand in 1960–2025, persistence of host counties, fuel mix of their output, rurality, income and poverty against counties of the same state and metro status (1989–2023, SAIPE), residential price, use and bill (2000–2023, from `02e`) | `c3_host_evolution.csv`, `c3_host_persistence.csv`, `c3_host_fuel_mix.csv`, `c3_host_rurality.csv`, `c3_host_income_by_year.csv`, `c3_host_entry_effects.csv`, `c3_host_prices_by_year.csv`, `data_processed/county_export_ratio_panel.csv` |
| `05d_figures_demand_hosts.py` | Figures for this pipeline | `figures/fig27_distance_to_demand`, `figures/fig28_host_counties`, `figures/supp/S21_zone_trends_pjm.png` |
| `05g_figures_host_evolution.py` | Figures for the host counties over time | `figures/fig31_host_evolution`, `figures/fig32_host_income` |
| `05e_supply_demand_distance.py` | Least distance from plant output to county demand (optimal transport within interconnections, with national, NERC and balancing-authority checks), by interconnection and by fuel | `c1_supply_demand_distance.csv`, `c1_supply_demand_by_region.csv`, `c1_supply_demand_plants_vs_demand.csv`, `c1_supply_demand_by_fuel.csv`, `figures/fig29_supply_demand_separation` |
| `05i_haul_checks.py` | Checks on the least distance: capacity factors averaged over five years, plant-resampling ranges (200 redraws, about half an hour), each change split into siting, utilisation and demand | `c1_haul_averaged_factors.csv`, `c1_haul_intervals.csv`, `c1_haul_three_way.csv` |

#### Pipeline 7: Figures

| Script | Outputs |
|---|---|
| `07_figures.py` | `figures/fig*.png` |
| `14_supplement_figures.py` | `figures/supp/` (map atlas) and the remaining paper figures |
| `14b_figure_check.py` | Checks the figure files against `figure_manifest.csv`: `results/validation_figure_captions.csv` |
| `08b_interactive_figures.py` (run last) | `figures/interactive/` (Sankey diagram and county map as HTML, with PNG previews) |

The figure scripts also write a PDF (vector) next to each PNG when you run them. Only the PNGs are stored here. `figstyle.py` holds the page widths (90, 140 and 190 mm) and the finishing: no gridlines, a letter on each panel, no title and no notes in the image (they are in the captions, and the text taken off is kept in `figures/figure_text_removed.csv`).

### Expected Run Time (Full Reproduction)

**Expected run time for our code:** 30 to 70 minutes on a laptop, depending on what else it is doing, plus the one-time downloads. Two steps take most of it: `05i` (200 redraws of the plants for the least distance), 13 to 36 minutes, and `05e` (optimal transport), 4 to 13 minutes.

### Option to compare your run with our results

Copy the shipped tables first, run, then compare:

```bash
cp -r results results_shipped
bash run_all.sh
python 06b_rerun_compare.py results_shipped
```

`run_all.sh` does not make this comparison itself, because that would need data/tables of an earlier run. The script compares the list of files, the columns, the number of rows and every cell as it is written in the file, with no type guessing (for example, `001` and `1` are different cells, and an empty cell differs from the text `NA`). Columns of text and whole numbers (identifiers, years, counts) must match exactly for this to be accurate. A tolerance (relative 1e-9 by default; set it with `--rtol` and `--atol`) applies only to columns of decimal numbers. The script prints a table and exits with status 1 if any table differs or is missing. It also writes `results/validation_rerun.csv` and `results/rerun_check.json`, these two are yours and are not stored in the repository.

A re-run that matches shows that the code gives the same tables again. It does not show that the tables are factually right: for this, please refer to Pipeline 5 and the review records.

Expectations after running the code. On another machine most tables agree within the tolerance without being identical (differences near 1e-12, from the order of floating-point sums), and one table can differ beyond it: `c1_supply_demand_by_fuel.csv`. The least total distance is the same, but more than one assignment of output to demand attains it, and a fuel's mean distance differed by up to 0.04 km between a macOS and a Linux run.

### Review records

The pipeline only prepares the lists for review, it does not review anything. Candidates are written to `results/`. What a person decided after checking them is kept in `review/`, and no script writes there. A candidate is `unreviewed` until someone checked it against a source and wrote down the source, their name and the decision.

| Candidates (`results/`) | Decisions (`review/`) | Used by |
|---|---|---|
| `validation_spotcheck_sample.csv`, a fixed random sample of 30 plants; state in `validation_spotcheck_review.csv` | `spotcheck_review.csv` | `06_validation.py` |
| `validation_anomalies.csv`, the records flagged by the checks | `anomaly_review.csv` | `06_validation.py` |
| `validation_link_review_queue.csv`, every join of generator records | `generator_link_review.csv` | `01_build_plants.py`: a rejected join is not made |
| `validation_dc_merge_queue.csv`, data-centre merges made on distance alone | `datacentre_merge_review.csv` | `02c_datacenters_merge_im3.py`: a rejected merge is not made |
| `validation_colocation_review.csv`, the co-location cases and their cited sources | `colocation_case_review.csv` | `02b_grid_dc_colocation_cases.py` |
| `validation_figure_captions.csv`, every figure with the hash of its file | `figure_caption_review.csv` | `14b_figure_check.py` |

`review/README.md` gives the columns and how to record a check.

### Where each figure and table in the paper comes from

`figure_manifest.csv` is the record of the figures: for each file, the number it carries in the paper, the script that draws it and the result tables it reads. File names do not change when the paper is renumbered, only the manifest does.

| Paper | File |
|---|---|
| Figure 1, Figures S1–S10 | Method diagrams (drawn, not computed) |
| Figure 2 | `figures/fig26_new_capacity_by_distance.png` |
| Figure 3 | `figures/fig02_distance_to_urban_by_fuel.png` |
| Figure 4 | `figures/fig22_cdf_capacity_population.png` |
| Figure 5 | `figures/fig19_decomposition.png` |
| Figure 6 | `figures/fig21_relative_shift.png` |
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
| Table 2a, Table 2b | `c1_capacity_weighted_metrics.csv`, `c1_resident_distance_bounds.csv`, `c1_generation_weighted_series.csv`, `c1_people_to_plants.csv`, `c1_relative_shift.csv` |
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

---

## Directory Structure

```
.
├── run_all.sh                # Runs everything in order and records the run (results/run_manifest.json)
├── paths.py                  # Where the project lives (found automatically)
├── common.py                 # Shared helpers: fuel classes and colours, distance functions
├── figstyle.py               # How figures are finished and saved
├── provenance.py             # Code version, software and input hashes for the run record
├── review_records.py         # Reads the review tables
├── 01_*.py, 02*_*.py         # Pipeline 1: build the inputs
├── 03*_*.py, 04*_*.py, 13*_*.py  # Pipelines 2–4: the analysis
├── 03b_*.py, 06_*.py         # Pipeline 5: checks
├── 05*_*.py                  # Pipeline 6: electricity demand, plant-to-demand distance, host counties
├── 07_figures.py, 14*_*.py   # Pipeline 7: figures and the figure check
├── 08b_*.py                  # Interactive figures
├── 06b_rerun_compare.py      # Optional: compare your run with the shipped tables
│
├── data_raw/                 # Source files, as downloaded (see Data Sources)
├── data_processed/           # Built by Pipeline 1 (not stored in git)
├── results/                  # Result tables behind every number in the paper
├── figures/                  # Paper and supplement figures (PNG)
│   ├── supp/                 # Supplementary map atlas
│   └── interactive/          # Interactive HTML figures and their previews
├── review/                   # What a person checked against a source (never written by a script)
├── figure_manifest.csv       # Each figure file: number in the paper, script, tables read
├── assets/                   # Fonts used in the figures and the drawing at the top of this page (schematic, not to scale)
├── requirements.txt          # Pinned Python dependencies
└── LICENSE
```

---

## Data Sources

All sources are public.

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

## License

The code is released under the [MIT License](LICENSE).

The data come from public sources, and their own terms apply. Users are responsible with following all terms and conditions. EIA, Census, USDA and USGS data are US government works. The OpenStreetMap extract and the IM3 atlas are under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/), and so is any data-centre layer built from them. Wikidata is CC0. SEDS and County Business Patterns are US government works. The zone-load files come from Feng and You's Data-Center-Equality repository under the MIT License (notice in `data_raw/zone_loads/LICENSE_Data-Center-Equality.txt`). The DOE LEAD data are under CC BY 4.0. The figure font, Source Sans 3, is under the SIL Open Font License (`assets/fonts/OFL.txt`). The base geography embedded in the county map (`assets/topojson/usa_110m.json`, from sane-topojson, built on Natural Earth) is under the MIT License (`assets/topojson/LICENSE_sane-topojson.txt`).

---

## Contact

Questions about the data or code: please open a GitHub issue, or contact Shaurya Prakash, Virginia Tech.
