from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

OUT = Path('reports')
OUT.mkdir(exist_ok=True)
d = pd.read_parquet('data/cleaned/experiment_customer_level.parquet')
assert d.customer_id.is_unique and len(d) == 42000
cols = ['pre_orders','pre_gmv','post_day_orders','post_day_gmv','night_orders']
assert d[cols].notna().all().all()
# Verify pre-launch orders are all daytime before using pre-period aggregates.
o = pd.read_parquet('data/cleaned/orders_cleaned.parquet')
pre = o.loc[~o.since_launch]
assert pre.hour_band.eq('Day').all(), 'Pre-launch night orders exist; recompute baseline.'
assert pre.shape[0] == d.pre_orders.sum()
assert np.isclose(pre.gmv.sum(), d.pre_gmv.sum())
d['segment'] = np.where(d.night_orders.gt(0), 'Night users', 'Non-night users')
d['order_change'] = d.post_day_orders - d.pre_orders
d['gmv_change'] = d.post_day_gmv - d.pre_gmv
rows=[]
for name,g in d.groupby('segment'):
    r={'segment':name,'customers':len(g)}
    for metric,a,b in [('orders','pre_orders','post_day_orders'),('gmv','pre_gmv','post_day_gmv')]:
        x,y=g[a].mean(),g[b].mean()
        r.update({f'pre_{metric}_per_user':x,f'post_{metric}_per_user':y,f'{metric}_change':y-x,f'{metric}_change_pct':100*(y-x)/x if x else np.nan})
    rows.append(r)
segments=pd.DataFrame(rows)

def compare(a,b,label):
    # Welch inference: treatment minus control (or descriptive segment difference).
    a,b=np.asarray(a,dtype=float),np.asarray(b,dtype=float)
    va,vb=a.var(ddof=1)/len(a),b.var(ddof=1)/len(b)
    se=np.sqrt(va+vb); diff=a.mean()-b.mean()
    df=(va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1))
    q=stats.t.ppf(.975,df)
    return dict(metric=label,comparison_mean=a.mean(),reference_mean=b.mean(),difference=diff,ci_lower_95=diff-q*se,ci_upper_95=diff+q*se,p_value=stats.ttest_ind(a,b,equal_var=False).pvalue)
assert set(d.experiment_group)=={'free_delivery','control'}
t=d[d.experiment_group.eq('free_delivery')]; c=d[d.experiment_group.eq('control')]
results=pd.DataFrame([compare(t[k],c[k],label) for k,label in [('post_day_orders','Post-launch daytime orders per assigned user'),('post_day_gmv','Post-launch daytime gross GMV per assigned user'),('order_change','Pre/post change in daytime orders per assigned user'),('gmv_change','Pre/post change in daytime gross GMV per assigned user')]])
# Holm adjustment across the four related experiment comparisons.
p=results.p_value.to_numpy(); idx=np.argsort(p); adj=np.empty(len(p)); adj[idx]=np.minimum(1,np.maximum.accumulate(p[idx]*(len(p)-np.arange(len(p)))))
results['holm_p_value']=adj
results['significant_after_holm']=adj<.05
segments.to_csv(OUT/'daytime_spillover_segments.csv',index=False)
results.to_csv(OUT/'daytime_spillover_experiment.csv',index=False)
notes='''# Daytime spillover analysis\n\nBoth periods span eight weeks. All assigned customers, including zero-order customers, are included. GMV is gross before refunds. Night-user status is defined using post-launch behavior, so segment differences are descriptive and subject to selection bias. Randomized comparisons estimate the intention-to-treat effect of the fee-waiver assignment, not the causal effect of launching night service or of actually using it. Welch confidence intervals are pointwise 95%; Holm adjustment covers the four experiment comparisons. No post-waiver observations are available to establish lasting habit.\n'''
(OUT/'daytime_spillover_notes.md').write_text(notes,encoding='utf-8')
print('SEGMENT COMPARISON\n',segments.round(4).to_string(index=False))
print('\nRANDOMIZED COMPARISON (free delivery minus control)\n',results.round(6).to_string(index=False))
print('\nThree spillover reports saved. Existing files unchanged.')
