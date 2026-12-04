"""05d_figures_demand_hosts.py -- figures for the demand-weighted measures (05a, 05b) and the host-county analysis (05c).

figures/fig27_distance_to_demand : (a) relative sprawl since 1970 with population or electricity demand as the weight;
                                   (b) estimated against reported zone loads, 2019-2023 (validation of the demand estimate).
figures/fig28_host_counties      : (a) share of US capacity and population in counties whose capacity share exceeds their
                                   demand share by 2x and 10x, 1970-2025; (b) generation and households by county
                                   generation-to-demand ratio, 2020; (c, d) household electricity spending and low-income
                                   energy burden by ratio, against counties generating under half their own demand.
figures/supp/S21_zone_trends_pjm : reported against estimated change in PJM zone loads, 2015-2023.
"""
import os, sys, glob, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.ticker
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
for f in glob.glob(os.path.join(FONTS, 'source-sans-3-latin-*.ttf')): fm.fontManager.addfont(f)
from figstyle import STYLE, W1, W15, W2, finish, save_all, ACCENT, ACCENT_LIGHT, CONTRAST, TEAL, OCHRE, PURPLE, INK, GREY, LIGHT, NEAR_FAR
plt.rcParams.update(STYLE)
POPC = CONTRAST
ISO_COL = {'PJM': ACCENT, 'MISO': TEAL, 'CAISO': OCHRE}
SUPP = os.path.join(FIG, 'supp'); os.makedirs(SUPP, exist_ok=True)
R = lambda f: pd.read_csv(os.path.join(OUT, f))

def save(fig, name, d=FIG):
    finish(fig, name); save_all(fig, os.path.join(d, name), vector=(d == FIG))

# ---------- fig27: distance to electricity demand ----------
M, Z, V = R('c1_demand_weighted_metrics.csv'), R('validation_demand_zone_detail.csv'), R('validation_demand_zone_loads.csv')
fig, ax = plt.subplots(1, 2, figsize=(W2, 3.3), gridspec_kw={'width_ratios': [1.2, 1]})
for w, c, lab, lw in [('population', INK, 'Population', 2.0), ('demand, industry by jobs', ACCENT, 'Total electricity demand', 2.0),
                      ('commercial', OCHRE, 'Commercial demand', 1.1), ('industrial', TEAL, 'Industrial demand', 1.1)]:
    d = M[M.weight == w]
    ax[0].plot(d.year, d.relative_sprawl_since_1970, '-o', color=c, lw=lw, ms=2.8, label=lab)
    ax[0].annotate(f'{d.relative_sprawl_since_1970.iloc[-1]:.1f}', (d.year.iloc[-1], d.relative_sprawl_since_1970.iloc[-1]),
                   xytext=(4, 0), textcoords='offset points', va='center', fontsize=7, color=c)
ax[0].axhline(0, color=GREY, lw=0.7); ax[0].set_xlim(1966, 2031); ax[0].set_xticks(range(1970, 2030, 10))
ax[0].set_ylabel('Relative generation sprawl since 1970 (km)')
ax[0].set_title('a  Relative sprawl by weighting variable', loc='left'); ax[0].legend(fontsize=7.5, loc='upper left')
for iso, c in ISO_COL.items():
    d = Z[Z.iso == iso]
    ax[1].scatter(d.total_rep / 1000, d.total_jobs / 1000, s=14, color=c, alpha=0.8, linewidths=0.3, edgecolors='white', label=iso)
lim = (5, 300)
ax[1].plot(lim, lim, color=GREY, lw=0.8, ls='--'); ax[1].set_xscale('log'); ax[1].set_yscale('log'); ax[1].set_xlim(lim); ax[1].set_ylim(lim)
for axis in (ax[1].xaxis, ax[1].yaxis):
    axis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:g}')); axis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax[1].set_xticks([10, 30, 100, 300]); ax[1].set_yticks([10, 30, 100, 300])
ax[1].set_xlabel('Reported zone load (TWh)'); ax[1].set_ylabel('Estimated zone demand (TWh)')
v = V.iloc[0]
ax[1].text(0.97, 0.04, f'{int(v.zone_years)} zone-years\nr (log) = {v.log_corr:.2f}\nmedian error {v.median_abs_error_pct:.0f}%',
           transform=ax[1].transAxes, ha='right', va='bottom', fontsize=7.2, color='#333')
ax[1].set_title('b  Validation of the demand estimate', loc='left'); ax[1].legend(fontsize=7.2, loc='upper left', handletextpad=0.2)
fig.tight_layout()
fig.text(0.01, -0.15, 'Relative sprawl: change since 1970 in the capacity-weighted distance to the nearest 2020 urban area (≥50,000) minus the change in the\n'
         'weighted mean distance of population or demand. Demand: state retail sales by class (EIA SEDS) shared to counties by population; industrial sales\n'
         'by manufacturing and mining employment (County Business Patterns). (b) Annual zone loads, 2019–2023 (Feng and You, MIT); dashed line 1:1;\n'
         'the points well above the line are the East Kentucky (EKPC) zone, whose counties are assigned to it whole.',
         fontsize=6.5, color='#444')
save(fig, 'fig27_distance_to_demand')

# ---------- fig28: concentration of generation and household energy costs ----------
C, P, E = R('c3_capacity_concentration.csv'), R('c3_host_county_profile_2020.csv').set_index('group'), R('c3_host_costs_by_export_ratio.csv')
fig, ax = plt.subplots(2, 2, figsize=(W2, 5.6)); ax = ax.ravel()
for col, c, m, ls, lab in [('capacity_share_gt2x', ACCENT, 'o', '-', 'Capacity, 2'), ('capacity_share_gt10x', ACCENT, 'o', '--', 'Capacity, 10'),
                           ('population_share_gt2x', POPC, 's', '-', 'Population, 2'), ('population_share_gt10x', POPC, 's', '--', 'Population, 10')]:
    ax[0].plot(C.year, C[col], marker=m, ls=ls, color=c, lw=1.8 if ls == '-' else 1.2, ms=3, label=lab)
ax[0].set_ylim(0, 112); ax[0].set_yticks(range(0, 81, 20)); ax[0].set_ylabel('Share of the contiguous US total (%)')
ax[0].legend(fontsize=6.5, ncol=2, loc='upper left', columnspacing=1.2, title='Counties with capacity share above\ntheir demand share by a factor of', title_fontsize=6.5, alignment='left')
ax[0].set_title('a  Capacity and population in surplus counties', loc='left')
groups = ['Makes <10% of own use', 'Makes 10-50%', 'About balanced (0.5-2x)', 'Exports 2-10x', 'Exports >10x']
glab = ['<0.1', '0.1–0.5', '0.5–2', '2–10', '>10']
y = np.arange(len(groups))
for off, col, c, lab in [(0.2, 'share_us_generation_pct', ACCENT, 'Net generation'), (-0.2, 'share_us_households_pct', POPC, 'Households')]:
    ax[1].barh(y + off, P.loc[groups, col], height=0.38, color=c, label=lab)
    for i, gname in enumerate(groups):
        ax[1].text(P.loc[gname, col] + 0.8, i + off, f'{P.loc[gname, col]:.0f}%', va='center', fontsize=7)
ax[1].set_yticks(y, glab, fontsize=8); ax[1].set_ylabel('County generation relative to own demand'); ax[1].set_xlim(0, 50)
ax[1].set_xlabel('Share of the contiguous US total, 2020 (%)'); ax[1].grid(axis='y', visible=False)
ax[1].legend(fontsize=7, loc='center right'); ax[1].set_title('b  Generation and households, 2020', loc='left')
bins, blab = ['0.5-2', '2-5', '5-20', 'over_20'], ['0.5–2', '2–5', '5–20', '>20']
for k, (out, unit, ttl) in enumerate([('elec_per_hh', 'Difference in electricity spending\n(US$ per household per year)', 'c  Household electricity expenditure'),
                                       ('low_elec_burden_pct', 'Difference in electricity burden\n(percentage points of income)', 'd  Electricity bill ÷ income, households ≤80% AMI')]):
    d = E[E.outcome == out].set_index('export_ratio').loc[bins]; a = ax[k + 2]
    a.bar(blab, d.difference_vs_under_half, color=ACCENT, width=0.55)
    a.errorbar(blab, d.difference_vs_under_half, yerr=1.96 * d.se, fmt='none', ecolor=INK, lw=0.9, capsize=3)
    a.axhline(0, color=INK, lw=0.7); a.set_ylabel(unit); a.set_xlabel('County generation relative to own demand, 2020'); a.grid(axis='x', visible=False)
    if out == 'elec_per_hh':          # the same contrast for all counties above twice their demand: as observed, and with every county given the national household mix
        SP = R('c3_host_costs_specifications.csv')
        ob = SP[SP.specification.str.startswith('Baseline') & (SP.outcome == 'elec_per_hh')].iloc[0]; sd = SP[SP.specification.str.startswith('Every county given') & (SP.outcome == 'std_elec_per_hh')].iloc[0]
        for xk, r_, mf in [(4.7, ob, ACCENT), (6.0, sd, 'white')]:
            a.errorbar([xk], [r_.difference], yerr=[1.96 * r_.se], fmt='o', ms=5, mfc=mf, mec=ACCENT, mew=1.2, ecolor=INK, lw=0.9, capsize=3)
        a.axvline(3.85, color='#bbbbbb', lw=0.6, ls=':')
        a.set_xticks([0, 1, 2, 3, 4.7, 6.0], blab + ['>2\nobserved', '>2\nnational\nmix'], fontsize=7.5)
    a.set_title(ttl, loc='left')
    a.text(0.03, 0.96, 'Reference: counties generating less\nthan half of their own demand', transform=a.transAxes, va='top', fontsize=6.8, color='#444')
    a.set_ylim(min(0, a.get_ylim()[0]), a.get_ylim()[1] * 1.25)
fig.tight_layout()
fig.text(0.01, -0.035, '(a) Ratio: county share of US operating capacity ÷ county share of US electricity demand. (c, d) Difference from counties generating less than half '
         'their own demand,\nsame state and metro/non-metro status, household-weighted; bars show 95% intervals with standard errors clustered by state. '
         'Household electricity expenditure and income: DOE LEAD 2022.\nDemand: EIA SEDS with County Business Patterns. Net generation: EIA-923.',
         fontsize=6.5, color='#444')
save(fig, 'fig28_host_counties')

# ---------- S21: change in PJM zone loads, reported vs estimated ----------
T = R('validation_demand_zone_trends_detail.csv'); T = T[T.iso == 'PJM']
s = R('validation_demand_zone_trends.csv'); s = s[(s.iso == 'PJM') & (s.cls == 'total')].iloc[0]
fig, ax = plt.subplots(figsize=(W1 * 1.3, 3.9))
ax.scatter(T.reported_change_pct, T.estimated_change_pct, s=22, color=ACCENT, alpha=0.85, linewidths=0.4, edgecolors='white')
LABEL = ['DOM', 'EKPC PJM', 'COMED', 'AEP', 'DAY', 'AECO', 'PEPCO']
for _, r in T[T.zone.isin(LABEL)].iterrows():
    ax.annotate(r.zone.replace(' PJM', ''), (r.reported_change_pct, r.estimated_change_pct), xytext=(3, 2), textcoords='offset points', fontsize=7, color='#444')
lim = (-15, 32); ax.plot(lim, lim, color=GREY, lw=0.8, ls='--'); ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel('Reported change in zone load, 2015–2023 (%)'); ax.set_ylabel('Estimated change in zone demand, 2015–2023 (%)')
ax.text(0.97, 0.04, f'{int(s.zones)} zones\nr = {s.change_corr:.2f}, rank r = {s.change_rank_corr:.2f}', transform=ax.transAxes, ha='right', va='bottom', fontsize=7.5)
ax.set_title('Change in PJM zone loads, 2015–2023', loc='left')
save(fig, 'S21_zone_trends_pjm', SUPP)
cap_file = os.path.join(SUPP, 'captions.json')
caps = json.load(open(cap_file)) if os.path.exists(cap_file) else []
caps = [c for c in caps if c['file'] != 'S21_zone_trends_pjm.png'] + [{'file': 'S21_zone_trends_pjm.png', 'cap':
        'Reported (Feng and You, MIT) against estimated change in annual load for the PJM transmission zones, 2015–2023; dashed line 1:1. '
        'The estimated changes correlate closely with the reported ones, with Dominion (DOM) growing fastest in both, but lie below '
        'the reported change in all 19 zones because state sales are shared by population and employment.'}]
json.dump(caps, open(cap_file, 'w'), indent=1)
print('written: fig27_distance_to_demand, fig28_host_counties, supp/S21_zone_trends_pjm')
