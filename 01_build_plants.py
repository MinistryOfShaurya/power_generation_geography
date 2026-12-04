"""01_build_plants.py
Build a generator-level table of every US generating unit we can document, 1890s-2025,
including retired units, with coordinates, fuel class, capacity, opening and retirement year.

Sources (all public, EIA):
  * EIA-860 2025 final (Operable, Proposed, Retired and Canceled sheets) + plant file (coords)
  * EIA-860 2013/2016/2019/2022/2024 (Retired sheets and plant coordinates for plants that
    have since dropped out of the current file)
  * EIA-860A 1990-2000 (utility generators, incl. 1990 'RE' records that carry retirements
    back to the 1950s-1980s) and EIA-860B 1998-2000 (non-utility generators)
Units that existed in the 1990s files but are absent from every modern file are treated as
retired; retirement year = reported retirement year if present, else (last year observed + 1).
Coordinates: plant lat/lon from the most recent EIA-860 plant file that has the plant; if none,
the 2020 population-weighted centroid of the plant's county (flag coord_source='county').

Output: data_processed/generators.parquet and generators.csv
"""
import re, glob, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ROOT, RAW, PROC as OUT  # project folder: set once in paths.py

COAL = {'BIT','SUB','LIG','RC','ANT','WC','SC','COL','SGC','CLG'}
GAS = {'NG','BFG','OG','PG','SG','LFG_X','GAS','PRG','COG','LPG','NGS','BG'}
OIL = {'DFO','RFO','JF','KER','PC','WO','FO1','FO2','FO3','FO4','FO5','FO6','PET','OO','CRU','RG','TOP','WOC','PCD','OIL'}
NUC = {'NUC','UR','TH','PU'}
WATER = {'WAT','WH'}
def fuel_class(es, pm, tech=''):
    es = str(es or '').strip().upper(); pm = str(pm or '').strip().upper(); tech = str(tech or '')
    if pm in ('BA','ES','FW','CE') or 'Batter' in tech or 'Flywheel' in tech or es in ('MWH',): return 'storage'
    if pm == 'PS' or 'Pumped Storage' in tech: return 'storage'
    if es in WATER or pm in ('HY','HC','HL'): return 'hydro'
    if es == 'WND' or pm in ('WT','WS'): return 'wind'
    if es in ('SUN','SOL') or pm in ('PV','ST_SOLAR','CP'): return 'solar'
    if es in NUC: return 'nuclear'
    if es in COAL: return 'coal'
    if es in GAS: return 'gas_peaker' if pm in ('GT','IC','CE','JE','IG') else 'gas'
    if es in OIL: return 'oil'
    return 'other'

def norm_gen(g):
    g = str(g).strip().upper()
    g = re.sub(r'\.0$', '', g)
    return g.lstrip('0') or '0'

def raw_gen(g):
    return re.sub(r'\.0$', '', str(g).strip().upper())

def keep_apart(o):
    """IDs that differ only in leading zeros at the same plant and in the same file (e.g. 0001 and 001 at Equus
    Freeport Power) are separate units: keep their original IDs so plant + generator ID stays unique."""
    clash = o.duplicated(['plant_id', 'gen_id'], keep=False) & ~o.duplicated(['plant_id', 'gen_id_raw'], keep=False)
    if clash.any():
        print('generator IDs kept as written to avoid a clash:', o.loc[clash, ['plant_id', 'gen_id_raw']].values.tolist())
        o.loc[clash, 'gen_id'] = o.loc[clash, 'gen_id_raw']
    return o

def read_860(path, sheet):
    return pd.read_excel(path, sheet_name=sheet, skiprows=1)

# ---------- 1. modern EIA-860 ----------
f25 = os.path.join(RAW, 'eia860_2025', '3_1_Generator_Y2025.xlsx')
op = read_860(f25, 'Operable'); op['status_class'] = 'operable'
rt = read_860(f25, 'Retired and Canceled'); rt['status_class'] = np.where(rt['Status'].astype(str).str.upper().str.startswith('RE', na=False), 'retired', 'canceled')
pr = read_860(f25, 'Proposed'); pr['status_class'] = 'proposed'
op = op[pd.to_numeric(op['Plant Code'], errors='coerce').notna()]
rt = rt[pd.to_numeric(rt['Plant Code'], errors='coerce').notna()]
pr = pr[pd.to_numeric(pr['Plant Code'], errors='coerce').notna()]

def modern(df, vintage):
    o = pd.DataFrame({
        'plant_id': pd.to_numeric(df['Plant Code']).astype(int),
        'gen_id': df['Generator ID'].map(norm_gen), 'gen_id_raw': df['Generator ID'].map(raw_gen),
        'plant_name': df.get('Plant Name'), 'state': df.get('State'), 'county': df.get('County'),
        'technology': df.get('Technology'), 'prime_mover': df.get('Prime Mover'),
        'energy_source': df.get('Energy Source 1'),
        'cap_mw': pd.to_numeric(df.get('Nameplate Capacity (MW)'), errors='coerce'),
        'summer_mw': pd.to_numeric(df.get('Summer Capacity (MW)'), errors='coerce'),
        'status_class': df['status_class'], 'status': df.get('Status'),
    })
    if 'Operating Year' in df: o['open_year'] = pd.to_numeric(df['Operating Year'], errors='coerce')
    elif 'Current Year' in df: o['open_year'] = pd.to_numeric(df['Current Year'], errors='coerce')
    o['retire_year'] = pd.to_numeric(df['Retirement Year'], errors='coerce') if 'Retirement Year' in df else np.nan
    o['planned_retire_year'] = pd.to_numeric(df['Planned Retirement Year'], errors='coerce') if 'Planned Retirement Year' in df else np.nan
    o['source'] = f'EIA-860 {vintage}'
    return o

g = keep_apart(pd.concat([modern(op, 2025), modern(rt, 2025), modern(pr, 2025)], ignore_index=True))
keys = set(zip(g.plant_id, g.gen_id))

# older retired sheets
for y in [2024, 2022, 2019, 2016, 2013]:
    fs = glob.glob(os.path.join(RAW, 'eia860_hist', f'e{y}', '3_1_Generator*'))
    if not fs: continue
    r = read_860(fs[0], 'Retired and Canceled')
    r = r[pd.to_numeric(r['Plant Code'], errors='coerce').notna()]
    r['status_class'] = np.where(r['Status'].astype(str).str.upper().str.startswith('RE', na=False), 'retired', 'canceled')
    m = keep_apart(modern(r, y))
    m = m[[k not in keys for k in zip(m.plant_id, m.gen_id)]]
    keys |= set(zip(m.plant_id, m.gen_id)); g = pd.concat([g, m], ignore_index=True)
    print(f'added {len(m)} units from EIA-860 {y} retired sheet')

# ---------- 2. 1990s backfill ----------
recs = []
def add(year, plant, gen, pm, cap_mw, es, inyr, status, ret_yr, src):
    recs.append(dict(obs_year=year, plant_id=plant, gen_id=gen, prime_mover=pm, cap_mw=cap_mw,
                     energy_source=es, open_year=inyr, status=status, retire_year_rep=ret_yr, source=src))

def utility_type3(path, year, cols):
    d = pd.read_excel(path)
    c = cols
    d = d[pd.to_numeric(d[c['plant']], errors='coerce').notna()]
    for _, r in d.iterrows():
        st = str(r[c['status']]).strip().upper() if pd.notna(r[c['status']]) else ''
        pst = str(r[c['pstatus']]).strip().upper() if c.get('pstatus') and pd.notna(r[c['pstatus']]) else ''
        cap = pd.to_numeric(r[c['cap']], errors='coerce')
        if st in ('OP','SB','OS','SC','TS','OA','OR'):
            add(year, int(r[c['plant']]), norm_gen(r[c['gen']]), r[c['pm']], (cap or 0)/1000.0, r[c['es']],
                pd.to_numeric(r[c['inyr']], errors='coerce'), 'existing', np.nan, f'EIA-860A {year}')
        elif pst in ('RE',):
            ry = pd.to_numeric(r[c['ret']], errors='coerce')
            add(year, int(r[c['plant']]), norm_gen(r[c['gen']]), r[c['pm']], (cap or 0)/1000.0, r[c['es']],
                pd.to_numeric(r[c['inyr']], errors='coerce'), 'retired', ry if ry and ry > 1800 else np.nan, f'EIA-860A {year}')

c90 = dict(plant='Plant Code', gen='Generator Code', pm='Prime Mover', cap='Nameplate Capacity', es='Energy Source 1',
           inyr='In-Service Year', status='Status Code', pstatus='Status Code.1', ret='Retire/Cancel Year')
cN = dict(plant='PLNTCODE', gen='GENCODE', pm='PRIMEMOVER', cap='NAMEPLATE', es='OPENSRC1', inyr='INSERVYR',
          status='STATUSCODE', pstatus='PRSTATUSCD', ret='RETIREYR')
files = {1990: ('a1990/GENTYPE3Y90.xls', c90), 1991: ('a1991/GENTYPE3Y91.xls', c90),
         1992: ('a1992/TYPE392.xls', cN), 1993: ('a1993/TYPE393.xls', cN), 1994: ('a1994/TYPE394.xls', cN),
         1995: ('a1995/TYPE3Y95.xls', cN), 1996: ('a1996/TYPE3Y96.xls', cN), 1997: ('a1997/GENERTOR.xls', cN)}
for y, (f, c) in files.items():
    p = os.path.join(RAW, 'eia860a', f)
    cc = dict(c)
    hdr = pd.read_excel(p, nrows=0).columns
    if cc['es'] not in hdr: cc['es'] = 'ENERGYSCE1' if 'ENERGYSCE1' in hdr else cc['es']
    if cc['plant'] not in hdr:  # 1991 may use 1990-style or other headers
        print('header mismatch', y, list(hdr)[:12]); continue
    utility_type3(p, y, cc)
    print('read', y, len(recs))

for y in (1998, 1999, 2000):
    d = pd.read_excel(os.path.join(RAW, 'eia860a', f'a{y}', f'ExistingGenerators{y}.xls'))
    for _, r in d.iterrows():
        add(y, int(r.PLANT_CODE), norm_gen(r.GENERATOR_ID), r.PRIMEMOVER, pd.to_numeric(r.EXISTING_NAMEPLATE, errors='coerce'),
            r.EXISTING_ENERGY_SOURCE_1, pd.to_numeric(r.OPERATING_YEAR, errors='coerce'), 'existing',
            pd.to_numeric(r.RETIREMENT_YEAR, errors='coerce'), f'EIA-860A {y}')
    # non-utility (860B); capacity in kW
    fb = glob.glob(os.path.join(RAW, 'eia860b', f'b{y}', '[Gg]enerator.xls'))[0]
    b = pd.read_excel(fb)
    for _, r in b.iterrows():
        stt = str(r.GENSTATUS).strip().upper()
        if stt not in ('OP', 'SB', 'OS', 'OA', 'OR', 'SC', 'TS'): continue
        sd = pd.to_datetime(r.GENSTDATE, errors='coerce')
        add(y, int(r.FACLCD), norm_gen(r.GENCD), r.PRIMOVER, pd.to_numeric(r.NMPLATERTG, errors='coerce')/1000.0,
            r.UNITTYPE1, sd.year if pd.notna(sd) else np.nan, 'existing', np.nan, f'EIA-860B {y}')
    print('read', y, len(recs))

h = pd.DataFrame(recs)
h['open_year'] = h['open_year'].where(h['open_year'] > 1800)
# 860B energy source column holds unit type codes; fuel for non-utility units comes from the plant's
# other records when possible. Collapse to unit level.
hist_units = []
for (p, gid), grp in h.groupby(['plant_id', 'gen_id']):
    if (p, gid) in keys: continue
    ex = grp[grp.status == 'existing']; re_ = grp[grp.status == 'retired']
    last = grp.sort_values('obs_year').iloc[-1]
    if len(ex):
        lastseen = ex.obs_year.max()
        ry = re_.retire_year_rep.dropna().min() if len(re_) else np.nan
        if pd.isna(ry): ry = lastseen + 1
        cap = ex.sort_values('obs_year').cap_mw.dropna().iloc[-1] if ex.cap_mw.notna().any() else np.nan
        row = ex.sort_values('obs_year').iloc[-1]
    else:
        ry = re_.retire_year_rep.dropna().min() if re_.retire_year_rep.notna().any() else np.nan
        cap = re_.cap_mw.max(); row = last
    oy = grp.open_year.dropna().min() if grp.open_year.notna().any() else np.nan
    hist_units.append(dict(plant_id=p, gen_id=gid, prime_mover=row.prime_mover, energy_source=row.energy_source,
                           cap_mw=cap, open_year=oy, retire_year=ry, status_class='retired',
                           status='RE (inferred)' if len(ex) else 'RE (860A 1990s report)', source=row.source + ' backfill'))
hu = pd.DataFrame(hist_units)
hu = hu[hu.cap_mw > 0]
hu['open_year'] = hu['open_year'].where(hu['open_year'] <= 2001)
print('candidate historical units:', len(hu), 'GW', hu.cap_mw.sum() / 1000)
# --- de-duplicate against modern files. 1997-2000 utility divestitures moved many units to new
# plant codes, so a unit 'disappearing' from the 1990s files may simply continue under a new code.
# A candidate is dropped if a modern unit (2025 or 2013-2024 vintages) in the same state has the
# same opening year (+/-1) and nameplate within 15%. Units carrying an explicit 'RE' report in the
# 1990s files are kept regardless (they were physically retired).
hu['state'] = hu.plant_id.map(lambda p: None)  # filled after plant table below
_plant_state = {}
for f, pc, sc in [('a1990/PLANTY90.xls', 'Plant Code', 'Plant State'), ('a1997/PLANTY97.xls', 'PLNTCODE', 'PLANTSTATE'),
                  ('a2000/Plant2000.xls', 'PLANT_CODE', 'STATE')]:
    d = pd.read_excel(os.path.join(RAW, 'eia860a', f))
    d = d[pd.to_numeric(d[pc], errors='coerce').notna()]
    _plant_state.update(dict(zip(d[pc].astype(int), d[sc])))
for y in (1998, 1999, 2000):
    fs = glob.glob(os.path.join(RAW, 'eia860b', f'b{y}', 'nuppfac.xls'))
    if fs:
        d = pd.read_excel(fs[0]); up = {c.upper(): c for c in d.columns}
        pc = next((up[k] for k in ('FACLCD',) if k in up), None); sc = next((up[k] for k in ('FACLSTATE', 'STATE', 'ST') if k in up), None)
        if pc and sc:
            d = d[pd.to_numeric(d[pc], errors='coerce').notna()]
            _plant_state.update(dict(zip(d[pc].astype(int), d[sc])))
hu['state'] = hu.plant_id.map(_plant_state)
mod = g[g.status_class.isin(['operable', 'retired'])][['state', 'open_year', 'cap_mw', 'energy_source', 'prime_mover']].dropna(subset=['state', 'open_year', 'cap_mw'])
mod_by = {k: v for k, v in mod.groupby('state')}
def is_dup(r):
    if r.status == 'RE (860A 1990s report)': return False
    m = mod_by.get(r.state)
    if m is None or pd.isna(r.open_year): return False
    hit = m[(abs(m.open_year - r.open_year) <= 1) & (abs(m.cap_mw - r.cap_mw) <= 0.15 * max(r.cap_mw, 1))]
    return len(hit) > 0
hu['dup_of_modern'] = [is_dup(r) for r in hu.itertuples()]
# 860B rows: capacity matched but fuel unknown -> borrow fuel from matched modern unit is not attempted;
# instead 860B candidates without a match and without an opening year are dropped (unverifiable).
hu['drop_unverifiable'] = hu.source.str.contains('860B', na=False) & hu.open_year.isna()
print('dropped as continuing under new plant code:', hu.dup_of_modern.sum(), 'GW', hu.loc[hu.dup_of_modern, 'cap_mw'].sum() / 1000)
print('dropped as unverifiable 860B:', (hu.drop_unverifiable & ~hu.dup_of_modern).sum())
hu.to_csv(os.path.join(OUT, 'backfill_candidates_audit.csv'), index=False)
hu = hu[~hu.dup_of_modern & ~hu.drop_unverifiable].drop(columns=['dup_of_modern', 'drop_unverifiable'])
print('backfilled historical units kept:', len(hu), 'GW', hu.cap_mw.sum() / 1000)
g = pd.concat([g, hu], ignore_index=True)

# ---------- 3. coordinates ----------
coords = []
pf = {2025: os.path.join(RAW, 'eia860_2025', '2___Plant_Y2025.xlsx')}
for y in [2024, 2022, 2019, 2016, 2013]:
    fs = glob.glob(os.path.join(RAW, 'eia860_hist', f'e{y}', '2___Plant*'))
    if fs: pf[y] = fs[0]
for y, f in pf.items():
    d = pd.read_excel(f, skiprows=1)
    d = d[pd.to_numeric(d['Plant Code'], errors='coerce').notna()]
    coords.append(pd.DataFrame({'plant_id': d['Plant Code'].astype(int), 'lat': pd.to_numeric(d['Latitude'], errors='coerce'),
                                'lon': pd.to_numeric(d['Longitude'], errors='coerce'), 'p_state': d['State'],
                                'p_county': d['County'], 'p_name': d['Plant Name'], 'cvint': y}))
C = pd.concat(coords).dropna(subset=['lat', 'lon']).sort_values('cvint', ascending=False).drop_duplicates('plant_id')
# historical plant county/state for plants never in a modern plant file
hp = []
for y, f, cols in [(1990, 'a1990/PLANTY90.xls', ('Plant Code', 'County Name', 'Plant State', 'Plant Name')),
                   (1997, 'a1997/PLANTY97.xls', ('PLNTCODE', 'COUNTYNAME', 'PLANTSTATE', 'PLNTNAME')),
                   (2000, 'a2000/Plant2000.xls', ('PLANT_CODE', 'COUNTY_NAME', 'STATE', 'PLANT_CODE.1'))]:
    d = pd.read_excel(os.path.join(RAW, 'eia860a', f))
    d = d[pd.to_numeric(d[cols[0]], errors='coerce').notna()]
    hp.append(pd.DataFrame({'plant_id': d[cols[0]].astype(int), 'h_county': d[cols[1]], 'h_state': d[cols[2]], 'h_name': d[cols[3]]}))
for y in (1998, 1999, 2000):
    fs = glob.glob(os.path.join(RAW, 'eia860b', f'b{y}', 'nuppfac.xls'))
    if fs:
        d = pd.read_excel(fs[0]); cl = {c.upper(): c for c in d.columns}
        pc = next((cl[k] for k in ('FACLCD', 'FACILITYCODE', 'PLANTCODE') if k in cl), None)
        cn = next((cl[k] for k in ('CNTYNAME', 'COUNTY', 'COUNTYNAME', 'FACLCNTY') if k in cl), None)
        stc = next((cl[k] for k in ('FACLSTATE', 'STATE', 'ST') if k in cl), None)
        nm = next((cl[k] for k in ('FACLNAME', 'FACILITYNAME', 'NAME') if k in cl), None)
        if pc and cn and stc:
            hp.append(pd.DataFrame({'plant_id': pd.to_numeric(d[pc], errors='coerce'), 'h_county': d[cn], 'h_state': d[stc],
                                    'h_name': d[nm] if nm else None}).dropna(subset=['plant_id']).astype({'plant_id': int}))
HP = pd.concat(hp).drop_duplicates('plant_id', keep='last')

g = g.merge(C, on='plant_id', how='left').merge(HP, on='plant_id', how='left')
g['coord_source'] = np.where(g.lat.notna(), 'EIA plant file', None)
g['state'] = g['state'].fillna(g.p_state).fillna(g.h_state)
g['county'] = g['county'].fillna(g.p_county).fillna(g.h_county)
g['plant_name'] = g['plant_name'].fillna(g.p_name).fillna(g.h_name)

cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
ab = {'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC','Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY','Puerto Rico':'PR'}
cen['st'] = cen.STNAME.map(ab)
def ckey(s): return re.sub(r'[^A-Z]', '', str(s).upper().replace('SAINT', 'ST').replace('COUNTY', '').replace('PARISH', '').replace('CITY', ''))
cen['k'] = cen.st + '|' + cen.COUNAME.map(ckey)
cmap = cen.drop_duplicates('k').set_index('k')[['LATITUDE', 'LONGITUDE']]
miss = g.lat.isna()
k = g.loc[miss, 'state'].astype(str) + '|' + g.loc[miss, 'county'].map(ckey)
g.loc[miss, 'lat'] = k.map(cmap.LATITUDE).values; g.loc[miss, 'lon'] = k.map(cmap.LONGITUDE).values
g.loc[miss & g.lat.notna(), 'coord_source'] = 'county pop-weighted centroid (2020)'
print('coordinate sources:\n', g.groupby('coord_source', dropna=False).cap_mw.agg(['count', 'sum']))

g['fuel'] = [fuel_class(e, p, t) for e, p, t in zip(g.energy_source, g.prime_mover, g.technology.fillna(''))]
# 860B unit-type codes are not fuel codes: refine with prime mover only (steam -> other unknown)
g['open_year'] = pd.to_numeric(g.open_year, errors='coerce')
g['retire_year'] = pd.to_numeric(g.retire_year, errors='coerce')
g['backfilled'] = g.source.astype(str).str.contains('backfill', na=False)
# Retired units with no retirement year (1990 'RE' records with year 0): retired by the year of the report at the
# latest. Use that year (upper bound) and flag it, so they never count as operating after it.
g['retire_year_imputed'] = (g.status_class == 'retired') & g.retire_year.isna()
first_obs = g.source.astype(str).str.extract(r'(\d{4})')[0].astype(float)
g.loc[g.retire_year_imputed, 'retire_year'] = first_obs[g.retire_year_imputed].clip(upper=2025)
print('retired units with imputed (upper-bound) retirement year:', int(g.retire_year_imputed.sum()), 'GW', g.loc[g.retire_year_imputed, 'cap_mw'].sum() / 1000)
g = g.drop(columns=[c for c in ['p_state', 'p_county', 'p_name', 'h_county', 'h_state', 'h_name', 'cvint'] if c in g])
g = g[~g.state.isin(['PR'])]
g['gen_id_raw'] = g['gen_id_raw'].fillna(g['gen_id'])   # 1990s backfill units: IDs as normalised
for c in ['gen_id', 'gen_id_raw', 'plant_name', 'state', 'county', 'technology', 'prime_mover', 'energy_source', 'status', 'source', 'coord_source']:
    g[c] = g[c].astype(str)
g.to_parquet(os.path.join(OUT, 'generators.parquet'), index=False)
g.to_csv(os.path.join(OUT, 'generators.csv'), index=False)
print(g.groupby(['status_class', 'fuel']).cap_mw.sum().div(1000).round(1).unstack(0))
print('rows', len(g), 'missing coords', g.lat.isna().sum(), 'cap GW missing coords', g.loc[g.lat.isna(), 'cap_mw'].sum() / 1000)
