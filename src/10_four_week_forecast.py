import numpy as np
import pandas as pd
from pathlib import Path
from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / 'reports'
R.mkdir(exist_ok=True)
d = pd.read_parquet(ROOT / 'data/cleaned/orders_economics.parquet')
s = pd.read_parquet(ROOT / 'data/cleaned/store_night_economics.parquet')
d = d[d.hour_band.eq('Night')].copy()
s['launch_week'] = ((pd.to_datetime(s.order_date)-pd.Timestamp('2026-09-28')).dt.days//7)+1

def predict(y, model, h=1):
    y=np.asarray(y,dtype=float)
    if model=='Naive': return float(y[-1])
    if model=='Moving average': return float(y[-3:].mean())
    return max(0.,float(np.polyval(np.polyfit(np.arange(len(y)),y,1),len(y)-1+h)))

forecasts=[]; scores=[]; history=[]
for city, g in d.groupby('city'):
    w=g.groupby('launch_week').agg(orders=('order_id','size'),gross_gmv=('gmv','sum'),variable_cm=('cm_before_store_cost','sum')).reindex(range(1,9),fill_value=0)
    w['fixed_cost']=s[s.city.eq(city)].groupby('launch_week').fixed_store_cost.sum().reindex(w.index,fill_value=0)
    w['contribution_margin']=w.variable_cm-w.fixed_cost
    assert w.orders.sum()==len(g)
    for week,row in w.iterrows(): history.append({'city':city,'launch_week':week,**row.to_dict()})
    y=w.orders.to_numpy(); errors={}
    for model in ['Naive','Moving average','Linear trend']:
        e=np.array([y[i]-predict(y[:i],model) for i in range(4,8)])
        errors[model]=e
        scores.append({'city':city,'model':model,'mae':abs(e).mean(),'rmse':np.sqrt(np.mean(e**2)),'backtest_weeks':4})
    best=min(errors,key=lambda m:abs(errors[m]).mean())
    # Small-sample heuristic, not a calibrated coverage guarantee.
    scale=np.sqrt(np.mean(errors[best]**2))
    aov=w.gross_gmv.sum()/w.orders.sum(); unit_cm=w.variable_cm.sum()/w.orders.sum(); fixed=w.fixed_cost.mean()
    for h in range(1,5):
        n=round(predict(y,best,h)); width=t.ppf(.975,3)*scale*np.sqrt(h)
        lo=max(0,int(np.floor(n-width))); hi=int(np.ceil(n+width))
        forecasts.append(dict(city=city,launch_week=8+h,week_start=(pd.Timestamp('2026-09-28')+pd.Timedelta(weeks=7+h)).date(),model=best,forecast_orders=n,orders_lower_95=lo,orders_upper_95=hi,forecast_gross_gmv=n*aov,forecast_contribution_margin=n*unit_cm-fixed,fixed_cost=fixed,assumed_aov=aov,assumed_variable_cm_per_order=unit_cm))
f=pd.DataFrame(forecasts); b=pd.DataFrame(scores); hist=pd.DataFrame(history)
for name,frame in [('forecast_city_weekly',f),('forecast_backtesting',b),('forecast_historical',hist)]: frame.to_csv(R/(name+'.csv'),index=False)
cols=['forecast_orders','forecast_gross_gmv','forecast_contribution_margin','fixed_cost']
summary=f.groupby(['launch_week','week_start'],as_index=False)[cols].sum(); summary.to_csv(R/'forecast_weekly_summary.csv',index=False)
(R/'forecast_methodology.md').write_text('''# Four-week forecast\n\nForecast origin: end of launch week 8 (22 November 2026). City-level models selected by lowest MAE over four expanding-window one-week-ahead backtests (weeks 5–8). Models: last observation, trailing three-week mean, linear trend. Multi-week naive and moving-average forecasts hold the final level constant. Financial projections use observed eight-week city-level AOV and variable contribution per order, plus mean weekly fixed store costs from the full store-night ledger. Pricing, mix, costs and store coverage are assumed unchanged. Gross GMV is before refunds; contribution uses the official cost definition.\n\nApproximate nominal 95% order prediction ranges use the four backtest residuals' RMSE, a t multiplier with three degrees of freedom and square-root horizon scaling. These are heuristic uncertainty ranges, not validated 95% coverage; model selection and limited history make them especially uncertain. No aggregate interval is claimed because city forecast errors may be correlated. No actual post-week-8 data used. Forecast is conditional on continuing the historical operating model, not the proposed policy change.\n''',encoding='utf-8')
print('BACKTESTING\n',b.round(2).to_string(index=False)); print('\nCITY FORECAST\n',f.round(2).to_string(index=False)); print('\nWEEKLY TOTAL\n',summary.round(2).to_string(index=False)); print('\nFive forecast reports saved. Existing analysis unchanged.')
