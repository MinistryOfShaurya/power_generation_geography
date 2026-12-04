"""03b_survivorship.py -- How much of the historical fleet is missing from our reconstruction?
Compares reconstructed operating nameplate capacity (end of year) with EIA's published net summer capacity
(Monthly Energy Review Table 7.7a, 1949-2024) for fossil, conventional hydro and nuclear, with and without the
1990s backfill. Nameplate exceeds net summer capacity by roughly 5-10% for thermal units, so ratio > 1 is expected
when coverage is complete; ratio well below ~1.05 means missing (retired, undocumented) units. EIA reports pumped
storage inside conventional hydro before 1989, so the reconstructed pumped storage is added to hydro for those years.
Also: sensitivity of the headline metric (capacity-weighted distance to urban areas) to excluding backfilled units."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import *

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
mer = pd.read_csv(os.path.join(RAW, 'mer_t0707a.csv'))
mer = mer[mer.YYYYMM % 100 == 13].assign(year=lambda d: d.YYYYMM // 100, v=lambda d: pd.to_numeric(d.Value, errors='coerce'))
mp = mer.pivot_table(index='year', columns='Description', values='v') * 1000  # MW
mp.columns = [c.split(',')[0].strip() for c in mp.columns]
grp = {'fossil': ['coal', 'gas', 'gas_peaker', 'oil'], 'hydro': ['hydro'], 'nuclear': ['nuclear'], 'coal': ['coal']}
mcol = {'fossil': 'Fossil Fuels', 'hydro': 'Conventional Hydroelectric Power', 'nuclear': 'Nuclear Electric Power', 'coal': 'Coal'}
rows = []
for y in range(1950, 2025):
    st = operating(g, y)
    for k, fl in grp.items():
        # before 1989 EIA's conventional hydro series includes pumped storage (it falls by 16 GW in 1989, when pumped storage first appears)
        s = st[st.fuel.isin(fl + ['storage'] if k == 'hydro' and y < 1989 else fl)]
        rec = dict(year=y, group=k, recon_mw=s.cap_mw.sum(), recon_no_backfill_mw=s[~s.backfilled].cap_mw.sum(),
                   eia_summer_mw=mp.loc[y, mcol[k]] if y in mp.index else np.nan)
        rows.append(rec)
r = pd.DataFrame(rows)
r['ratio'] = r.recon_mw / r.eia_summer_mw
r['ratio_no_backfill'] = r.recon_no_backfill_mw / r.eia_summer_mw
r.to_csv(os.path.join(OUT, 'validation_capacity_vs_eia.csv'), index=False)
print(r[r.year.isin(YEARS + [2024])].pivot(index='year', columns='group', values=['ratio', 'ratio_no_backfill']).round(2))
