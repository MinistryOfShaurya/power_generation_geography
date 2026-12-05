"""03c_decomposition_historical.py
(1) Fuel-mix vs within-fuel siting decomposition (Kitagawa / shift-share) of the capacity-weighted distance to
    urban areas and of neighbours-per-MW, between benchmark years, plus counterfactual series
    (fuel shares fixed at 1970; within-fuel distances fixed at 1970).
(2) Historical-geography test: metrics that use each census year's own population, so a plant is not counted as
    'urban' because a city grew around it later:
      - pop50_y: share of the US population (that year) within 50 km of the plant (already in 03),
      - d_dense_y: distance to the nearest county centroid whose density that year was >= 150 people/km^2
        (≈390/mi^2, a conservative urban-core threshold at county scale),
      - d_big_y: distance to the nearest county with >= 250,000 residents that year (from 03).
    Each is compared with the fixed 2020 urban-area metric, and 1970 is used as a second baseline because plant
    coverage is complete from 1960 (survivorship, 03b).
Outputs: results/c1_decomposition.csv, c1_counterfactual_series.csv, c1_historical_geography.csv"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__)); from common import *

g = pd.read_parquet(os.path.join(PROC, 'generators.parquet'))
g = g[g.lat.notna() & g.cap_mw.gt(0) & ~g.state.isin(['AK', 'HI'])]
pl = pd.read_parquet(os.path.join(PROC, 'plant_geometry_metrics.parquet'))
cp = pd.read_csv(os.path.join(PROC, 'county_pop_1950_2020.csv'), dtype={'fips': str})
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
cen['fips'] = cen.STATEFP + cen.COUNTYFP
cp = cp.merge(cen[['fips', 'LATITUDE', 'LONGITUDE']], on='fips').query("state_fips not in [2, 15]")
for y in [1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020]:
    dense = cp[cp[f'pop{y}'] / cp.aland_km2 >= 150]
    pl[f'ddense_{y}'] = nearest_km(tree(dense.LATITUDE.values, dense.LONGITUDE.values), pl.lat.values, pl.lon.values)[0][:, 0]
G = g.merge(pl, on='plant_id', suffixes=('', '_p'))
FU = ['coal', 'gas', 'gas_peaker', 'oil', 'nuclear', 'hydro', 'wind', 'solar', 'storage', 'other']
def py(y): return min(y, 2020)

# ---- shares and within-fuel means by year ----
rows = []
for y in YEARS:
    st = operating(G, y); tot = st.cap_mw.sum()
    for f in FU:
        s = st[st.fuel == f]
        if len(s) == 0: continue
        w = s.cap_mw
        rows.append(dict(year=y, fuel=f, share=w.sum() / tot, d_ua=np.average(s.d_ua_km, weights=w), pop50=np.average(s[f'pop50_{py(y)}'], weights=w),
                         ddense=np.average(s[f'ddense_{py(y)}'], weights=w), dbig=np.average(s[f'dbig_{py(y)}'], weights=w)))
F = pd.DataFrame(rows)

def kitagawa(y0, y1, m):
    a = F[F.year == y0].set_index('fuel'); b = F[F.year == y1].set_index('fuel')
    fu = sorted(set(a.index) | set(b.index))
    s0 = a.share.reindex(fu).fillna(0); s1 = b.share.reindex(fu).fillna(0)
    d0 = a[m].reindex(fu).where(s0 >= 0.001); d1 = b[m].reindex(fu).where(s1 >= 0.001)   # a fuel under 0.1% of capacity counts as absent in that year
    d0 = d0.fillna(d1); d1 = d1.fillna(d0)   # entering/exiting fuels: their distance enters only through the mix term
    mix = ((s1 - s0) * (d0 + d1) / 2); within = ((d1 - d0) * (s0 + s1) / 2)
    tot0 = (s0 * d0).sum(); tot1 = (s1 * d1).sum()
    out = pd.DataFrame({'mix': mix, 'within': within}); out['fuel'] = out.index
    return tot0, tot1, out
D = []
for m in ['d_ua', 'pop50', 'ddense', 'dbig']:
    for y0, y1 in [(1950, 2025), (1970, 2025), (1950, 1970), (1970, 1990), (1990, 2005 if 2005 in YEARS else 2010), (2010, 2025)]:
        if y1 not in YEARS: continue
        t0, t1, o = kitagawa(y0, y1, m)
        D.append(dict(metric=m, y0=y0, y1=y1, total0=t0, total1=t1, change=t1 - t0, mix=o.mix.sum(), within=o.within.sum(),
                      mix_share=o.mix.sum() / (t1 - t0) if t1 != t0 else np.nan,
                      **{f'mix_{f}': o.mix.get(f, 0) for f in FU}, **{f'within_{f}': o.within.get(f, 0) for f in FU}))
D = pd.DataFrame(D); D.to_csv(os.path.join(OUT, 'c1_decomposition.csv'), index=False)

# ---- counterfactual series ----
b70 = F[F.year == 1970].set_index('fuel'); C = []
for y in YEARS:
    a = F[F.year == y].set_index('fuel')
    for m in ['d_ua', 'pop50']:
        first = F[F.share >= 0.005].sort_values('year').groupby('fuel')[m].first()   # first year the fuel had >=0.5% of capacity
        d70 = b70[m].reindex(a.index).fillna(first.reindex(a.index))
        s70 = b70.share.reindex(a.index).fillna(0); s70 = s70 / s70.sum()
        C.append(dict(year=y, metric=m, actual=(a.share * a[m]).sum(), shares_fixed_1970=(s70 * a[m]).sum(),
                      distances_fixed_1970=(a.share * d70).sum()))
C = pd.DataFrame(C); C.to_csv(os.path.join(OUT, 'c1_counterfactual_series.csv'), index=False)

# ---- historical geography table ----
H = []
for y in YEARS:
    st = operating(G, y)
    for grp, fl in [('all', FU), ('all_ex_hydro', [f for f in FU if f != 'hydro']), ('fossil', ['coal', 'gas', 'gas_peaker', 'oil'])]:
        s = st[st.fuel.isin(fl)]; w = s.cap_mw
        H.append(dict(year=y, group=grp, d_ua_2020=np.average(s.d_ua_km, weights=w), pop50_same_year=np.average(s[f'pop50_{py(y)}'], weights=w),
                      d_dense_same_year=np.average(s[f'ddense_{py(y)}'], weights=w), d_big_same_year=np.average(s[f'dbig_{py(y)}'], weights=w),
                      share_within25_dense=np.average(s[f'ddense_{py(y)}'] <= 25, weights=w),
                      n_dense_counties=int((cp[f'pop{py(y)}'] / cp.aland_km2 >= 150).sum())))
H = pd.DataFrame(H); H.to_csv(os.path.join(OUT, 'c1_historical_geography.csv'), index=False)
F.to_csv(os.path.join(OUT, 'c1_fuel_shares_and_means.csv'), index=False)
pd.set_option('display.width', 250)
print(D[['metric', 'y0', 'y1', 'total0', 'total1', 'change', 'mix', 'within', 'mix_share']].round(3).to_string())
print(C.pivot(index='year', columns='metric', values=['actual', 'shares_fixed_1970', 'distances_fixed_1970']).round(4))
print(H[H.group.isin(['all', 'all_ex_hydro'])].round(3).to_string())
print(D[(D.metric == 'd_ua') & (D.y0 == 1970) & (D.y1 == 2025)][[c for c in D.columns if c.startswith(('mix_', 'within_'))]].T.round(2))

# ---------- the same split under other fuel groupings and entry thresholds ----------
# A split into mix and siting is defined only for the classes it is given. Classes are merged here (shares add; the class mean is the
# share-weighted mean of its members) and the split is repeated, to show how far the siting share depends on the grouping.
GROUPINGS = {'ten classes (main)': {f: f for f in FU},
             'gas steam/combined cycle and peakers merged': {**{f: f for f in FU}, 'gas_peaker': 'gas'},
             'all fossil merged': {**{f: f for f in FU}, 'coal': 'fossil', 'gas': 'fossil', 'gas_peaker': 'fossil', 'oil': 'fossil'},
             'fossil, nuclear, hydro, all other': {'coal': 'fossil', 'gas': 'fossil', 'gas_peaker': 'fossil', 'oil': 'fossil', 'nuclear': 'nuclear', 'hydro': 'hydro',
                                                   'wind': 'other', 'solar': 'other', 'storage': 'other', 'other': 'other'}}
def split(y0, y1, mapping, thr):
    def agg(y):
        a = F[F.year == y].assign(cls=lambda t: t.fuel.map(mapping)); a['sd'] = a.share * a.d_ua
        q = a.groupby('cls')[['share', 'sd']].sum(); q['d'] = q.sd / q.share
        return q
    a, b = agg(y0), agg(y1); cl = sorted(set(a.index) | set(b.index))
    s0 = a.share.reindex(cl).fillna(0); s1 = b.share.reindex(cl).fillna(0)
    d0 = a.d.reindex(cl).where(s0 >= thr); d1 = b.d.reindex(cl).where(s1 >= thr); d0 = d0.fillna(d1); d1 = d1.fillna(d0)
    mix = ((s1 - s0) * (d0 + d1) / 2).sum(); within = ((d1 - d0) * (s0 + s1) / 2).sum()
    return mix, within
GS = []
for name, mp in GROUPINGS.items():
    for thr in (0.001, 0.0, 0.01):
        if thr != 0.001 and name != 'ten classes (main)': continue
        for y0, y1 in [(1970, 2025), (1970, 1990), (2010, 2025)]:
            mix, within = split(y0, y1, mp, thr)
            GS.append(dict(grouping=name, entry_threshold_pct=100 * thr, y0=y0, y1=y1, mix_km=mix, within_km=within, change_km=mix + within, within_share_pct=100 * within / (mix + within)))
GS = pd.DataFrame(GS); GS.to_csv(os.path.join(OUT, 'c1_decomposition_groupings.csv'), index=False)
print(GS.round(2).to_string(index=False))
