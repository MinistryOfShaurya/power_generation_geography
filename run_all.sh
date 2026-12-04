#!/usr/bin/env bash
# Full reproduction, in order. Run from the repository root:   bash run_all.sh
# The project folder is found automatically (see paths.py if your data live elsewhere).
# The 02a scripts download a Census/USDA file, and 05c the DOE LEAD files, only if missing from data_raw/.
# 03d needs the HISDAC-US built-up rasters, 03e the EIA Monthly Energy Review Table 7.2a and 02d the EIA-861 2020 zip
# in data_raw/ (the README lists where each comes from).
set -euo pipefail
cd "$(dirname "$0")"
step() { echo; echo "=== $1"; }

step "Pipeline 1: build the inputs"
for s in 02a_socio_county_pop 02a_socio_county_race 02a_socio_saipe 02a_socio_acs2023 \
         02a_socio_urban_areas 02a_socio_rucc 02a_socio_boundaries; do python $s.py; done
python 01_build_plants.py
python 01b_plant_generation.py
for s in 02b_grid_dc_process_hifld 02b_grid_dc_process_eia860m_lbnl 02b_grid_dc_process_uswtdb_uspvdb \
         02b_grid_dc_process_datacenters 02b_grid_dc_retired_coal 02b_grid_dc_colocation_cases; do python $s.py; done
python 02c_datacenters_merge_im3.py

step "Pipeline 2: generation sprawl"
python 03_component1_distance.py
python 03c_decomposition_historical.py
python 03d_same_year_footprints.py
python 03e_generation_weighted.py
python 03f_change_intervals.py

step "Pipeline 3: data centres and the queue"
python 04_component2_datacenters.py

step "Pipeline 4: relative sprawl, plants vs people, host-county income"
python 13_extensions.py
python 13b_income_sensitivity.py

step "Pipeline 5: checks"
python 03b_survivorship.py
python 06_validation.py

step "Pipeline 6: electricity demand, distance from plant to demand, host counties"
python 05a_demand_by_county.py
python 02d_utilities_eia861.py
python 02e_utilities_eia861_years.py
python 05b_demand_weighted_metrics.py
python 05c_host_counties.py
python 05e_supply_demand_distance.py
python 05f_host_evolution.py

step "Pipeline 7: figures"
python 07_figures.py
python 14_supplement_figures.py
python 05d_figures_demand_hosts.py
python 05g_figures_host_evolution.py

step "Front-page figures (the county map reads the 05c county table)"
python 08a_concept_diagram.py
python 08b_interactive_figures.py
echo; echo "Done. Tables in results/, figures in figures/."
