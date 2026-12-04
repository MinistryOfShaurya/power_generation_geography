"""02d_utilities_eia861.py -- who sells electricity in each county, and at what residential price (EIA-861, 2020).

The service-territory table of EIA-861 lists the counties each utility serves in each state; the sales table gives its
residential revenue, sales and customers in the state and its ownership (investor-owned, cooperative, municipal, ...).
A utility's residential customers in a state are spread over the counties it serves there in proportion to county
households, and each county then gets: the share of its customers with a cooperative, a municipal or public utility
and an investor-owned utility, and a customer-weighted residential price (revenue / sales, cents per kWh).
In states with retail choice a delivery utility reports delivery revenue only; the state's average energy-only price of
retail suppliers is added to it. Used by 05c as controls for utility type and price.
Input: data_raw/eia861/f8612020.zip (https://www.eia.gov/electricity/data/eia861/). Output: data_processed/county_utilities_2020.csv"""
import os, sys, re, zipfile, io, unicodedata
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

z = zipfile.ZipFile(os.path.join(RAW, 'eia861', 'f8612020.zip'))
T = pd.read_excel(io.BytesIO(z.read('Service_Territory_2020.xlsx')))
S = pd.read_excel(io.BytesIO(z.read('Sales_Ult_Cust_2020.xlsx')), skiprows=2)
S = S.rename(columns={'Thousand Dollars': 'rev', 'Megawatthours': 'mwh', 'Count': 'cust'})[['Utility Number', 'Part', 'State', 'Ownership', 'rev', 'mwh', 'cust']]
for c in ['Utility Number', 'rev', 'mwh', 'cust']: S[c] = pd.to_numeric(S[c], errors='coerce')
S = S[S['Utility Number'].notna() & S.State.notna()]
# energy-only price of retail suppliers by state (Part B), added to delivery-only utilities (Part C)
eo = S[S.Part == 'B'].groupby('State')[['rev', 'mwh']].sum(); eo = (eo.rev / eo.mwh).rename('energy_only')
U = S[S.Part.isin(['A', 'C', 'D'])].groupby(['Utility Number', 'State']).agg(rev=('rev', 'sum'), mwh=('mwh', 'sum'), cust=('cust', 'sum'), own=('Ownership', 'first'),
                                                                               delivery=('Part', lambda p: (p == 'C').any())).reset_index()
U = U[(U.mwh > 0) & (U.cust > 0)]
U['price'] = 100 * (U.rev / U.mwh + np.where(U.delivery & (U.rev / U.mwh < 0.08), U.State.map(eo).fillna(0), 0.0))      # cents per kWh
U['kind'] = U.own.map({'Cooperative': 'coop', 'Investor Owned': 'iou'}).fillna('public')     # municipal, political subdivision, state, federal

def norm(n):
    n = unicodedata.normalize('NFKD', str(n)).encode('ascii', 'ignore').decode().lower().replace('&', 'and'); n = re.sub(r"\b(county|parish|borough|census area|municipality|city and borough)\b", '', n)
    n = re.sub(r"\bst\.? ", 'saint ', n); n = re.sub(r"\bste\.? ", 'sainte ', n)
    return re.sub(r'[^a-z]', '', n)
cen = pd.read_csv(os.path.join(RAW, 'census', 'CenPop2020_Mean_CO.txt'), encoding='utf-8-sig', dtype={'STATEFP': str, 'COUNTYFP': str})
cen['fips'] = cen.STATEFP + cen.COUNTYFP
st = pd.read_parquet(os.path.join(PROC, 'county_demand_1960_2024.parquet'), columns=['fips', 'st']).drop_duplicates('fips')
cen = cen.merge(st, on='fips'); cen['key'] = cen.st + '|' + cen.COUNAME.map(norm)
# independent cities share a name with a county in a few states: the county keeps the plain name, the city is matched with 'city'
key = cen.drop_duplicates('key').set_index('key').fips
citykey = cen[cen.COUNAME.str.endswith(' city')].assign(k=lambda d: d.st + '|' + d.COUNAME.str[:-5].map(norm) + 'city').set_index('k').fips
T['key'] = (T.State + '|' + T.County.map(norm)).replace({'SD|shannon': 'SD|oglalalakota'})     # Shannon County SD was renamed in 2015
T['fips'] = T.key.map(key).fillna(T.key.map(citykey)).fillna((T.State + '|' + T.County.map(norm).str.replace('city$', '', regex=True)).map(key))
print(f'service-territory rows matched to a county: {T.fips.notna().mean():.3f} ({T.fips.isna().sum()} unmatched of {len(T)}; states outside the 48 included)')
print(T[T.fips.isna() & ~T.State.isin(['AK', 'HI'])].groupby('State').County.unique().head(12).to_string()[:1200])
hh = pd.read_csv(os.path.join(PROC, 'county_lead_2022.csv'), dtype={'fips': str}).set_index('fips').households if os.path.exists(os.path.join(PROC, 'county_lead_2022.csv')) else None
T = T[T.fips.notna()].drop_duplicates(['Utility Number', 'State', 'fips']).merge(U, on=['Utility Number', 'State'])
pop = cen.set_index('fips').POPULATION
T['hh'] = T.fips.map(pop).fillna(0)                              # county size; 2020 population stands in for households
T['w'] = T.cust * T.hh / T.groupby(['Utility Number', 'State']).hh.transform('sum')
C = T.groupby('fips').apply(lambda d: pd.Series({'customers_est': d.w.sum(), 'coop_share': d.w[d.kind == 'coop'].sum() / d.w.sum(), 'public_share': d.w[d.kind == 'public'].sum() / d.w.sum(),
                                                 'iou_share': d.w[d.kind == 'iou'].sum() / d.w.sum(), 'res_price_cents_kwh': np.average(d.price, weights=d.w), 'utilities': len(d)}), include_groups=False).reset_index()
C.to_csv(os.path.join(PROC, 'county_utilities_2020.csv'), index=False)
print(len(C), 'counties'); print(C.describe().round(3).to_string())
print('customers placed:', round(C.customers_est.sum() / 1e6, 1), 'million of', round(U.cust.sum() / 1e6, 1))
