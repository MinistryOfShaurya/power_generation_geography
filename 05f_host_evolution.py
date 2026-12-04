"""05f_host_evolution.py -- who hosts US generation, 1960-2025, and how host counties have fared.

A county's export ratio in a year is its electricity output divided by its own estimated demand (05a). Output before
2005 is the estimate of 03e (unit capacity x the capacity factor of its fuel in its state and year); from 2005 the
reported net generation (EIA-906/920/923) is used as a second series.

1. Evolution: for each benchmark year, the counties, the share of US output and the share of US population in each
   export class (<0.1, 0.1-0.5, 0.5-2, 2-10, >10), under four definitions (estimated output, national capacity
   factors, reported output, capacity share / demand share) and two demand allocations.
2. Persistence: where the host counties of one year stood in the others; the year each county first exported.
3. Fuel: what the counties above 10x generate, by year.
4. Rurality of host counties, by the RUCC vintage nearest to each year.
5. Income, 1989-2023 (SAIPE): median household income and poverty of host counties against counties of the same state
   and metro status, each year; and whether counties that became hosts in a period gained income or population in
   that period, with the preceding period as a placebo.
6. Price and bills, 2000-2023 (EIA-861, from 02e): residential price, annual bill and use per customer of host counties
   against counties of the same state and metro status, in six years.
Outputs: results/c3_host_evolution.csv, c3_host_persistence.csv, c3_host_fuel_mix.csv, c3_host_rurality.csv,
c3_host_income_by_year.csv, c3_host_entry_effects.csv, c3_host_prices_by_year.csv; data_processed/county_export_ratio_panel.csv
"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd
import statsmodels.formula.api as smf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

YRS = [1960, 1970, 1980, 1990, 2000, 2010, 2020, 2025]
BINS = [-np.inf, 0.1, 0.5, 2, 10, np.inf]; LAB = ['<0.1', '0.1-0.5', '0.5-2', '2-10', '>10']

D = pd.read_parquet(os.path.join(PROC, 'county_demand_1960_2024.parquet'))
co = gpd.read_file(os.path.join(PROC, 'counties_2020.gpkg'))[['fips', 'geometry']]
g = pd.read_parquet(os.path.join(PROC, 'generators.parquet')); g = g[g.lat.notna() & g.cap_mw.gt(0) & ~g.state.isin(['AK', 'HI'])]
loc = g.groupby('plant_id').agg(lat=('lat', 'first'), lon=('lon', 'first')).reset_index()
pc = gpd.sjoin(gpd.GeoDataFrame(loc, geometry=gpd.points_from_xy(loc.lon, loc.lat), crs=4326).to_crs(co.crs), co, predicate='within')[['plant_id', 'fips']]
U = pd.read_parquet(os.path.join(PROC, 'unit_output_estimates.parquet')).merge(pc, on='plant_id')
REP = pd.read_csv(os.path.join(PROC, 'plant_generation.csv')).merge(pc, on='plant_id')

def supply(y, kind):
    """County output (MWh, or MW for 'capacity') and its split by fuel."""
    if kind == 'reported':
        d = REP[REP.year == y]
        if d.empty: return None, None
        tot = d.groupby('fips').net_gen_mwh.sum(); byf = d[d.net_gen_mwh > 0].groupby(['fips', 'fuel']).net_gen_mwh.sum().unstack(fill_value=0)
        return tot, byf
    d = U[U.year == y]; col = {'estimated': 'gen_state', 'national_cf': 'gen', 'capacity': 'cap_mw'}[kind]
    return d.groupby('fips')[col].sum(), d.groupby(['fips', 'fuel'])[col].sum().unstack(fill_value=0)

def table(y, kind='estimated', dem='total_jobs'):
    s, byf = supply(y, kind)
    if s is None: return None
    d = D[D.year == min(y, 2024)].set_index('fips')
    x = pd.DataFrame({'st': d.st, 'pop': d['pop'], 'dem': d[dem] * 1000.0, 'gen': s.reindex(d.index).fillna(0.0)})
    # capacity has no common unit with demand, so its ratio is the share of capacity over the share of demand
    x['ratio'] = (x.gen / x.gen.sum()) / (x.dem / x.dem.sum()) if kind == 'capacity' else x.gen / x.dem
    x['cls'] = pd.cut(x.ratio, BINS, labels=LAB).astype(str)
    x['main_fuel'] = byf.idxmax(axis=1).reindex(x.index)
    return x, byf

# ---------------------------------------------------------------- 1. evolution
rows, panel = [], []
for kind, dem in [('estimated', 'total_jobs'), ('national_cf', 'total_jobs'), ('reported', 'total_jobs'), ('capacity', 'total_jobs'), ('estimated', 'total')]:
    for y in YRS + [2005, 2015]:
        t = table(y, kind, dem)
        if t is None: continue
        x, _ = t
        if kind == 'estimated' and dem == 'total_jobs' and y in YRS: panel.append(x.assign(year=y).reset_index())
        o = x.sort_values('gen', ascending=False); k = int((o.gen.cumsum() < 0.5 * o.gen.sum()).sum()) + 1
        for c in LAB:
            m = x.cls == c
            rows.append(dict(output=kind, demand=dem, year=y, export_class=c, counties=int(m.sum()), share_us_output_pct=100 * x.gen[m].sum() / x.gen.sum(),
                             share_us_population_pct=100 * x['pop'][m].sum() / x['pop'].sum(), share_us_demand_pct=100 * x.dem[m].sum() / x.dem.sum()))
        # output that leaves its county: the excess over own demand, summed over counties in surplus
        rows.append(dict(output=kind, demand=dem, year=y, export_class='all', counties=int((x.gen > 0).sum()), counties_holding_half=k,
                         population_share_of_those_pct=100 * o['pop'].iloc[:k].sum() / x['pop'].sum(),
                         surplus_share_of_output_pct=np.nan if kind == 'capacity' else 100 * (x.gen - x.dem).clip(lower=0).sum() / x.gen.sum(),
                         gini_output_per_person=float(np.nan)))
E = pd.DataFrame(rows)
def gini(v, w):
    v, w = np.asarray(v, float), np.asarray(w, float); k = np.isfinite(v) & (w > 0); v, w = v[k], w[k]
    o = np.argsort(v); v, w = v[o], w[o]; cw = np.cumsum(w) / w.sum(); cv = np.cumsum(v * w) / (v * w).sum()
    return 1 - np.sum((cv[1:] + cv[:-1]) * np.diff(cw)) - cv[0] * cw[0]
PN = pd.concat(panel, ignore_index=True)
for y, x in PN.groupby('year'):      # inequality of output per resident across counties, population-weighted
    E.loc[(E.output == 'estimated') & (E.demand == 'total_jobs') & (E.year == y) & (E.export_class == 'all'), 'gini_output_per_person'] = gini((x.gen / x['pop']).values, x['pop'].values)
E.to_csv(os.path.join(OUT, 'c3_host_evolution.csv'), index=False)
PN[['fips', 'st', 'year', 'pop', 'dem', 'gen', 'ratio', 'cls', 'main_fuel']].to_csv(os.path.join(PROC, 'county_export_ratio_panel.csv'), index=False)

# ---------------------------------------------------------------- 2. persistence
W = PN.pivot(index='fips', columns='year', values='ratio'); G = PN.pivot(index='fips', columns='year', values='gen')
rows = []
for y0 in YRS:
    for thr in (2, 10):
        h = W.index[W[y0] > thr]
        for y1 in YRS:
            if y1 == y0: continue
            rows.append(dict(hosts_of=y0, threshold=thr, hosts=len(h), compared_with=y1, still_above_threshold_pct=100 * (W.loc[h, y1] > thr).mean(),
                             above_2x_pct=100 * (W.loc[h, y1] > 2).mean(), output_weighted_above_2x_pct=100 * G.loc[h, y0][W.loc[h, y1] > 2].sum() / G.loc[h, y0].sum()))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_persistence.csv'), index=False)
first = (W[YRS] > 2).apply(lambda r: next((y for y in YRS if r[y]), np.nan), axis=1).rename('first_year_above_2x')

# ---------------------------------------------------------------- 3. fuel of the counties above 10x and 2x
rows = []
for y in YRS:
    x, byf = table(y)
    for thr in (2, 10):
        h = x.index[x.ratio > thr]; f = byf.reindex(h).fillna(0).sum()
        for k, v in f.items(): rows.append(dict(year=y, threshold=thr, fuel=k, share_of_host_output_pct=100 * v / f.sum(), share_of_us_output_of_fuel_pct=100 * v / byf[k].sum() if byf[k].sum() else np.nan))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_fuel_mix.csv'), index=False)

# ---------------------------------------------------------------- 4. rurality
R = pd.read_csv(os.path.join(PROC, 'county_rucc.csv'), dtype={'fips2020': 'Int64'}); R = R[R.fips2020.notna()]; R['fips'] = R.fips2020.astype(int).astype(str).str.zfill(5)
R = R.drop_duplicates('fips').set_index('fips'); VINT = {1960: 1974, 1970: 1974, 1980: 1983, 1990: 1993, 2000: 2003, 2010: 2013, 2020: 2023, 2025: 2023}
rows = []
for y, x in PN.groupby('year'):
    x = x.set_index('fips'); nm = (R[f'rucc{VINT[y]}'].reindex(x.index) >= 4)
    for c in LAB + ['all']:
        m = (x.cls == c) if c != 'all' else pd.Series(True, index=x.index)
        rows.append(dict(year=y, rucc_vintage=VINT[y], export_class=c, nonmetro_share_of_counties_pct=100 * nm[m].mean(), nonmetro_share_of_population_pct=100 * x['pop'][m & nm].sum() / x['pop'][m].sum(),
                         nonmetro_share_of_output_pct=100 * x.gen[m & nm].sum() / x.gen[m].sum(), persons_per_gwh_of_output=x['pop'][m].sum() / (x.gen[m].sum() / 1e3) if x.gen[m].sum() else np.nan))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_rurality.csv'), index=False)

# ---------------------------------------------------------------- 5. income, 1989-2023
S = pd.read_csv(os.path.join(PROC, 'county_saipe.csv'), dtype={'fips2020': 'Int64'}); S = S[S.fips2020.notna() & S.mhi_2023usd.notna()]
S['fips'] = S.fips2020.astype(int).astype(str).str.zfill(5); S = S.groupby(['fips', 'year'], as_index=False).agg(mhi=('mhi_2023usd', 'mean'), pov=('pov_all_pct', 'mean'))
POP = D[['fips', 'st', 'year', 'pop']]
def near(y, ys=YRS): return max([v for v in ys if v <= y] or [ys[0]])
def cl(d): return {'cov_type': 'cluster', 'cov_kwds': {'groups': d.st.astype('category').cat.codes}}
rows = []
for y in sorted(S.year.unique()):
    yy = near(y); x = PN[PN.year == yy].set_index('fips')
    d = S[S.year == y].merge(POP[POP.year == min(y, 2024)], on='fips').set_index('fips')
    d['ratio'] = x.ratio.reindex(d.index); d['ratio20'] = W[2020].reindex(d.index); d = d.dropna(subset=['ratio', 'ratio20', 'mhi']); d = d[d['pop'] > 0]
    d['metro'] = (R[f'rucc{VINT[yy]}'].reindex(d.index) <= 3).astype(int); d['grp'] = d.st + '_' + d.metro.astype(str); d['lmhi'] = np.log(d.mhi)
    for name, col in [('hosts of the nearest benchmark year', 'ratio'), ('hosts of 2020, held fixed', 'ratio20')]:
        for thr in (2, 10):
            d['h'] = (d[col] > thr).astype(int)
            for out in ('lmhi', 'pov'):
                q = d.dropna(subset=[out])
                for wname, w in [('population', q['pop']), ('counties', pd.Series(1.0, index=q.index))]:
                    m = smf.wls(f'{out} ~ h + C(grp)', data=q, weights=w).fit(**cl(q))
                    rows.append(dict(year=y, hosts=name, threshold=thr, outcome={'lmhi': 'log median household income', 'pov': 'poverty rate, points'}[out], weights=wname,
                                     host_counties=int(q.h.sum()), difference=m.params['h'], se=m.bse['h'], p=m.pvalues['h'],
                                     raw_ratio_to_others=np.average(q.mhi[q.h == 1], weights=w[q.h == 1]) / np.average(q.mhi[q.h == 0], weights=w[q.h == 0]) if out == 'lmhi' else np.nan))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_income_by_year.csv'), index=False)

# The one contrast named in advance: for the hosts of 2020, held fixed, did income change differently between the first and
# the last year of the income series (1989 and 2023) than in other counties of the same state and metro status?
y0, y1 = int(S.year.min()), int(S.year.max()); a = S[S.year == y0].set_index('fips').mhi; b = S[S.year == y1].set_index('fips').mhi
d = pd.DataFrame({'dl': np.log(b) - np.log(a)}).dropna(); d['st'] = POP[POP.year == 2020].set_index('fips').st.reindex(d.index); d['pop'] = POP[POP.year == 2020].set_index('fips')['pop'].reindex(d.index)
d['ratio20'] = W[2020].reindex(d.index); d = d.dropna(); d = d[d['pop'] > 0]; d['metro'] = (R[f'rucc{VINT[2020]}'].reindex(d.index) <= 3).astype(int); d['grp'] = d.st + '_' + d.metro.astype(str)
rows = []
for thr in (2, 10):
    d['h'] = (d.ratio20 > thr).astype(int)
    for wname, w in [('population', d['pop']), ('counties', pd.Series(1.0, index=d.index))]:
        m = smf.wls('dl ~ h + C(grp)', data=d, weights=w).fit(**cl(d)); ci = m.conf_int().loc['h']
        rows.append(dict(hosts='hosts of 2020, held fixed', threshold=thr, outcome=f'change in log median household income, {y0}-{y1}', weights=wname, host_counties=int(d.h.sum()),
                         counties=len(d), states=d.st.nunique(), fixed_effects=d.grp.nunique(), difference=m.params['h'], se=m.bse['h'], lo=ci[0], hi=ci[1], p=m.pvalues['h']))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_income_change.csv'), index=False); print(pd.DataFrame(rows).round(4).to_string(index=False))

# Counties that became hosts in a period (below 1x at its start, above 2x at its end), against counties that stayed below 1x,
# same state and metro status: change in log income and log population over the period, and over the period before it (placebo).
Sw = S.pivot(index='fips', columns='year', values='mhi'); Pw = D.pivot(index='fips', columns='year', values='pop'); st = D.drop_duplicates('fips').set_index('fips').st
rows = []
for a, b, pa, ia, ib, ipa in [(1990, 2000, 1980, 1989, 2000, None), (2000, 2010, 1990, 2000, 2010, 1989), (2010, 2020, 2000, 2010, 2020, 2000), (2010, 2025, 2000, 2010, 2023, 2000)]:
    d = pd.DataFrame({'st': st, 'r0': W[a], 'r1': W[b]}).dropna(); d = d[d.r0 < 1]; d['h'] = (d.r1 > 2).astype(int); d = d[(d.h == 1) | (d.r1 < 1)]
    d['metro'] = (R[f'rucc{VINT[a]}'].reindex(d.index) <= 3).astype(int); d['grp'] = d.st + '_' + d.metro.astype(str)
    d['fuel'] = PN[PN.year == b].set_index('fips').main_fuel.reindex(d.index)
    d['dinc'] = np.log(Sw[ib] / Sw[ia]).reindex(d.index); d['dpop'] = np.log(Pw[min(b, 2024)] / Pw[a]).reindex(d.index)
    d['dinc_pre'] = np.log(Sw[ia] / Sw[ipa]).reindex(d.index) if ipa else np.nan; d['dpop_pre'] = np.log(Pw[a] / Pw[pa]).reindex(d.index)
    d['w'] = Pw[a].reindex(d.index)
    for out, lab in [('dinc', 'income, over the period'), ('dinc_pre', 'income, period before (placebo)'), ('dpop', 'population, over the period'), ('dpop_pre', 'population, period before (placebo)')]:
        q = d.replace([np.inf, -np.inf], np.nan).dropna(subset=[out, 'w']); q = q[q.w > 0]
        if q.h.sum() < 10: continue
        for wname, w in [('population', q.w), ('counties', pd.Series(1.0, index=q.index))]:
            m = smf.wls(f'{out} ~ h + C(grp)', data=q, weights=w).fit(**cl(q))
            rows.append(dict(period=f'{a}-{b}', outcome='change in log ' + lab, weights=wname, new_hosts=int(q.h.sum()), comparison_counties=int((q.h == 0).sum()),
                             difference=m.params['h'], se=m.bse['h'], p=m.pvalues['h'], main_fuel_of_new_hosts=q[q.h == 1].fuel.value_counts().head(3).to_dict()))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_entry_effects.csv'), index=False)

pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
e = E[(E.output == 'estimated') & (E.demand == 'total_jobs') & E.year.isin(YRS)]
print(e[e.export_class == '>10'][['year', 'counties', 'share_us_output_pct', 'share_us_population_pct']].round(2).to_string(index=False))
print(e[e.export_class == 'all'][['year', 'counties', 'counties_holding_half', 'population_share_of_those_pct', 'surplus_share_of_output_pct', 'gini_output_per_person']].round(3).to_string(index=False))
print('first year above 2x:', first.value_counts().sort_index().to_dict())

# ---------------------------------------------------------------- 6. residential price and bill, 2000-2023 (EIA-861, from 02e)
# Host counties against counties of the same state and metro status: residential price, annual bill and use per customer,
# and the share of customers served by a cooperative. Hosts are those of the benchmark year at or before the EIA-861 year.
UT = pd.read_csv(os.path.join(PROC, 'county_utilities_by_year.csv'), dtype={'fips': str})
rows = []
for y in sorted(UT.year.unique()):
    yy = near(y); x = PN[PN.year == yy].set_index('fips')
    d = UT[UT.year == y].set_index('fips'); d['st'] = x.st.reindex(d.index); d['ratio'] = x.ratio.reindex(d.index); d = d.dropna(subset=['ratio', 'st']); d = d[d.customers_est > 0]
    d['metro'] = (R[f'rucc{VINT[yy]}'].reindex(d.index) <= 3).astype(int); d['grp'] = d.st + '_' + d.metro.astype(str)
    d['lprice'], d['lbill'], d['luse'] = np.log(d.res_price_cents_kwh), np.log(d.res_bill_usd), np.log(d.res_mwh_per_customer)
    for thr in (2, 10):
        d['h'] = (d.ratio > thr).astype(int)
        for out, lab in [('lprice', 'log residential price'), ('lbill', 'log annual bill per customer'), ('luse', 'log use per customer'), ('res_bill_usd', 'annual bill per customer, $'),
                         ('coop_share', 'share of customers with a cooperative')]:
            for wname, w in [('customers', d.customers_est), ('counties', pd.Series(1.0, index=d.index))]:
                m = smf.wls(f'{out} ~ h + C(grp)', data=d, weights=w).fit(**cl(d))
                rows.append(dict(year=y, hosts_of=yy, threshold=thr, outcome=lab, weights=wname, host_counties=int(d.h.sum()), counties=len(d), difference=m.params['h'], se=m.bse['h'],
                                 p=m.pvalues['h'], mean_hosts=np.average(d[out][d.h == 1], weights=w[d.h == 1]), mean_others=np.average(d[out][d.h == 0], weights=w[d.h == 0])))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'c3_host_prices_by_year.csv'), index=False)
q = pd.DataFrame(rows); q = q[(q.weights == 'customers') & (q.threshold == 2)]
print(q.pivot(index='outcome', columns='year', values='difference').round(3).to_string()); print(q.pivot(index='outcome', columns='year', values='p').round(3).to_string())
