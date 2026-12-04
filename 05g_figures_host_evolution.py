"""05g_figures_host_evolution.py -- figures for the host-county results over time (05f).

figures/fig31_host_evolution : (a) share of US output and of US population in counties generating more than ten times their own
                               demand, 1960-2025, under four definitions; (b) fuel mix of the output of those counties;
                               (c) persistence: where the hosts of 1970 are later, and where the hosts of 2025 were earlier.
figures/fig32_host_income    : median household income of host counties against counties in the same state and with the same
                               metropolitan status, 1989-2023 (hosts of 2020 held fixed, and hosts of the nearest benchmark year).
"""
import os, sys, glob
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
for f in glob.glob(os.path.join(FONTS, 'source-sans-3-latin-*.ttf')): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': ['Source Sans 3', 'DejaVu Sans'], 'font.size': 9.5, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.titleweight': 'bold', 'axes.titlesize': 9.5, 'axes.labelsize': 8.5, 'legend.frameon': False,
                     'figure.dpi': 100, 'savefig.dpi': 300, 'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': 0.6,
                     'axes.axisbelow': True})
MAROON, INK, POPC, GREY = '#861F41', '#222222', '#2b7bba', '#9a9a9a'
R = lambda f: pd.read_csv(os.path.join(OUT, f))
E, P, F, I = R('c3_host_evolution.csv'), R('c3_host_persistence.csv'), R('c3_host_fuel_mix.csv'), R('c3_host_income_by_year.csv')
YEARS = [1960, 1970, 1980, 1990, 2000, 2010, 2020, 2025]

fig, ax = plt.subplots(1, 3, figsize=(7.4, 4.3)); a, b, c = ax.ravel()          # main text: who hosts (the income comparison is a separate figure, for the supplement)
fig2, d = plt.subplots(figsize=(4.6, 3.6))

# a: share of output and of population
top = E[E.export_class == '>10']
for out, dem, col, ls, lw, lab in [('estimated', 'total_jobs', MAROON, '-', 2.0, 'Output, estimated'),
                                   ('reported', 'total_jobs', INK, '-', 1.6, 'Output, reported (2005–2025)'),
                                   ('national_cf', 'total_jobs', MAROON, ':', 1.1, 'Output, national capacity factors'),
                                   ('estimated', 'total', MAROON, '--', 1.1, 'Output, industrial demand by population'),
                                   ('capacity', 'total_jobs', GREY, '-', 1.3, 'Capacity')]:
    q = top[(top.output == out) & (top.demand == dem)].sort_values('year')
    a.plot(q.year, q.share_us_output_pct, ls, color=col, lw=lw, marker='o', ms=2.6, label=lab)
q = top[(top.output == 'estimated') & (top.demand == 'total_jobs')].sort_values('year')
a.plot(q.year, q.share_us_population_pct, '-', color=POPC, lw=2.0, marker='o', ms=2.6, label='Population')
a.set_ylim(0, 50); a.set_xlim(1957, 2028); a.set_xticks([1960, 1980, 2000, 2020]); a.set_ylabel('Share of US total (%)')
a.set_title('a  Share of US total', loc='left'); a.legend(fontsize=6.4, ncol=1, loc='upper center', bbox_to_anchor=(0.5, -0.11))

# b: fuel mix of host output
G = [('coal', ['coal']), ('gas', ['gas', 'gas_peaker']), ('nuclear', ['nuclear']), ('hydro', ['hydro']), ('wind', ['wind']), ('solar', ['solar']),
     ('other', ['oil', 'other', 'storage'])]
M = F[F.threshold == 10].pivot(index='year', columns='fuel', values='share_of_host_output_pct').fillna(0).reindex(YEARS)
stack = [M[[k for k in ks if k in M]].sum(axis=1).values for _, ks in G]
b.stackplot(YEARS, stack, colors=[FUEL_COLOR[g] for g, _ in G], labels=[{'gas': 'Gas', 'other': 'Oil and other'}.get(g, g.capitalize()) for g, _ in G],
            linewidth=0.4, edgecolor='white')
b.set_ylim(0, 100); b.set_xlim(1960, 2025); b.set_xticks([1960, 1980, 2000, 2020]); b.set_ylabel('Share of their output (%)')
b.set_title('b  What they generate', loc='left'); b.legend(fontsize=6.4, ncol=2, loc='upper center', bbox_to_anchor=(0.5, -0.11), columnspacing=1.0, handlelength=1.2)

# c: persistence
for h, col, lab in [(1970, MAROON, 'Hosts of 1970 over 2 times, later'),
                    (2025, INK, 'Hosts of 2025 over 2 times, earlier')]:
    q = P[(P.hosts_of == h) & (P.threshold == 10)].sort_values('compared_with')
    x = list(q.compared_with) + [h]; y = list(q.above_2x_pct) + [100]; o = np.argsort(x)
    c.plot(np.array(x)[o], np.array(y)[o], '-o', color=col, lw=1.8, ms=3, label=lab)
    y10 = list(q.still_above_threshold_pct) + [100]
    c.plot(np.array(x)[o], np.array(y10)[o], '--o', color=col, lw=1.0, ms=2.2, label='   over 10 times')
    c.plot([h], [100], 'o', ms=6.5, mfc='white', mec=col, mew=1.2, zorder=5)          # the reference year: 100% by construction
c.set_ylim(0, 105); c.set_xlim(1957, 2028); c.set_xticks([1960, 1980, 2000, 2020]); c.set_ylabel('Share of counties (%)')
c.set_title('c  Persistence', loc='left'); c.legend(fontsize=6.4, loc='upper center', bbox_to_anchor=(0.5, -0.11))

# d: income against comparable counties
for hosts, thr, col, ls, lab in [('hosts of 2020, held fixed', 10, MAROON, '-', 'Over 10 times: hosts of 2020, held fixed'),
                                 ('hosts of the nearest benchmark year', 10, MAROON, '--', 'Over 10 times: hosts of the nearest benchmark year'),
                                 ('hosts of 2020, held fixed', 2, INK, '-', 'Over 2 times: hosts of 2020, held fixed'),
                                 ('hosts of the nearest benchmark year', 2, INK, '--', 'Over 2 times: hosts of the nearest benchmark year')]:
    q = I[(I.hosts == hosts) & (I.threshold == thr) & (I.outcome == 'log median household income') & (I.weights == 'population')].sort_values('year')
    y = 100 * (np.exp(q.difference) - 1); lo = 100 * (np.exp(q.difference - 1.96 * q.se) - 1); hi = 100 * (np.exp(q.difference + 1.96 * q.se) - 1)
    if ls == '-': d.fill_between(q.year, lo, hi, color=col, alpha=0.11, lw=0)
    d.plot(q.year, y, ls, color=col, lw=1.7 if ls == '-' else 1.0, marker='o' if ls == '-' else None, ms=2.0, label=lab)
d.axhline(0, color=GREY, lw=0.8); d.set_xlim(1988, 2024); d.set_ylabel('Median household income, difference (%)')
d.set_title('Income against comparable counties', loc='left'); d.legend(fontsize=6.4, loc='upper center', bbox_to_anchor=(0.5, -0.12))
fig.tight_layout(w_pad=1.2); fig2.tight_layout()
fig2.savefig(os.path.join(FIG, 'fig32_host_income.png'), bbox_inches='tight'); fig2.savefig(os.path.join(FIG, 'fig32_host_income.pdf'), bbox_inches='tight')
fig.savefig(os.path.join(FIG, 'fig31_host_evolution.png'), bbox_inches='tight'); fig.savefig(os.path.join(FIG, 'fig31_host_evolution.pdf'), bbox_inches='tight')
print('fig31_host_evolution and fig32_host_income written')
