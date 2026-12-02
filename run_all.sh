#!/usr/bin/env bash
# Full reproduction, in order. Run from the repository root:   bash run_all.sh
# The project folder is found automatically (see paths.py if your data live elsewhere).
# The 02a scripts download a Census/USDA file only if it is missing from data_raw/.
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

step "Pipeline 3: data centres and the queue"
python 04_component2_datacenters.py

step "Pipeline 4: relative sprawl, plants vs people, host-county income"
python 13_extensions.py
python 13b_income_sensitivity.py

step "Pipeline 5: checks"
python 03b_survivorship.py
python 06_validation.py

step "Pipeline 6: figures"
python 07_figures.py
python 14_supplement_figures.py
python 08_readme_animation.py
echo; echo "Done. Tables in results/, figures in figures/."
