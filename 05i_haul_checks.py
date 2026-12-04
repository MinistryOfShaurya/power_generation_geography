"""05i_haul_checks.py -- how firm is the least distance from output to demand (05e)?

The output weights of 05e use the capacity factor of each fuel in each state in the benchmark year alone, so a dry or a
wet year for hydro moves the measure with no plant moving. Three checks, all inside interconnections:

1. Averaged factors: the capacity factor of each fuel in each state is averaged over the five years centred on the
   benchmark year (the last five years with data for 2025; 1960-1962 for 1960), and the series is recomputed.
2. Plant-resampling ranges: plants are redrawn with replacement (the same draw of plants in every year, as in 03f) and
   the measure and its changes are recomputed; the 2.5th and 97.5th percentiles are reported. A redraw holds fewer
   distinct plants than the fleet, which lengthens the least distance, so the ranges of the levels lie above the
   estimates; the ranges of the changes are the ones to use.
3. Siting, utilisation and demand: the change between two years is split (Shapley, three factors) into where the
   capacity is (fleet of each year), how hard each fuel runs in each state (capacity factors of each year, applied to
   either fleet; a fuel with no factor in a state in the other year keeps its own year's factor) and where demand is.
Outputs: results/c1_haul_averaged_factors.csv, c1_haul_intervals.csv, c1_haul_three_way.csv
"""
import os, sys, itertools
import numpy as np, pandas as pd, ot
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *

g0 = pd.read_parquet(os.path.join(PROC, 'generators.parquet')); g0 = g0[g0.cap_mw.gt(0)]
g = g0[g0.lat.notna() & ~g0.state.isin(['AK', 'HI'])]
gen = pd.read_csv(os.path.join(PROC, 'plant_generation.csv'))
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str}); cen['fips'] = cen.STATEFP + cen.COUNTYFP
D = pd.read_parquet(os.path.join(PROC, 'county_demand_1960_2024.parquet')).merge(cen[['fips', 'LATITUDE', 'LONGITUDE']], on='fips')
C = D[['fips', 'LATITUDE', 'LONGITUDE']].drop_duplicates('fips').sort_values('fips').reset_index(drop=True)

# ---- interconnection of every plant and county, as in 05e ----
import glob
fs = [(2025, os.path.join(RAW, 'eia860_2025', '2___Plant_Y2025.xlsx'))] + [(y, f) for y in (2024, 2022, 2019, 2016, 2013) for f in glob.glob(os.path.join(RAW, 'eia860_hist', f'e{y}', '2___Plant*'))[:1]]
R = []
for y, f in fs:
    d = pd.read_excel(f, skiprows=1); d = d[pd.to_numeric(d['Plant Code'], errors='coerce').notna()]
    R.append(pd.DataFrame({'plant_id': d['Plant Code'].astype(int), 'nerc': d['NERC Region'].astype('string').str.strip()}))
R = pd.concat(R); R = R[R.nerc.notna() & R.nerc.isin(['WECC', 'TRE', 'SERC', 'NPCC', 'RFC', 'MRO', 'SPP', 'FRCC'])].drop_duplicates('plant_id')
R['ic'] = R.nerc.map({'WECC': 'Western', 'TRE': 'ERCOT'}).fillna('Eastern')
P = g.groupby('plant_id').agg(lat=('lat', 'first'), lon=('lon', 'first')).reset_index().merge(R[['plant_id', 'ic']], on='plant_id', how='left')
known = P[P.ic.notna()].reset_index(drop=True); kt = tree(known.lat.values, known.lon.values)
def vote(lat, lon, k=5):
    _, i = nearest_km(kt, lat, lon, k=k); v = known.ic.to_numpy(dtype=object)[i]; out = []
    for r in v:
        _, first, n = np.unique(r, return_index=True, return_counts=True); out.append(r[first[n == n.max()].min()])
    return np.array(out, dtype=object)
m = P.ic.isna(); P.loc[m, 'ic'] = vote(P.lat[m].values, P.lon[m].values); C['ic'] = vote(C.LATITUDE.values, C.LONGITUDE.values)
PI = P.set_index('plant_id')

# ---- capacity factors by state, fuel and year (the method of 03e), for every year from 1960 ----
mer = pd.read_csv(os.path.join(RAW, 'mer_t0702a.csv')); mer = mer[mer.YYYYMM % 100 == 13]
mer = mer.assign(year=mer.YYYYMM // 100, v=pd.to_numeric(mer.Value, errors='coerce').fillna(0)).pivot_table(index='year', columns='MSN', values='v', aggfunc='sum')
NAT = pd.DataFrame({'coal': mer.CLETPUS, 'oil': mer.PAETPUS, 'gas_all': mer.NGETPUS + mer.OJETPUS, 'nuclear': mer.NUETPUS, 'hydro': mer.HVETPUS,
                    'wind': mer.WYETPUS, 'solar': mer.SOETPUS, 'other': mer.WDETPUS + mer.WSETPUS + mer.GEETPUS})
c05 = operating(g0, 2005).groupby('fuel').cap_mw.sum(); o05 = gen[gen.year == 2005].groupby('fuel').net_gen_mwh.sum()
RP = (o05['gas_peaker'] / c05['gas_peaker']) / (o05['gas'] / c05['gas'])
sb = pd.read_csv(os.path.join(RAW, 'eia_seds', 'use_all_btu.csv')); sp_ = pd.read_csv(os.path.join(RAW, 'eia_seds', 'use_all_phy.csv'))
SEDS = {'coal': (sb, 'CLEIB'), 'gas_all': (sb, 'NGEIB'), 'oil': (sb, 'PAEIB'), 'nuclear': (sp_, 'NUETP'), 'hydro': (sp_, 'HYTCP'), 'wind': (sp_, 'WYTCP'), 'solar': (sp_, 'SOTGP')}
def state_share(f, y):
    t, msn = SEDS[f]; v = pd.to_numeric(t[t.MSN == msn].set_index('State')[str(min(y, 2024))], errors='coerce').fillna(0).clip(lower=0)
    return v[(v.index.str.len() == 2) & ~v.index.isin(['US', 'X3', 'X5'])]
_F = {}
def factors(y):
    """{(state, fuel): capacity factor} in year y, and the national factor by fuel."""
    if y in _F: return _F[y]
    st = operating(g0, y); cap = st.groupby(['state', 'fuel']).cap_mw.sum().unstack(fill_value=0).reindex(columns=FUELS, fill_value=0); capn = cap.sum()
    n = NAT.loc[min(y, NAT.index.max())] * 1000.0; out = {}
    nat = {f: (n[f] / (capn[f] * 8760) if capn[f] > 0 else 0.0) for f in ['coal', 'oil', 'nuclear', 'hydro', 'wind', 'solar', 'other']}
    nat['gas'] = n['gas_all'] / ((capn['gas'] + RP * capn['gas_peaker']) * 8760) if capn['gas'] + capn['gas_peaker'] > 0 else 0.0
    nat['gas_peaker'] = RP * nat['gas']; nat['storage'] = 0.0
    for f in ['coal', 'gas_all', 'oil', 'nuclear', 'hydro', 'wind', 'solar']:
        den = (cap['gas'] + RP * cap['gas_peaker']) if f == 'gas_all' else cap[f]
        sh = state_share(f, y).reindex(den.index).fillna(0); ok = den > 0; sh = sh.where(ok, 0); sh = sh / sh.sum() if sh.sum() > 0 else sh
        fac = (n[f] * sh / (den * 8760)).where(ok, np.nan)
        for s_, v in fac.items():
            if not np.isfinite(v): continue
            if f == 'gas_all': out[(s_, 'gas')] = v; out[(s_, 'gas_peaker')] = RP * v
            else: out[(s_, f)] = v
    _F[y] = (out, nat); return _F[y]
def window(y): return [1960, 1961, 1962] if y == 1960 else ([2021, 2022, 2023, 2024, 2025] if y == 2025 else list(range(y - 2, y + 3)))
def factor_table(y, averaged):
    """Factor by (state, fuel) for benchmark year y: the year alone, or the mean over the window (years in which the pair has capacity)."""
    ys = window(y) if averaged else [y]; acc, natacc = {}, {}
    for yy in ys:
        o, nat = factors(yy)
        for k, v in o.items(): acc.setdefault(k, []).append(v)
        for k, v in nat.items(): natacc.setdefault(k, []).append(v)
    return {k: float(np.mean(v)) for k, v in acc.items()}, {k: float(np.mean(v)) for k, v in natacc.items()}

def fleet(y): return operating(g, y)[['unit_id', 'plant_id', 'state', 'fuel', 'cap_mw']]
def plant_supply(st, ftab, fallback=None):
    """Plant output: capacity x factor of (state, fuel) in `ftab`; a pair missing there takes `fallback`, then the national factor."""
    tab, nat = ftab; fb = fallback[0] if fallback else {}
    cf = np.array([tab.get((s_, f), fb.get((s_, f), nat.get(f, 0.0))) for s_, f in zip(st.state.values, st.fuel.values)])
    s = (st.cap_mw * 8760 * cf).groupby(st.plant_id).sum().rename('w').reset_index(); s = s[s.w > 0]
    return s.assign(lat=PI.lat.reindex(s.plant_id).values, lon=PI.lon.reindex(s.plant_id).values, ic=PI.ic.reindex(s.plant_id).values)
def demand(y): return C.assign(w=D[D.year == min(y, 2024)].set_index('fips')['total_jobs'].reindex(C.fips).fillna(0).values)
def hav(la1, lo1, la2, lo2):
    la1, lo1, la2, lo2 = map(np.radians, (la1[:, None], lo1[:, None], la2[None, :], lo2[None, :]))
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * R_EARTH * np.arcsin(np.sqrt(h))
def haul(s, d):
    """Least mean distance by interconnection and for the country (interconnections weighted by demand)."""
    out = {}; tot = 0.0; W = 0.0
    for r in ['Eastern', 'Western', 'ERCOT']:
        ss = s[s.ic == r]; dd = d[(d.ic == r) & (d.w > 0)]
        M = hav(ss.lat.values, ss.lon.values, dd.LATITUDE.values, dd.LONGITUDE.values)
        out[r] = float(ot.emd2(ss.w.values / ss.w.sum(), dd.w.values / dd.w.sum(), M, numItermax=50_000_000)); tot += out[r] * dd.w.sum(); W += dd.w.sum()
    out['United States'] = tot / W; return out

YRS = [1960, 1970, 1980, 1990, 2000, 2005, 2010, 2015, 2020, 2025]; REG = ['United States', 'Eastern', 'Western', 'ERCOT']
part = sys.argv[1] if len(sys.argv) > 1 else 'all'

# ---- 1. single-year and averaged factors ----
if part in ('all', '1'):
    rows = []
    for y in YRS:
        d = demand(y); st = fleet(y)
        for lab, av in [('factors of the benchmark year', False), ('factors averaged over five years', True)]:
            h = haul(plant_supply(st, factor_table(y, av)), d)
            rows += [dict(year=y, factors=lab, region=r, mean_km=h[r]) for r in REG]
        print(y, 'done', flush=True)
    A = pd.DataFrame(rows); A.to_csv(os.path.join(OUT, 'c1_haul_averaged_factors.csv'), index=False)
    print(A.pivot_table(index='year', columns=['region', 'factors'], values='mean_km').round(1).to_string())

# ---- 3. siting, utilisation and demand ----
if part in ('all', '3'):
    rows = []
    for av, lab in [(False, 'factors of the benchmark year'), (True, 'factors averaged over five years')]:
        for y0, y1 in [(1970, 1990), (1990, 2025), (1990, 2010), (2010, 2025), (1970, 2025)]:
            F = {y0: factor_table(y0, av), y1: factor_table(y1, av)}; FL = {y0: fleet(y0), y1: fleet(y1)}; DM = {y0: demand(y0), y1: demand(y1)}
            W = {(a, c, b): haul(plant_supply(FL[a], F[c], F[a]), DM[b]) for a in (y0, y1) for c in (y0, y1) for b in (y0, y1)}
            for r in REG:
                v = lambda a, c, b: W[(y1 if a else y0, y1 if c else y0, y1 if b else y0)][r]; sh = [0.0, 0.0, 0.0]
                for perm in itertools.permutations(range(3)):
                    state = [0, 0, 0]
                    for k in perm:
                        before = v(*state); state[k] = 1; sh[k] += (v(*state) - before) / 6
                rows.append(dict(factors=lab, y0=y0, y1=y1, region=r, km0=v(0, 0, 0), km1=v(1, 1, 1), change=v(1, 1, 1) - v(0, 0, 0), siting=sh[0], utilisation=sh[1], demand=sh[2]))
            print(lab, y0, y1, 'done', flush=True)
    T = pd.DataFrame(rows); T.to_csv(os.path.join(OUT, 'c1_haul_three_way.csv'), index=False); print(T.round(1).to_string())

# ---- 2. plant-resampling ranges ----
if part in ('all', '2'):
    NB = int(os.environ.get('P5_BOOT', 200)); rng = np.random.default_rng(1); ids = np.array(sorted(PI.index)); BYRS = [1970, 1990, 2010, 2025]
    base = {(y, av): plant_supply(fleet(y), factor_table(y, av)) for y in BYRS for av in (False, True)}; DMD = {y: demand(y) for y in BYRS}
    M = [np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids)) for _ in range(NB)]          # how many times each plant is drawn
    def one(b):
        mult = pd.Series(M[b], index=ids); out = []
        for (y, av), s in base.items():
            q = s.assign(w=s.w * mult.reindex(s.plant_id).values); q = q[q.w > 0]; h = haul(q, DMD[y])
            out += [dict(draw=b, year=y, averaged=av, region=r, km=h[r]) for r in REG]
        return out
    import multiprocessing as mp
    with mp.get_context('fork').Pool(int(os.environ.get('P5_WORKERS', 6))) as pool: draws = [r for o in pool.map(one, range(NB)) for r in o]
    Bd = pd.DataFrame(draws); rows = []
    for (av, r), q in Bd.groupby(['averaged', 'region']):
        w = q.pivot(index='draw', columns='year', values='km')
        for y in BYRS: rows.append(dict(factors='averaged over five years' if av else 'benchmark year', region=r, quantity=str(y), lo=w[y].quantile(0.025), hi=w[y].quantile(0.975)))
        for a, b in [(1970, 1990), (1990, 2025), (1990, 2010), (2010, 2025), (1970, 2025)]:
            dd = w[b] - w[a]; rows.append(dict(factors='averaged over five years' if av else 'benchmark year', region=r, quantity=f'{a}-{b}', lo=dd.quantile(0.025), hi=dd.quantile(0.975)))
    I = pd.DataFrame(rows); I['draws'] = NB; I.to_csv(os.path.join(OUT, 'c1_haul_intervals.csv'), index=False); print(I.round(1).to_string())
