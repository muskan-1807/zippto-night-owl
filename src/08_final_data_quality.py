from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw'
REPORT = ROOT / 'reports'
REPORT.mkdir(exist_ok=True)
r = pd.read_csv(RAW / 'orders.csv', low_memory=False)
c = pd.read_parquet(ROOT / 'data/cleaned/orders_cleaned.parquet')
d = r.drop_duplicates('order_id')
n = d.loc[~d.is_test].copy()
f = n.loc[n.status.eq('REFUNDED')].copy()
audit = []
def add(issue, affected, before, after, fix, unit='rows', status='Resolved'):
    audit.append(dict(issue=issue, rows_affected=int(affected), before=before, after=after, fix=fix, measurement=unit, status=status))
city_map = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
city = r.city.str.strip().str.lower().map(city_map)
add('Inconsistent city names', (r.city != city).sum(), r.city.nunique(), c.city.nunique(), 'Mapped aliases to canonical names', 'distinct city labels')
assert city.notna().all()
utc = r.created_at.str.endswith('Z', na=False)
expected = pd.Series(pd.NaT,index=r.index,dtype='datetime64[ns]')
expected.loc[utc] = pd.to_datetime(r.loc[utc,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
expected.loc[~utc] = pd.to_datetime(r.loc[~utc,'created_at'])
expected_by_id = pd.Series(expected.values,index=r.order_id).loc[lambda x: ~x.index.duplicated()]
assert pd.to_datetime(c.created_at_ist).eq(c.order_id.map(expected_by_id)).all()
add('Mixed UTC and IST timestamps',utc.sum(),utc.sum(),0,'Converted UTC to IST; verified retained timestamps','unconverted UTC rows')
exact = int(r.duplicated().sum()); total = len(r)-len(d)
add('Exact duplicate records',exact,exact,0,'Included in order-ID deduplication; not an additional removal')
add('Additional repeated order IDs',total-exact,total-exact,0,'Included in order-ID deduplication after accounting for exact duplicates')
add('Duplicate order records (total)',total,len(r),len(d),'Retained first record per order ID','dataset rows')
add('Test orders',d.is_test.sum(),int(r.is_test.sum()),int(c.is_test.sum()),f'{int(r.is_test.sum()-d.is_test.sum())} raw test rows already removed during deduplication; excluded remaining test orders','test rows')
refund_ids = f.order_id.str.replace(r'-R$','',regex=True)
assert f.order_id.str.endswith('-R').all() and f.gmv.lt(0).all()
refunds = (-f.gmv).groupby(refund_ids).sum()
unmatched = (~refund_ids.isin(c.order_id)).sum()
assert unmatched == 0
assert np.allclose(c.refund_amount,c.order_id.map(refunds).fillna(0),rtol=0,atol=0.005)
add('Separate negative refund rows',len(f),len(f),unmatched,'Linked refunds to original delivered orders','unreconciled refund records')
add('Cancelled orders',n.status.eq('CANCELLED').sum(),n.status.eq('CANCELLED').sum(),c.status.eq('CANCELLED').sum(),'Excluded cancelled transactions')
add('Refund transaction rows',len(f),len(f),c.status.eq('REFUNDED').sum(),'Removed separate rows after preserving refund amounts')
add('Non-delivered transaction rows (total)',len(n)-len(c),len(n),len(c),'Excluded cancelled and reconciled refund rows','dataset rows')
add('Missing promo codes',r.promo_code.isna().sum(),r.promo_code.isna().sum(),c.promo_code.isna().sum(),'Preserved missing values; no promo code imputation','missing values','Retained / documented')
missing = r.delivered_minutes.isna()
assert r.loc[missing,'status'].isin(['CANCELLED','REFUNDED']).all()
add('Missing delivery duration',missing.sum(),missing.sum(),c.delivered_minutes.isna().sum(),'Missing durations occur on cancelled/refunded rows; excluded from delivered analysis')
checks=[]
def check(name, failures):
    checks.append({'check':name,'failures':int(failures),'status':'PASS' if failures==0 else 'FAIL'})
check('Clean order ID uniqueness',c.order_id.duplicated().sum()); check('Clean order ID not null',c.order_id.isna().sum())
check('Only delivered orders',(~c.status.eq('DELIVERED')).sum()); check('No test orders',c.is_test.sum())
check('No missing required fields',c.drop(columns=['promo_code']).isna().sum().sum())
check('No negative gross GMV',c.gmv.lt(0).sum()); check('No negative net GMV',c.net_gmv.lt(0).sum())
check('Valid delivery duration',c.delivered_minutes.lt(0).sum()); check('Valid promised duration',c.promised_minutes.le(0).sum())
check('Net GMV identity',(~np.isclose(c.net_gmv,c.gmv-c.refund_amount,rtol=0,atol=.005)).sum())
check('Refund amount preserved',int(not np.isclose(c.refund_amount.sum(),-f.gmv.sum(),rtol=0,atol=.01)))
check('Row reconciliation',abs(len(r)-total-int(d.is_test.sum())-int(n.status.eq('CANCELLED').sum())-len(f)-len(c)))
check('Delivered order ID reconciliation',len(set(c.order_id)^set(n.loc[n.status.eq('DELIVERED'),'order_id'])))
for file,key in [('customers','customer_id'),('stores','store_id'),('riders','rider_id'),('experiment_assignment','customer_id')]:
    dim=pd.read_csv(RAW / (file+'.csv'))
    check(file+' duplicate keys',dim[key].duplicated().sum()); check(file+' missing values',dim.isna().sum().sum())
    check('Orders unmatched to '+file,(~c[key].isin(dim[key])).sum())
    if file=='customers': customers=dim
    if file=='experiment_assignment':
        check('Customers without assignment',(~customers.customer_id.isin(dim.customer_id)).sum())
        check('Assignments without customer',(~dim.customer_id.isin(customers.customer_id)).sum())
        check('Invalid experiment group',(~dim.experiment_group.isin(['control','free_delivery'])).sum())
a = pd.DataFrame(audit); q=pd.DataFrame(checks)
a.to_csv(REPORT/'data_quality_audit_detailed.csv',index=False)
q.to_csv(REPORT/'data_quality_validation.csv',index=False)
recon=pd.DataFrame([('Raw rows',len(r)),('Duplicates removed',-total),('Test rows removed',-int(d.is_test.sum())),('Cancelled rows removed',-int(n.status.eq('CANCELLED').sum())),('Refund rows removed',-len(f)),('Final delivered rows',len(c))],columns=['stage','rows'])
recon.to_csv(REPORT/'data_quality_reconciliation.csv',index=False)
print(a.to_string(index=False)); print('\nVALIDATION\n',q.to_string(index=False)); print('\nRECONCILIATION\n',recon.to_string(index=False))
print(f'Gross GMV: {c.gmv.sum():,.2f} | Refunds: {c.refund_amount.sum():,.2f} | Net GMV: {c.net_gmv.sum():,.2f}')
assert q.failures.eq(0).all(), 'Validation failures detected; inspect report.'
print('\nAll validation checks passed. Three new audit reports saved; existing files unchanged.')
