# data_processed/

Cleaned inputs built by Pipeline 1 (`bash run_all.sh`, or the `01_*`, `02a_*`, `02b_*` and `02c_*` scripts).
They are not stored in the repository because they are large (about 450 MB) and are rebuilt from `data_raw/` in a few minutes.
The most used file is `generators.parquet`: one row per generating unit, 1950–2025.
