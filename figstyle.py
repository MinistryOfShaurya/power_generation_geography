"""figstyle.py -- one place for how the figures are finished and saved.

Widths are those of a printed journal page (single column 90 mm, one and a half 140 mm, full width 190 mm). Type is Helvetica (or Arial) at 5.5 to 7 pt, lines are thin, and there are no gridlines. A figure
carries no notes, sources or descriptive titles: these belong in the caption. A panel keeps its letter, and a small
multiple keeps its short label (a year or a fuel). Every figure is saved as PNG (for the Word files) and as PDF (vector, for
production).
"""
import os, re
import logging
import matplotlib.pyplot as plt
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)          # a machine without Helvetica or Arial falls back to the next family, silently

MM = 1 / 25.4
W1, W15, W2 = 90 * MM, 140 * MM, 190 * MM          # figure widths in inches
# Colours: one accent and one contrast for the two things compared in a panel, three more for further series, and neutral greys.
ACCENT, CONTRAST, TEAL, OCHRE, PURPLE = '#C8442C', '#2B6CA3', '#2E9C8F', '#D49A2A', '#7A5FA8'
ACCENT_LIGHT, INK, GREY, LIGHT = '#EDA998', '#1A1A1A', '#8C8C8C', '#D0D0D0'
NEAR_FAR = ['#7F2010', '#C8442C', '#E88B6E', '#F6CDB8', '#9EC3DC', '#2B6CA3']          # six distance bands, from inside an urban area to over 100 km
STYLE = {'font.family': ['Helvetica Neue', 'Helvetica', 'Arial', 'Source Sans 3', 'DejaVu Sans'], 'font.size': 7,
         'axes.spines.top': False, 'axes.spines.right': False, 'axes.titleweight': 'bold', 'axes.titlesize': 8, 'axes.titlepad': 5, 'axes.labelsize': 7,
         'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5, 'legend.frameon': False, 'legend.handlelength': 1.6,
         'figure.dpi': 100, 'savefig.dpi': 400, 'axes.grid': False, 'axes.linewidth': 0.5, 'xtick.major.width': 0.5, 'ytick.major.width': 0.5,
         'xtick.major.size': 2.5, 'ytick.major.size': 2.5, 'xtick.minor.size': 1.5, 'ytick.minor.size': 1.5, 'xtick.minor.width': 0.4, 'ytick.minor.width': 0.4,
         'lines.linewidth': 1.1, 'lines.markersize': 2.6, 'patch.linewidth': 0.4, 'axes.axisbelow': True, 'pdf.fonttype': 42}

def finish(fig, name, keep_titles=False):
    """Strip the notes written on the figure and the descriptive titles; the removed text is printed so that it can be checked against the caption."""
    for t in list(fig.texts):
        if t.get_text().strip(): print(f'NOTE {name}: ' + ' '.join(t.get_text().split()))
        t.remove()
    for t in fig.findobj(lambda o: hasattr(o, 'get_fontsize') and hasattr(o, 'get_text')):          # type between 5.5 and 7 pt at the printed size
        if t.get_fontsize() > 7.01: t.set_fontsize(7)
        elif t.get_fontsize() < 5.5: t.set_fontsize(5.5)
    for ax in fig.axes:
        for ln in ax.lines:
            if ln.get_linewidth() > 1.3: ln.set_linewidth(1.3)
            if ln.get_markersize() > 3.2: ln.set_markersize(3.2)
    if keep_titles: return
    titled = [ax for ax in fig.axes if any(ax.get_title(loc=l) for l in ('left', 'center', 'right'))]
    for ax in titled:
        for l in ('left', 'center', 'right'):
            t = ax.get_title(loc=l)
            if not t: continue
            if getattr(ax, '_keep_title', False): continue          # a place name on a map inset
            m = re.match(r'^([a-z])\s\s', t)
            if m: ax.set_title(m.group(1), loc=l, fontsize=8, fontweight='bold'); print(f'TITLE {name}: {t}')          # the panel letter stays
            elif len(titled) == 1: ax.set_title('', loc=l); print(f'TITLE {name}: {t}')  # a single panel needs no title
            # otherwise a short label of a small multiple (a year, a fuel): kept

def save_all(fig, path_no_ext, vector=True, **kw):
    fig.savefig(path_no_ext + '.png', bbox_inches='tight', **kw)
    if vector:
        fig.savefig(path_no_ext + '.pdf', bbox_inches='tight')
    plt.close(fig)
