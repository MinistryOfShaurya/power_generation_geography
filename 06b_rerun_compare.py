"""06b_rerun_compare.py -- compare the result tables of a clean re-run with a saved earlier run (validation e).
usage: python 06b_rerun_compare.py <earlier_results_dir> [--rtol 1e-9] [--atol 1e-10]

Every CSV in either folder is checked: files missing from one side, column names and order, number of rows, the
position of every missing value, every text cell (exact) and every numeric cell (within rtol/atol). A table is
'identical' if every cell matches exactly, 'within tolerance' if only numeric cells differ and by no more than the
tolerance, and 'different' otherwise. The script exits with status 1 if any table is different or missing.
"""
import os, sys, json, glob, argparse
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import OUT

ap = argparse.ArgumentParser(); ap.add_argument('earlier'); ap.add_argument('--rtol', type=float, default=1e-9)
ap.add_argument('--atol', type=float, default=1e-10); a = ap.parse_args()
SKIP = {'validation_rerun.csv'}   # this script's own output

def compare(f_old, f_new):
    x, y = pd.read_csv(f_old, keep_default_na=True), pd.read_csv(f_new, keep_default_na=True)
    if list(x.columns) != list(y.columns):
        return 'different', f'columns differ: {sorted(set(x.columns) ^ set(y.columns)) or "order"}', np.nan
    if len(x) != len(y): return 'different', f'{len(x)} vs {len(y)} rows', np.nan
    worst, exact, notes = 0.0, True, []
    for c in x.columns:
        u, v = x[c], y[c]
        nu, nv = u.isna().to_numpy(), v.isna().to_numpy()
        if (nu != nv).any(): return 'different', f'missing values differ in {c} ({int((nu != nv).sum())} cells)', np.nan
        if pd.api.types.is_numeric_dtype(u) and pd.api.types.is_numeric_dtype(v):
            p, q = u.to_numpy(float)[~nu], v.to_numpy(float)[~nv]
            if len(p) and not np.array_equal(p, q):
                exact = False; d = np.abs(p - q); worst = max(worst, float(d.max()))
                if not np.all(d <= a.atol + a.rtol * np.abs(q)): notes.append(f'{c}: max diff {d.max():.3g}')
        else:
            bad = (u.astype(str).to_numpy()[~nu] != v.astype(str).to_numpy()[~nv])
            if bad.any(): return 'different', f'text differs in {c} ({int(bad.sum())} cells)', np.nan
    if notes: return 'different', '; '.join(notes[:3]), worst
    return ('identical', '', 0.0) if exact else ('within tolerance', '', worst)

old_files = {os.path.basename(f): f for f in glob.glob(os.path.join(a.earlier, '*.csv'))}
new_files = {os.path.basename(f): f for f in glob.glob(os.path.join(OUT, '*.csv'))}
rows = []
for n in sorted((set(old_files) | set(new_files)) - SKIP):
    if n not in new_files: rows.append((n, 'missing in re-run', '', np.nan)); continue
    if n not in old_files: rows.append((n, 'new in re-run', '', np.nan)); continue
    rows.append((n, *compare(old_files[n], new_files[n])))
R = pd.DataFrame(rows, columns=['file', 'status', 'detail', 'max_abs_diff'])
R.to_csv(os.path.join(OUT, 'validation_rerun.csv'), index=False)
n = len(R); n_id = int((R.status == 'identical').sum()); n_tol = int((R.status == 'within tolerance').sum())
summary = (f'{n_id} of {n} result tables were identical and {n_tol} agreed within the tolerance '
           f'(relative {a.rtol:g}, absolute {a.atol:g}); {n - n_id - n_tol} differed or were missing.')
json.dump({'summary': summary}, open(os.path.join(OUT, 'rerun_check.json'), 'w'))
pd.set_option('display.width', 200); print(R.to_string(index=False)); print(summary)
sys.exit(0 if n_id + n_tol == n else 1)
