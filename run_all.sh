#!/usr/bin/env bash
# Full reproduction, in order. Run from the repository root:   bash run_all.sh
# The project folder is found automatically (see paths.py if your data live elsewhere).
# The 02a scripts download a Census/USDA file, and 05c the DOE LEAD files, only if missing from data_raw/.
# 03d needs the HISDAC-US built-up rasters, 03e the EIA Monthly Energy Review Table 7.2a and 02d the EIA-861 2020 zip
# in data_raw/ (the README lists where each comes from).
# The whole run takes 30 to 70 minutes on a laptop; 05i (13 to 36 minutes) and 05e (4 to 13) are the long steps.
set -euo pipefail
cd "$(dirname "$0")"
step() { echo; echo "=== $1"; }

# Inputs that are not stored in the repository and are not fetched automatically: stop here, with the source, if one is missing.
need() { if [ ! -e "$1" ]; then echo "Missing input: $1"; echo "  $2"; MISSING=1; fi; }
MISSING=0
need data_raw/hisdac/BUA/BUA_2010.tif "HISDAC-US built-up areas (Uhl and Leyk), stored in data_raw/hisdac/BUA/; if the folder is missing, download BUA.tar.gz from https://doi.org/10.7910/DVN/J6CYUJ and extract it into data_raw/hisdac/. Needed by 03d (urban land of each year); without it 03e and 03f still run, with the same-year columns left empty."
need data_raw/mer_t0702a.csv "EIA Monthly Energy Review, Table 7.2a (net generation by source); see the README, Data sources."
need data_raw/eia861/f8612020.zip "Form EIA-861 for 2020; see the README, Data sources."
if [ "$MISSING" = 1 ] && [ "${P5_SKIP_MISSING:-0}" != 1 ]; then echo "Add the files above, or set P5_SKIP_MISSING=1 to run the steps that do not need them."; exit 1; fi
run() { if ! python "$1.py"; then echo "FAILED: $1.py"; [ "${P5_SKIP_MISSING:-0}" = 1 ] || exit 1; fi; }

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
python 03g_centroid_plants.py
python 03c_decomposition_historical.py
run 03d_same_year_footprints
python 03e_generation_weighted.py
python 03f_change_intervals.py
python 03h_urbanized_area_split.py

step "Pipeline 3: data centres and the queue"
python 04_component2_datacenters.py
python 04b_queue_decomposition.py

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
python 05i_haul_checks.py          # about half an hour: 200 redraws of the plants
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
