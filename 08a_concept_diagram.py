"""08a_concept_diagram.py -- the line drawing at the top of the repository front page.

Cities on the left; generating capacity moving away from them along a lengthening transmission line; a tape measure
comparing the distance then and now; households beside the plants carrying the energy burden. Schematic: not to scale.

The drawing is built once as a list of shapes (hand-drawn wobble included) and rendered twice:
  assets/concept.png            -- for the README (matplotlib)
  assets/concept_editable.pptx  -- the same drawing as native PowerPoint shapes, grouped by element (needs python-pptx)
Other scripts can import concept_primitives() and add_to_slide() to place the editable drawing on their own slides.
"""
import os, sys, glob
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT, PROC, FONTS

INK, GHOST = '#1d1d1d', '#a3a3a3'
CITY, SPRAWL, BURDEN = '#2b4c9b', '#861F41', '#c0782b'
F_CITY, F_PLANT, F_PCITY, F_PHOST, F_TAPE, F_SOLAR, F_SMOKE = '#e8eef8', '#f6e9ee', '#d9e3f4', '#f6e2cc', '#f3e2a6', '#cdd9ec', '#f1f1f1'
W, H = 200.0, 90.0          # drawing units (the PNG is 12 x 5.4 inches)
FONT = 'Source Sans 3'


def wobble(pts, closed, seed, amp=0.3, step=2.0):
    """Hand-drawn look: densify each segment and bend it with a smooth random offset."""
    rng = np.random.default_rng(seed)
    P = np.asarray(pts, float)
    if closed: P = np.vstack([P, P[:1]])
    out = []
    for a, b in zip(P[:-1], P[1:]):
        L = float(np.hypot(*(b - a)))
        if L < 1e-9: continue
        n = max(2, int(L / step) + 1); t = np.linspace(0, 1, n)
        seg = a + (b - a) * t[:, None]; nrm = np.array([-(b - a)[1], (b - a)[0]]) / L
        f1, f2, p1, p2 = rng.uniform(0.5, 1.3), rng.uniform(1.6, 2.8), *rng.uniform(0, 2 * np.pi, 2)
        off = amp * min(1.0, L / 6) * (0.7 * np.sin(2 * np.pi * f1 * t + p1) + 0.3 * np.sin(2 * np.pi * f2 * t + p2))
        seg = seg + nrm * off[:, None]
        out.extend(seg if not out else seg[1:])
    if closed and len(out) > 2: out = out[:-1]
    return [tuple(map(float, p)) for p in out]


def concept_primitives(with_map=True):
    """Every shape of the drawing as dicts: kind ('poly' | 'line' | 'text'), points or position, style, group, z."""
    S = []; seed = [0]
    def nxt(): seed[0] += 1; return seed[0]
    def poly(pts, group, z, fill='#ffffff', edge=INK, lw=2.1, dash=False, wob=True, amp=0.3):
        S.append(dict(kind='poly', pts=wobble(pts, True, nxt(), amp) if wob else [tuple(p) for p in pts], fill=fill, edge=edge, lw=lw, dash=dash, group=group, z=z))
    def line(pts, group, z, edge=INK, lw=2.1, dash=False, wob=True, amp=0.3):
        S.append(dict(kind='line', pts=wobble(pts, False, nxt(), amp) if wob else [tuple(p) for p in pts], edge=edge, lw=lw, dash=dash, group=group, z=z))
    def circle(cx, cy, r, group, z, fill='#ffffff', edge=INK, lw=2.0):
        a = np.linspace(0, 2 * np.pi, 30, endpoint=False); poly(list(zip(cx + r * np.cos(a), cy + r * np.sin(a))), group, z, fill, edge, lw, amp=0.12 * r)
    def text(x, y, s, group, z, size, color, bold=True, ha='left', italic=False):
        S.append(dict(kind='text', x=x, y=y, s=s, size=size, color=color, bold=bold, ha=ha, italic=italic, group=group, z=z))
    def rect(x, y, w, h, group, z, **k): poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], group, z, **k)

    # faint outline of the contiguous US
    if with_map:
        try:
            import geopandas as gpd
            us = gpd.read_file(os.path.join(PROC, 'states_2020.gpkg'))
            us = us[~us.STUSPS.isin(['AK', 'HI', 'PR', 'VI', 'GU', 'MP', 'AS'])].to_crs(5070).dissolve().simplify(15000)
            x0, y0, x1, y1 = us.total_bounds; s = min(172 / (x1 - x0), 86 / (y1 - y0)); ox, oy = 100 - (x1 - x0) * s / 2, 45 - (y1 - y0) * s / 2
            for g in getattr(us.iloc[0], 'geoms', [us.iloc[0]]):
                if g.area < 2e10: continue
                xs, ys = g.exterior.xy
                line(list(zip(ox + (np.array(xs) - x0) * s, oy + (np.array(ys) - y0) * s)), 'US outline', 0, edge='#e4dfd7', lw=1.2, wob=False)
        except Exception as e:
            print('US outline skipped:', e)

    # transmission line: towers on the rising ground, wires arm to arm
    ground = lambda x: 16 + max(0, x - 66) * (11 / 62)
    towers = [(x, ground(x) - 0.3, h) for x, h in [(80, 30), (101, 26), (119, 22)]]
    for f, aw, ya, yb in [(0.72, 0.62, 33, 36.5), (0.88, 0.45, 36, 38.5)]:
        for sg in (-1, 1):
            chain = [(57, ya + 0.8 * sg)] + [(x + sg * aw * h / 2, b + f * h - 0.05 * h) for (x, b, h) in towers] + [(141.5, yb + 0.6 * sg)]
            for p, q in zip(chain[:-1], chain[1:]):
                s_ = np.linspace(0, 1, 24)
                line(list(zip(p[0] + (q[0] - p[0]) * s_, p[1] + (q[1] - p[1]) * s_ - 1.4 * 4 * s_ * (1 - s_))), 'Transmission line', 2, lw=1.1, wob=False)
    for (x, b, h) in towers:
        w = 0.42 * h
        line([(x - w / 2, b), (x - 0.07 * h, b + 0.72 * h), (x, b + h), (x + 0.07 * h, b + 0.72 * h), (x + w / 2, b)], 'Transmission line', 3)
        for f, aw in [(0.72, 0.62), (0.88, 0.45)]:
            line([(x - aw * h / 2, b + f * h), (x + aw * h / 2, b + f * h)], 'Transmission line', 3)
            for sg in (-1, 1): line([(x + sg * aw * h / 2, b + f * h), (x + sg * aw * h / 2, b + f * h - 0.05 * h)], 'Transmission line', 3, lw=1.3)
        ys = np.linspace(b, b + 0.72 * h, 5)
        for a, c in zip(ys[:-1], ys[1:]):
            wa = (w / 2) * (1 - (a - b) / (0.72 * h) * 0.68); wc = (w / 2) * (1 - (c - b) / (0.72 * h) * 0.68)
            line([(x - wa, a), (x + wc, c)], 'Transmission line', 3, lw=1.1); line([(x + wa, a), (x - wc, c)], 'Transmission line', 3, lw=1.1)

    # the city
    for (x, h, w) in [(3, 30, 9), (11, 46, 8), (18, 36, 10), (27, 58, 8), (34, 42, 10), (43, 30, 8), (50, 21, 7)]:
        rect(x, 16, w, h, 'City', 4, fill=F_CITY)
        for wy in np.arange(21, 16 + h - 3, 5):
            for wx in np.arange(x + 1.8, x + w - 2.5, 3.2): line([(wx, wy), (wx + 1.6, wy)], 'City', 5, lw=1.3)
    line([(31, 74), (31, 80)], 'City', 4)

    # where plants used to be (dashed), at the edge of the city
    rect(57, 16, 11, 9, 'Earlier plant', 4, edge=GHOST, lw=1.6, dash=True)
    rect(59.2, 25, 2.2, 13, 'Earlier plant', 4, edge=GHOST, lw=1.6, dash=True); rect(63.6, 25, 2.2, 10, 'Earlier plant', 4, edge=GHOST, lw=1.6, dash=True)

    # the plants, far out on the hills
    HX = np.linspace(128, 200, 30); line(list(zip(HX, 27 + 2.2 * np.sin(np.linspace(0, 3.2, 30)))), 'Plants', 3)
    for i in range(3):
        x, b = 122 + i * 6.2, 26.5 + 0.2 * i
        line([(x + 2.2, b), (x + 2.2, b + 2.2)], 'Plants', 4, lw=1.3); line([(x + 4.6, b), (x + 4.6, b + 3.2)], 'Plants', 4, lw=1.3)
        poly([(x, b + 1.8), (x + 5.4, b + 1.8), (x + 7.0, b + 6.0), (x + 1.6, b + 6.0)], 'Plants', 5, fill=F_SOLAR, lw=1.6)
        for k in (0.33, 0.66): line([(x + 1.6 * k, b + 1.8 + 4.2 * k), (x + 5.4 + 1.6 * k, b + 1.8 + 4.2 * k)], 'Plants', 6, lw=1.0, wob=False)
        line([(x + 2.7, b + 1.8), (x + 4.3, b + 6.0)], 'Plants', 6, lw=1.0, wob=False)
    rect(141, 28, 14, 11, 'Plants', 4, fill=F_PLANT); line([(141, 39), (148, 42), (155, 39)], 'Plants', 4)
    rect(143.5, 39, 2.4, 20, 'Plants', 4, fill=F_PLANT); rect(149, 39, 2.4, 16, 'Plants', 4, fill=F_PLANT)
    for (cx, cy, r) in [(146, 62, 1.8), (149, 64.5, 2.3), (153, 66, 2.8), (150.5, 58, 1.6), (153.5, 60, 2.1), (157.5, 61.5, 2.6)]:
        circle(cx, cy, r, 'Plants', 3, fill=F_SMOKE, edge='#8a8a8a', lw=1.4)
    yy = np.linspace(0, 1, 30); half = 5.6 - 2.4 * np.sin(np.pi * yy * 0.9)
    poly(list(zip(162 - half, 28.5 + 20 * yy)) + list(zip(162 + half[::-1], 28.5 + 20 * yy[::-1])), 'Plants', 4, fill=F_PLANT)
    for (x, b, h, rot) in [(177, 29, 34, 80), (189.5, 28, 24, 25)]:
        poly([(x - 0.6, b), (x - 0.3, b + h), (x + 0.3, b + h), (x + 0.6, b)], 'Plants', 4, lw=1.8)
        for a in np.deg2rad([rot, rot + 120, rot + 240]):
            L = 0.42 * h; d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]]); p0 = np.array([x, b + h])
            poly([p0 + 0.5 * n, p0 + 0.35 * L * d + 1.0 * n, p0 + L * d, p0 - 0.4 * n], 'Plants', 5, lw=1.6)
        circle(x, b + h, 0.9, 'Plants', 6, lw=1.6)

    # ground
    GX = np.linspace(0, 128, 60); line(list(zip(GX, 16 + np.clip(GX - 66, 0, None) * (11 / 62))), 'Ground', 6)

    # the arrow: generating capacity moving away from the city
    t = np.linspace(0, 1, 60)[:, None]
    P0, P1, P2 = np.array([62, 44]), np.array([96, 76]), np.array([129, 57])
    c = (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t ** 2 * P2
    d = 2 * (1 - t) * (P1 - P0) + 2 * t * (P2 - P1); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.c_[-d[:, 1], d[:, 0]]
    hw = 3.0 + 1.0 * t
    pts = list(map(tuple, c + n * hw)) + [tuple(c[-1] + n[-1] * 7.2), tuple(c[-1] + d[-1] * 9), tuple(c[-1] - n[-1] * 7.2)] + list(map(tuple, (c - n * hw)[::-1]))
    poly(pts, 'Arrow', 8, fill=SPRAWL, lw=2.4, amp=0.2)

    # tape measure: the distance then and now
    rect(58, 3.2, 94, 4.2, 'Tape measure', 6, fill=F_TAPE, lw=1.6, amp=0.12)
    for k, xx in enumerate(np.arange(60, 152, 2.0)):
        line([(xx, 3.2), (xx, 4.3 if k % 5 else 5.6)], 'Tape measure', 7, lw=0.9, wob=False)
    for (x1, y_, col, lab) in [(70, 10.2, GHOST, 'then'), (141, 13.6, SPRAWL, 'now')]:
        line([(58, y_), (x1, y_)], 'Tape measure', 7, edge=col, lw=2.0, amp=0.1)
        line([(58, y_ - 1.0), (58, y_ + 1.0)], 'Tape measure', 7, edge=col, lw=2.0, wob=False)
        poly([(x1 + 1.8, y_), (x1 - 0.6, y_ + 1.2), (x1 - 0.6, y_ - 1.2)], 'Tape measure', 7, fill=col, edge=col, lw=1.0, wob=False)
        text(x1 + 2.6, y_, lab, 'Tape measure', 8, 15, col, bold=True, italic=True)

    # people
    def person(x, base, h, fill, group, z):
        r = 0.12 * h; neck = base + h - 2 * r - 0.02 * h; sh, wa, hip = 0.19 * h, 0.135 * h, base + 0.46 * h
        rect(x - wa, base, wa - 0.02 * h, 0.48 * h, group, z, fill=fill, lw=1.8); rect(x + 0.02 * h, base, wa - 0.02 * h, 0.48 * h, group, z, fill=fill, lw=1.8)
        for sg in (-1, 1):
            poly([(x + sg * sh, neck - 0.08 * h), (x + sg * (sh + 0.05 * h), hip + 0.02 * h), (x + sg * (sh - 0.03 * h), hip + 0.02 * h),
                  (x + sg * (sh - 0.06 * h), neck - 0.12 * h)], group, z, fill=fill, lw=1.6)
        poly([(x - wa, hip), (x - sh, neck - 0.09 * h), (x - sh + 0.07 * h, neck), (x + sh - 0.07 * h, neck), (x + sh, neck - 0.09 * h), (x + wa, hip)], group, z + 0.1, fill=fill)
        circle(x, base + h - r, r, group, z + 0.2)
    for x, h in [(11, 25), (21.5, 17), (31, 23.5)]: person(x, 1.2, h, F_PCITY, 'City residents', 9)
    for x, h in [(161, 24), (171, 16.5), (180.5, 25.5)]: person(x, 1.2, h, F_PHOST, 'Host-county households', 9)
    bill = np.array([(186.5, 2.5), (198.5, 4.0), (196.8, 21.5), (184.8, 20.0)]); poly(bill, 'Host-county households', 10, fill='#fffaf2', lw=1.8)
    for k in range(4):
        a = bill[0] + (bill[3] - bill[0]) * (0.25 + 0.16 * k) + (bill[1] - bill[0]) * 0.12
        line([tuple(a), (a[0] + 8.5, a[1] + 1.1)], 'Host-county households', 11, lw=1.2, wob=False)
    text(191.2, 18.0, '$', 'Host-county households', 11, 17, BURDEN, ha='center')

    # labels
    text(3, 83, 'Cities', 'Labels', 12, 34, CITY)
    text(97, 84, 'Generation sprawl', 'Labels', 12, 32, SPRAWL, ha='center')
    text(153, 20.5, 'Energy burden', 'Labels', 12, 30, BURDEN, ha='right')
    return S


def render_png(S, path, dpi=200):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt, matplotlib.patches as mp
    from matplotlib import font_manager as fm
    for f in glob.glob(os.path.join(FONTS, 'source-sans-3-latin-*.ttf')): fm.fontManager.addfont(f)
    plt.rcParams['font.family'] = [FONT, 'DejaVu Sans']
    fig = plt.figure(figsize=(12, 5.4)); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect('equal'); ax.axis('off')
    for p in sorted(S, key=lambda p: p['z']):
        ls = (0, (4, 3)) if p.get('dash') else '-'
        if p['kind'] == 'poly':
            ax.add_patch(mp.Polygon(p['pts'], closed=True, fc=p['fill'] or 'none', ec=p['edge'], lw=p['lw'], ls=ls, joinstyle='round', zorder=p['z']))
        elif p['kind'] == 'line':
            xs, ys = zip(*p['pts']); ax.plot(xs, ys, color=p['edge'], lw=p['lw'], ls=ls, solid_capstyle='round', solid_joinstyle='round', zorder=p['z'])
        else:
            ax.text(p['x'], p['y'], p['s'], fontsize=p['size'], color=p['color'], fontweight='bold' if p['bold'] else 'normal',
                    fontstyle='italic' if p['italic'] else 'normal', ha=p['ha'], va='center', zorder=p['z'])
    fig.savefig(path, dpi=dpi, facecolor='white'); plt.close(fig)


def add_to_slide(slide, S, left, top, width):
    """Place the drawing on a python-pptx slide as native, editable shapes, one group per element."""
    from pptx.util import Emu, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_LINE
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.oxml.ns import qn
    k = width / W
    X = lambda x: int(left + x * k); Y = lambda y: int(top + (H - y) * k)
    rgb = lambda h: RGBColor.from_string(h.lstrip('#').upper())
    groups = {}
    for p in sorted(S, key=lambda p: p['z']):
        if p['group'] not in groups: groups[p['group']] = slide.shapes.add_group_shape(); groups[p['group']].name = p['group']
    for p in sorted(S, key=lambda p: p['z']):
        shapes = groups[p['group']].shapes
        if p['kind'] in ('poly', 'line'):
            pts = [(X(x), Y(y)) for x, y in p['pts']]
            fb = shapes.build_freeform(pts[0][0], pts[0][1], scale=1.0)
            fb.add_line_segments(pts[1:], close=(p['kind'] == 'poly'))
            sh = fb.convert_to_shape()
            if p['kind'] == 'poly' and p['fill']: sh.fill.solid(); sh.fill.fore_color.rgb = rgb(p['fill'])
            else: sh.fill.background()
            sh.line.color.rgb = rgb(p['edge']); sh.line.width = Pt(p['lw'])
            if p.get('dash'): sh.line.dash_style = MSO_LINE.DASH
            ln = sh._element.spPr.find(qn('a:ln')); ln.set('cap', 'rnd')
            if ln.find(qn('a:round')) is None: ln.append(ln.makeelement(qn('a:round'), {}))
            sh.shadow.inherit = False
        else:
            wd = int(len(p['s']) * p['size'] * 0.62 * 12700) + Emu(200000)
            ht = int(p['size'] * 1.6 * 12700)
            x0 = X(p['x']) - (wd if p['ha'] == 'right' else wd // 2 if p['ha'] == 'center' else 0)
            tb = shapes.add_textbox(x0, Y(p['y']) - ht // 2, wd, ht); tf = tb.text_frame
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.word_wrap = False
            para = tf.paragraphs[0]; para.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[p['ha']]
            r = para.add_run(); r.text = p['s']; f = r.font
            f.size = Pt(p['size'] * width / Emu(12 * 914400)); f.bold = p['bold']; f.italic = p['italic']; f.name = FONT; f.color.rgb = rgb(p['color'])
    return groups


if __name__ == '__main__':
    S = concept_primitives()
    os.makedirs(os.path.join(ROOT, 'assets'), exist_ok=True)
    render_png(S, os.path.join(ROOT, 'assets', 'concept.png'))
    print('written: assets/concept.png')
    try:
        from pptx import Presentation
        from pptx.util import Inches
        prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        add_to_slide(sl, S, Inches(0.37), Inches(0.9), Inches(12.6))
        prs.save(os.path.join(ROOT, 'assets', 'concept_editable.pptx')); print('written: assets/concept_editable.pptx')
    except ImportError:
        print('python-pptx not installed: editable PowerPoint version not written')
