# Changelog

## Version 9 of the paper (December 2026): revision

The fleet was rebuilt and four analyses were added. Every result table, figure and number in the paper changed with the fleet; the direction of every finding is unchanged.

| Change | Script | Effect on the results |
|---|---|---|
| The fleet is a unit panel: every EIA-860 file from 1990 to 2025 is one observation of each unit, and fuel class and nameplate are taken from the file nearest to each year | `01_build_plants.py`, `common.py` | 38,477 units (was 36,351); distance to urban areas in 1970 20.6 km (was 21.2), in 2025 32.2 km (unchanged); a boiler later converted from coal to gas counts as coal while it burned coal |
| Records of one unit are joined across a change of generator ID or plant code only under two tested rules; the earlier rule (same state, opening year and capacity) joined 21% of the capacity of units that cannot be continuing units, the new rules 0.1% and 1.0% | `01_build_plants.py`, `06_validation.py` | `validation_link_placebo.csv`, `validation_fleet_reconstruction.csv` |
| Distance to each year's own urban land (HISDAC-US built-up areas; Census urbanized areas from 1990), to fixed city centres and to the largest cities | `03d_same_year_footprints.py` (new) | against same-year urban land the distance fell from 52.2 km in 1970 to 29.4 km in 2010 and rose to 35.6 km in 2025 |
| Output weights: nameplate × capacity factor by fuel, state and year | `03e_generation_weighted.py` (new) | the 1970–2025 increase is 10.3 km by output against 11.6 km by capacity; 3.1 against 6.0 km since 2010 |
| Intervals for changes between years, with the same bootstrap draw of plants in both years | `03f_change_intervals.py` (new) | `c1_change_intervals.csv` |
| Least distance from output to demand (optimal transport within interconnections) | `05e_supply_demand_distance.py` (new) | 97 km in 1970, 124 km in 1990, 103 km in 2025 |
| Resident distance reported as mean and median; fossil plants shown separately | `03_component1_distance.py` | median resident 14.0 km (1970) and 12.9 km (2025) from a plant of 50 MW or more |
| Host counties: electricity-only burden; every county given the national mix of tenure, building type and heating fuel; utility type and price (Form EIA-861); finer rural classes | `05c_host_counties.py`, `02d_utilities_eia861.py` (new) | expenditure difference $54 a year at baseline and −$9 with the national household mix |
| Pre-opening income: latest SAIPE year before opening (the year before from 1998); intervals resample counties; each county counted once at its first plant of a technology; hosts compared with later hosts in the same ring | `13_extensions.py`, `13b_income_sensitivity.py`, `02a_socio_saipe.py` | `c3_preopening_income_county_events.csv` |
| Data centres: records merged into campuses at 1 km and 2 km, floor-area weights, substation records without a voltage | `04_component2_datacenters.py` | `c2_datacenter_sensitivity.csv` |
| Queue: counties larger than 5,000 km² reported separately | `04_component2_datacenters.py` | `c1_queue_large_counties.csv` |
| State-flow check repeated with estimated output | `05b_demand_weighted_metrics.py`, `06_validation.py` | `validation_state_flows.csv` |
| Host counties over time: output ÷ own demand by county, 1960–2025, under four definitions; persistence; fuel mix; income against comparable counties, 1989–2023; residential price and bill against comparable counties in six years, 2000–2023 | `02e_utilities_eia861_years.py`, `05f_host_evolution.py`, `05g_figures_host_evolution.py` (new) | counties above ten times their own demand produced 33–42% of US output in every benchmark year with 1.6–2.0% of the population; average residential bill within 1.2% of comparable counties in every year; new Figure 15 (`fig31`) |
| Figures redrawn: 1950 shown with open markers, all-fuel series first, output-weighted series added, new Figure 11 (`fig29`) and `fig30` | `07_figures.py`, `14_supplement_figures.py`, `05d_figures_demand_hosts.py` | figures only |

## Version 8 of the paper (December 2026): corrections after a full rebuild from the raw files

Every table and figure was rebuilt from the raw files in a separate copy of the repository. Twelve defects were found and fixed, and the pipeline was re-run.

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

A filter meant to drop Alaska and Hawaii from the county population compared a numeric state code with text and kept their 35 counties. It was corrected in five scripts. Distances from plants to urban areas, the decomposition, the queue, data-centre and income results were unaffected; the population-weighted measures changed (the distance from residents to the nearest plant of at least 50 MW had been overstated).

## Commit behind the paper

The numbers in version 9 of the paper come from the commit that adds this file.
