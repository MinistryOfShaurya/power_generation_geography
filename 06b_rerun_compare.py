"""06b_rerun_compare.py -- compare outputs of a clean re-run with the saved first run (validation e).
usage: python3 06b_rerun_compare.py <first_run_outputs_dir>"""
import os, sys, json, glob
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__)); from common import OUT
old = sys.argv[1]; rows = []
for f in sorted(glob.glob(os.path.join(old, '*.csv'))):
    n = os.path.basename(f); new = os.path.join(OUT, n)
    if not os.path.exists(new): rows.append((n, 'missing in re-run', np.nan)); continue
    a, b = pd.read_csv(f), pd.read_csv(new)
    if a.shape != b.shape: rows.append((n, f'shape {a.shape} vs {b.shape}', np.nan)); continue
    num = a.select_dtypes('number').columns
    d = (a[num] - b[num]).abs().max().max() if len(num) else 0.0
    rows.append((n, 'identical' if d == 0 else 'numeric diff', float(d)))
R = pd.DataFrame(rows, columns=['file', 'status', 'max_abs_diff']); R.to_csv(os.path.join(OUT, 'validation_rerun.csv'), index=False)
n_id = (R.status == 'identical').sum(); worst = R.max_abs_diff.max()
summary = f"{n_id} of {len(R)} output tables were identical; the largest numeric difference in any table was {worst:.2g} (bootstrap CIs use fixed seeds)." 
json.dump({'summary': summary}, open(os.path.join(OUT, 'rerun_check.json'), 'w'))
print(R.to_string()); print(summary)
