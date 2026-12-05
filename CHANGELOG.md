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

## Version 9 of the paper, second pass (December 2026): checks asked for in review

The fleet build was made independent of the machine and the whole pipeline was rerun. Three small units carry a different generator label and the fleet differs by under 1 MW in 2000 and 2010; no number quoted in the paper changed.

| Change | Script | Effect on the results |
|---|---|---|
| Every sort in the fleet build is stable, and the two sorts that rank candidate joins break ties by plant code and generator ID | `01_build_plants.py` | the build no longer depends on the processor; fleet of 2010 differs by 0.1 MW |
| The join of generator IDs within a plant is counted by the condition it met | `01_build_plants.py` | three new rows in `validation_fleet_reconstruction.csv` |
| Plants with no coordinates, placed at county population centres: share by year and fuel; resident distance with and without them; census-tract check | `03g_centroid_plants.py` (new) | 4.6% of 1970 capacity, none from 2020; the 1970 median resident distance lies between 14.0 and 15.8 km |
| Coverage of the early fleet compared like with like (utility units against the utility-only series before 1989) | `03b_survivorship.py` | full coverage is a ratio of about 1.1; the fossil fleet is about 7% short in 1970 and 10% in 1960 |
| The rule for urban land refitted to the urbanized areas of 1990 and 2000; distance to the 2010 urbanized areas held fixed | `03d_same_year_footprints.py` | `c1_footprint_calibration_by_year.csv`; two new series in `c1_same_year_footprints.csv` |
| Least distance from output to demand: five-year capacity factors, plant-resampling ranges, three-way split of each change | `05i_haul_checks.py` (new) | the rise to 1990 appears with averaged factors, but its plant-resampling range is wide (−5 to +50 km); the fall since 1990 is in the Western Interconnection |
| Queue against fleet split into resource mix and siting within resources; requests by year of entry | `04b_queue_decomposition.py` (new) | nearly all of the 11.5 km difference is siting within resources |
| Change in income of the 2020 host counties, 1989–2023, as one test | `05f_host_evolution.py` | `c3_host_income_change.csv` |
| `run_all.sh` checks for inputs that are not fetched automatically; `03e` and `03f` run without the HISDAC-US rasters | `run_all.sh`, `03e_generation_weighted.py`, `03f_change_intervals.py` | none |
| Figures restyled: no gridlines, panel letters in place of titles, notes and sources moved to the captions, page widths in mm, vector PDF saved beside PNG | `figstyle.py` (new), `07_figures.py`, `14_supplement_figures.py`, `05d_figures_demand_hosts.py`, `05g_figures_host_evolution.py` | figures only |
| Figure type, line weights and palette set in one place (Helvetica or Arial at 5.5 to 7 pt; red, blue, teal, ochre, purple in place of the single dark red); axis and legend labels written out in full | `figstyle.py`, `07_figures.py`, `14_supplement_figures.py`, `05d_figures_demand_hosts.py`, `05g_figures_host_evolution.py` | figures only |
| Plant-resampling bands on Figures 3a and 8a; size key on Figure 2; Figure 9a and 9b on one scale; Figure 12 in matched resource classes; residents curve in Figure 13c; like-for-like contrast in Figure 14c | `07_figures.py`, `05d_figures_demand_hosts.py` | figures only |
| The host-county figure has three panels (share, fuel mix, persistence); income against comparable counties is a separate figure | `05g_figures_host_evolution.py` | `fig31_host_evolution`, `fig32_host_income`; figures only |
| Figure 9b marks the points measured against 2015 land; Figure 11 shows averaged factors and reported output by interconnection, with the axis in km | `07_figures.py` | figures only |

## Version 9 of the paper, third pass (December 2026): checks asked for in the fourth review

No headline number changed. Three secondary results are stated more narrowly, the median is reported beside the mean, and the data-centre component moved from the main text to the supplement, so Figures 14 and 15 of the paper became Figures 13 and 14 and Table 5 became Table 4.

| Change | Script | Effect on the results |
|---|---|---|
| The fall in distance against the Census urbanized areas of 1990–2010 is split between areas that overlap a 1990 area and areas that do not | `03h_urbanized_area_split.py` (new) | for the fleet of 1990, 2.9 km of the 7.8 km comes from the growth of existing areas and 4.9 km (63%) from newly designated areas, most of it at the 2000 change of Census criteria; `c1_urbanized_area_split.csv` |
| The headline and relative sprawl against two other fixed references | `03h_urbanized_area_split.py` | relative sprawl 14.4, 13.6 and 14.1 km against 2020 edges, 1990 edges and 2020 centres; `c1_reference_checks.csv` |
| Capacity-weighted median distance, and the mean without storage | `03h_urbanized_area_split.py` | median 2.0 km in 1970 and 17.2 km in 2025; the mean without storage differs by at most 0.3 km; `c1_median_and_storage.csv` |
| The split into fuel mix and siting repeated with fuel classes merged and with other entry thresholds | `03c_decomposition_historical.py` | siting share 77% with ten classes, 79%, 56% and 81% with classes merged, 93% with no entry threshold; `c1_decomposition_groupings.csv` |
| The region assigned to a county by its five nearest plants breaks ties by plant code | `05e_supply_demand_distance.py` | the four `c1_supply_demand*.csv` tables are unchanged on our machine; the result no longer depends on the machine |
| Household costs by the groups of the paper's table (0.5–2, 2–10, above 10 times own demand) | `05c_host_counties.py` | `c3_host_costs_by_table_group.csv`; the earlier file with finer groups is kept |
| Figures: median line in Figure 3a; five-year series in the legend of Figure 11; Figure 13c–d in the groups of the table; Figure 14a with reported output and one estimate; notes inside panels removed (they are in the captions) | `07_figures.py`, `05d_figures_demand_hosts.py`, `05g_figures_host_evolution.py` | figures only |
| The eight HISDAC-US built-up layers that `03d` reads are stored in `data_raw/hisdac/BUA/` | `.gitignore`, `run_all.sh`, `README.md` | the same-year series can be rerun from the repository |
| The whole pipeline was rerun from the raw files and every result table compared with the one it replaced | `06b_rerun_compare.py` | all 79 result tables identical; `validation_rerun.csv` now covers every table in `results/` |
| The README gives the measured run time (30 to 70 minutes) | `README.md`, `run_all.sh` | none |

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
