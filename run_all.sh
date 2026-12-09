#!/usr/bin/env bash
# Full reproduction, in order:   bash run_all.sh   (30 to 70 minutes on a laptop)
# Needs in data_raw/: the HISDAC-US rasters (03d), EIA Monthly Energy Review Table 7.2a (03e) and the EIA-861 2020 zip
# (02d); see the README. The 02a scripts and 05c download their files if missing.
# Stops at the first script that fails and records the run in results/run_manifest.json.
# To compare with an earlier run:   python 06b_rerun_compare.py <folder with the earlier result tables>
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(python -c 'from paths import ROOT; print(ROOT)')"     # the project folder, as every script sees it

# ---- inputs that are not downloaded ----
need() { if [ ! -e "$ROOT/$1" ]; then echo "Missing input: $1"; echo "  $2"; MISSING=1; fi; }
MISSING=0
need data_raw/mer_t0702a.csv "EIA Monthly Energy Review, Table 7.2a (net generation by source); see the README, Data sources. Needed by 03e."
need data_raw/eia861/f8612020.zip "Form EIA-861 for 2020; see the README, Data sources. Needed by 02d."
if [ "$MISSING" = 1 ]; then echo "Add the files above and run again."; exit 1; fi

# P5_SKIP_03D=1 runs without the HISDAC-US rasters: 03d is skipped and 03e, 03f leave their same-year columns empty
MISSING=0
for y in 1950 1960 1970 1980 1990 2000 2010 2015; do
  need "data_raw/hisdac/BUA/BUA_$y.tif" "HISDAC-US built-up areas (Uhl and Leyk), year $y; download BUA.tar.gz from https://doi.org/10.7910/DVN/J6CYUJ and extract it into data_raw/hisdac/. Needed by 03d."
done
SKIP_03D="${P5_SKIP_03D:-0}"
if [ "$MISSING" = 1 ] && [ "$SKIP_03D" != 1 ]; then
  echo "Add the rasters above, or set P5_SKIP_03D=1 to run without 03d (same-year urban land)."; exit 1
fi

# ---- running and recording ----
step() { echo; echo "=== $1"; }
finish() { python provenance.py finish "$1" || true; }
run() {   # run one script, record its time, and stop the whole run if it fails
  local t0=$SECONDS
  if python "$1.py"; then
    python provenance.py stage "$1" ran $((SECONDS - t0))
  else
    python provenance.py stage "$1" failed $((SECONDS - t0)); finish failed
    echo; echo "FAILED: $1.py. The run stopped here; tables written by later scripts are from an earlier run, if they exist."
    echo "See results/run_manifest.json."; exit 1
  fi
}
skip() { echo "SKIPPED: $1.py ($2)"; python provenance.py stage "$1" skipped 0; }
python provenance.py start "bash run_all.sh (P5_SKIP_03D=$SKIP_03D)"

step "Pipeline 1: build the inputs"
for s in 02a_socio_county_pop 02a_socio_county_race 02a_socio_saipe 02a_socio_acs2023 \
         02a_socio_urban_areas 02a_socio_rucc 02a_socio_boundaries; do run $s; done
run 01_build_plants
run 01b_plant_generation
for s in 02b_grid_dc_process_hifld 02b_grid_dc_process_eia860m_lbnl 02b_grid_dc_process_uswtdb_uspvdb \
         02b_grid_dc_process_datacenters 02b_grid_dc_retired_coal 02b_grid_dc_colocation_cases; do run $s; done
run 02c_datacenters_merge_im3

step "Pipeline 2: distance from capacity to urban areas"
run 03_component1_distance
run 03g_centroid_plants
run 03c_decomposition_historical
if [ "$SKIP_03D" = 1 ]; then
  skip 03d_same_year_footprints "P5_SKIP_03D=1"
  # 03e and 03f would read a file left by an earlier run of 03d: remove it
  if [ -e "$ROOT/data_processed/plant_footprint_distances.parquet" ]; then
    rm "$ROOT/data_processed/plant_footprint_distances.parquet"
    echo "Removed data_processed/plant_footprint_distances.parquet, written by an earlier run of 03d."
  fi
else
  run 03d_same_year_footprints
fi
run 03e_generation_weighted
run 03f_change_intervals
run 03h_urbanized_area_split

step "Pipeline 3: data centres and the queue"
run 04_component2_datacenters
run 04b_queue_decomposition

step "Pipeline 4: plants vs people, host-county income"
run 13_extensions
run 13b_income_sensitivity

step "Pipeline 5: checks"
run 03b_survivorship
run 06_validation

step "Pipeline 6: electricity demand, distance from plant to demand, host counties"
run 05a_demand_by_county
run 02d_utilities_eia861
run 02e_utilities_eia861_years
run 05b_demand_weighted_metrics
run 05c_host_counties
run 05e_supply_demand_distance
run 05i_haul_checks          # about half an hour: 200 redraws of the plants
run 05f_host_evolution

step "Pipeline 7: figures"
run 07_figures
run 14_supplement_figures
run 05d_figures_demand_hosts
run 05g_figures_host_evolution
run 14b_figure_check          # figure files against figure_manifest.csv, and the state of the caption check

step "Interactive figures (the county map reads the 05c county table)"
run 08b_interactive_figures

finish complete
echo
python provenance.py report
