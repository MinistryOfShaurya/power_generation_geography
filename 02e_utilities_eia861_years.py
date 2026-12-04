"""02e_utilities_eia861_years.py -- county residential price, bill and utility type in 2000, 2005, 2010, 2015, 2020 and 2023 (EIA-861).

The same method as 02d, applied to six annual files. The service-territory table lists the counties each utility serves
in each state; the sales table gives its residential revenue, sales and customers there and its ownership. A utility's
residential customers in a state are spread over the counties it serves in proportion to county population in that year,
and each county gets a customer-weighted residential price (cents per kWh), annual use per customer (MWh), annual bill
per customer ($, price x use) and the shares of customers with a cooperative, a public and an investor-owned utility.
Where a utility reports delivery revenue only for some sales (retail choice), those sales are also charged the state's
average energy-only price of retail suppliers in that year. The 1990 file has no county table and is not used. Values are in dollars of each year.
Input: data_raw/eia861/f861*.zip (https://www.eia.gov/electricity/data/eia861/). Output: data_processed/county_utilities_by_year.csv"""
import os, sys, re, zipfile, io, unicodedata, warnings
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
warnings.filterwarnings('ignore')
Z = lambda f: zipfile.ZipFile(os.path.join(RAW, 'eia861', f))
X = lambda z, n, **k: pd.read_excel(io.BytesIO(z.read(n)), **k)
COLS = ['util', 'state', 'own', 'part', 'rev', 'mwh', 'cust']

def sales(y):
    """Residential revenue ($000), sales (MWh) and customers by utility, state and part (A bundled, B energy only, C delivery only, D other)."""
    if y == 2000:
        z = Z('f86100.zip'); own = X(z, 'FILE1.XLS').rename(columns=lambda c: c.strip()); own = own.drop_duplicates('Utility Code').set_index('Utility Code').Ownership.astype(str).str.strip()
        out = []
        for n, part in [('FILE2.xls', 'A'), ('FILE3.xls', 'B'), ('FILE3D.xls', 'C')]:
            d = X(z, n); d = d.rename(columns={'UTILCODE': 'util', 'STATE': 'state', 'RESREV': 'rev', 'RESSALES': 'mwh', 'RESCONS_': 'cust', 'RESCONS': 'cust'}); d['part'] = part
            d['own'] = d.util.map(own); out.append(d[COLS])
        return pd.concat(out)
    if y == 2005:
        d = X(Z('f86105.zip'), '2005/file2.xls')
        d = d.rename(columns={'UTILITY_ID': 'util', 'State': 'state', 'Owner Type': 'own', 'Schedule 4 Part': 'part', 'Res Revenue (000)': 'rev', 'Res Sales (MWh)': 'mwh', 'Res Consumers (n)': 'cust'})
        return d[COLS]
    z, n = {2010: ('f86110.zip', 'file2_2010.xls'), 2015: ('f8612015.zip', 'Sales_Ult_Cust_2015.xlsx'), 2020: ('f8612020.zip', 'Sales_Ult_Cust_2020.xlsx'),
            2023: ('f8612023.zip', 'Sales_Ult_Cust_2023.xlsx')}[y]
    d = X(Z(z), n, skiprows=2)
    d = d.rename(columns={'Utility Number': 'util', 'State': 'state', 'Ownership': 'own', 'Part': 'part', 'Thousand Dollars': 'rev', 'Thousands Dollars': 'rev', 'Megawatthours': 'mwh', 'Count': 'cust'})
    return d[COLS]

def territory(y):
    z, n = {2000: ('f86100.zip', 'FILE5.xls'), 2005: ('f86105.zip', '2005/file4.xls'), 2010: ('f86110.zip', 'file4_2010.xls'), 2015: ('f8612015.zip', 'Service_Territory_2015.xlsx'),
            2020: ('f8612020.zip', 'Service_Territory_2020.xlsx'), 2023: ('f8612023.zip', 'Service_Territory_2023.xlsx')}[y]
    d = X(Z(z), n).rename(columns={'UTILCODE': 'util', 'UTILITY_ID': 'util', 'Utility Number': 'util', 'STATE': 'state', 'State': 'state', 'COUNTY': 'county', 'County': 'county'})
    d['util'] = pd.to_numeric(d.util, errors='coerce'); return d[d.util.notna() & d.state.notna() & d.county.notna()][['util', 'state', 'county']]

def norm(n):
    n = unicodedata.normalize('NFKD', str(n)).encode('ascii', 'ignore').decode().lower().replace('&', 'and'); n = re.sub(r"\b(county|parish|borough|census area|municipality|city and borough)\b", '', n)
    n = re.sub(r"\bst\.? ", 'saint ', n); n = re.sub(r"\bste\.? ", 'sainte ', n)
    return re.sub(r'[^a-z]', '', n)
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str}); cen['fips'] = cen.STATEFP + cen.COUNTYFP
D = pd.read_parquet(os.path.join(PROC, 'county_demand_1960_2024.parquet'), columns=['fips', 'st', 'year', 'pop'])
cen = cen.merge(D.drop_duplicates('fips')[['fips', 'st']], on='fips'); cen['key'] = cen.st + '|' + cen.COUNAME.map(norm)
key = cen.drop_duplicates('key').set_index('key').fips
citykey = cen[cen.COUNAME.str.endswith(' city')].assign(k=lambda d: d.st + '|' + d.COUNAME.str[:-5].map(norm) + 'city').set_index('k').fips
KIND = lambda o: 'coop' if 'coop' in str(o) else ('iou' if ('investor' in str(o) or 'private' in str(o)) else 'public')     # municipal, political subdivision, state, federal

out = []
for y in [2000, 2005, 2010, 2015, 2020, 2023]:
    S = sales(y).copy(); S['state'] = S.state.astype(str).str.strip(); S['part'] = S.part.astype(str).str.strip(); S['own'] = S.own.astype(str).str.strip().str.lower()
    for c in ['util', 'rev', 'mwh', 'cust']: S[c] = pd.to_numeric(S[c], errors='coerce')
    S = S[S.util.notna() & (S.state.str.len() == 2)]
    eo = S[S.part == 'B'].groupby('state')[['rev', 'mwh']].sum(); eo = (eo.rev / eo.mwh).replace([np.inf, -np.inf], np.nan).rename('energy_only')
    S['mwh_c'] = np.where(S.part == 'C', S.mwh, 0.0)
    U = S[S.part.isin(['A', 'C', 'D'])].groupby(['util', 'state']).agg(rev=('rev', 'sum'), mwh=('mwh', 'sum'), cust=('cust', 'sum'), own=('own', 'first'), mwh_c=('mwh_c', 'sum')).reset_index()
    U = U[(U.mwh > 0) & (U.cust > 0) & (U.rev > 0)]
    U['price'] = 100 * (U.rev + U.mwh_c * U.state.map(eo).fillna(0)) / U.mwh; U['use'] = U.mwh / U.cust      # delivered energy priced at the state's energy-only average
    print(y, "US sales-weighted residential price, c/kWh:", round(float(np.average(U.price, weights=U.mwh)), 2))
    U = U[(U.price > 1) & (U.price < 80) & (U.use > 1) & (U.use < 60)]; U['kind'] = U.own.map(KIND)
    T = territory(y); T['state'] = T.state.astype(str).str.strip(); T['key'] = (T.state + '|' + T.county.map(norm)).replace({'SD|shannon': 'SD|oglalalakota'})
    T['fips'] = T.key.map(key).fillna(T.key.map(citykey)).fillna((T.state + '|' + T.county.map(norm).str.replace('city$', '', regex=True)).map(key))
    m48 = ~T.state.isin(['AK', 'HI']); matched = T.fips[m48].notna().mean()
    T = T[T.fips.notna()].drop_duplicates(['util', 'state', 'fips']).merge(U, on=['util', 'state'])
    T['pop'] = T.fips.map(D[D.year == y].set_index('fips')['pop']).fillna(0); T['w'] = T.cust * T['pop'] / T.groupby(['util', 'state'])['pop'].transform('sum')
    T = T[T.w > 0]
    C = T.groupby('fips').apply(lambda d: pd.Series({'customers_est': d.w.sum(), 'coop_share': d.w[d.kind == 'coop'].sum() / d.w.sum(), 'public_share': d.w[d.kind == 'public'].sum() / d.w.sum(),
                                                     'iou_share': d.w[d.kind == 'iou'].sum() / d.w.sum(), 'res_price_cents_kwh': np.average(d.price, weights=d.w),
                                                     'res_mwh_per_customer': np.average(d.use, weights=d.w), 'res_bill_usd': np.average(10 * d.price * d.use, weights=d.w),
                                                     'utilities': len(d)}), include_groups=False).reset_index()
    C.insert(0, 'year', y); out.append(C)
    print(f"{y}: territory rows matched {matched:.3f} | counties {len(C)} | customers placed {C.customers_est.sum() / 1e6:.1f} of {U.cust.sum() / 1e6:.1f} million | "
          f"mean price {np.average(C.res_price_cents_kwh, weights=C.customers_est):.2f} c/kWh | mean bill ${np.average(C.res_bill_usd, weights=C.customers_est):,.0f} | "
          f"coop {100 * np.average(C.coop_share, weights=C.customers_est):.1f}%")
A = pd.concat(out); A.to_csv(os.path.join(PROC, 'county_utilities_by_year.csv'), index=False)
old = pd.read_csv(os.path.join(PROC, 'county_utilities_2020.csv'), dtype={'fips': str}).merge(A[A.year == 2020], on='fips', suffixes=('_02d', ''))
print('2020 against 02d: price correlation', round(old.res_price_cents_kwh_02d.corr(old.res_price_cents_kwh), 4), '| counties', len(old))
