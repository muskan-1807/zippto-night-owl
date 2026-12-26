import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from components import *
from data_loader import load_experiment, load_weekly_panel, load_report
from scipy import stats


def chart(fig, key):
    st.plotly_chart(style_chart(fig), use_container_width=True, key=key)


def cards(items):
    for col, (label, value, caption, color) in zip(st.columns(len(items)), items):
        with col:
            kpi_card(label, value, caption, color)


def demand(d):
    hero('Demand Intelligence', 'When the city wakes.', 'Explore demand density and delivery reliability in the selected scope.')
    if d.empty:
        st.warning('No matching orders.'); return
    days = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
    hours = sorted(d.hour.unique())
    heat = pd.crosstab(d.weekday, d.hour).reindex(index=days, columns=hours, fill_value=0)
    section('Demand heatmap', 'Delivered orders by weekday and IST hour')
    chart(go.Figure(go.Heatmap(z=heat.values, x=[f'{h:02d}:00' for h in hours], y=days, colorscale=[[0,'#121B2B'],[1,ACCENT]], hovertemplate='%{y} %{x}<br>Orders: %{z}<extra></extra>')), 'd_heat')
    h = d.groupby('hour').agg(orders=('order_id','size'), on_time=('on_time','mean'), actual=('delivered_minutes','mean'), promised=('promised_minutes','mean')).reset_index()
    h['on_time'] *= 100
    a,b=st.columns(2)
    with a:
        section('Hourly demand'); chart(px.bar(h,x='hour',y='orders',labels={'hour':'IST hour'}), 'd_hour')
    with b:
        section('On-time performance'); chart(px.line(h,x='hour',y='on_time',markers=True,labels={'on_time':'On-time (%)','hour':'IST hour'}), 'd_ontime')
    section('Delivery time vs promise')
    chart(px.line(h,x='hour',y=['actual','promised'],markers=True,labels={'value':'Minutes','hour':'IST hour','variable':'Metric'}), 'd_minutes')
    st.dataframe(h.round(2),hide_index=True,use_container_width=True)


def experiment(cities, weeks):
    hero('Experiment Lab','Does free delivery work?', 'Randomized customer-level evidence, including customers with zero orders.')
    st.caption('Both assignment groups and night hours are always included for valid comparison. City refers to customer home city; selected weeks apply to weekly trends. Full-period outcomes below use all eight weeks and all cities.')
    e=load_experiment()
    if not cities or not weeks:
        st.warning('Select a city and week.'); return
    metrics=load_report('experiment_group_metrics.csv')
    tests=load_report('experiment_outcome_tests.csv')
    cards([('Order frequency lift',f"{tests.loc[tests.metric.eq('Night orders per assigned user'),'relative_lift_pct'].iloc[0]:.2f}%",'Full experiment',ACCENT),('Conversion effect',f"{tests.loc[tests.metric.eq('Night conversion rate'),'absolute_difference'].iloc[0]:+.2f} pp",'Not statistically significant',TEXT),('Variable CM / user',format_inr(tests.loc[tests.metric.eq('Night variable CM per assigned user'),'absolute_difference'].iloc[0]),'Treatment minus control',NEGATIVE)])
    section('Weekly treatment effect','Orders per assigned customer; 95% pointwise Welch confidence intervals')
    p=load_weekly_panel().copy()
    # Attach assignment attributes from the validated customer table, regardless of panel schema.
    p=p.drop(columns=['city','experiment_group'],errors='ignore').merge(e[['customer_id','city','experiment_group']],on='customer_id',validate='many_to_one')
    p=p[p.city.isin(cities)&p.launch_week.isin(weeks)]
    rows=[]
    for w,g in p.groupby('launch_week'):
        a=g.loc[g.experiment_group.eq('control'),'night_orders'].astype(float)
        b=g.loc[g.experiment_group.eq('free_delivery'),'night_orders'].astype(float)
        if min(len(a),len(b))<2: continue
        diff=b.mean()-a.mean(); va=a.var()/len(a); vb=b.var()/len(b); se=np.sqrt(va+vb)
        df=(va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1)) if se else np.inf
        half=stats.t.ppf(.975,df)*se if se else 0
        rows.append(dict(week=w,control=a.mean(),free_delivery=b.mean(),effect=diff,half=half))
    r=pd.DataFrame(rows)
    if not r.empty:
        fig=go.Figure(go.Scatter(x=r.week,y=r.effect,error_y=dict(type='data',array=r.half),mode='lines+markers',marker_color=ACCENT)); fig.add_hline(y=0,line_dash='dash'); fig.update_layout(xaxis_title='Launch week',yaxis_title='Additional orders / assigned user'); chart(fig,'e_effect')
        chart(px.line(r,x='week',y=['control','free_delivery'],markers=True,color_discrete_map=GROUP_COLORS,labels={'value':'Orders / assigned user'}),'e_groups')
    section('Full experiment outcome evidence')
    st.dataframe(metrics.round(4),hide_index=True,use_container_width=True)
    st.dataframe(tests.round(6),hide_index=True,use_container_width=True)
    with st.expander('Randomization, bootstrap and multiplicity checks'):
        for name in ['randomization_tests.csv','baseline_balance.csv','experiment_bootstrap_results.csv','experiment_adjusted_pvalues.csv']:
            st.caption(name); st.dataframe(load_report(name),hide_index=True,use_container_width=True)
    insight_card('Novelty effect — full experiment','Early-to-late treatment effect declined approximately 88%. Week 8 showed no statistically significant frequency advantage. This does not establish post-promotion retention.',NEGATIVE)
    st.caption('Allocated fixed costs are descriptive; variable contribution is the more relevant incremental subsidy measure. Subgroup weekly intervals are exploratory and not multiplicity adjusted.')


def customers(d, orders, cities, weeks, groups):
    hero('Customer Intelligence','Beyond the first basket.', 'Repeat behaviour and customer value within selected orders.')
    if d.empty: st.warning('No matching orders.'); return
    c=d.groupby('customer_id').agg(orders=('order_id','size'),gmv=('gmv','sum'),cm=('contribution_margin','sum')).reset_index()
    cards([('Active customers',f'{len(c):,}','At least one selected order',ACCENT),('Repeat rate',format_pct(c.orders.ge(2).mean()*100),'2+ selected orders',TEXT),('Orders / active user',f'{c.orders.mean():.2f}','Conditional on ordering',TEXT)])
    c['frequency']=pd.cut(c.orders,[0,1,2,4,9,np.inf],labels=['1','2','3–4','5–9','10+'])
    f=c.groupby('frequency',observed=False).size().reset_index(name='customers')
    chart(px.bar(f,x='frequency',y='customers',labels={'frequency':'Orders per customer'}),'c_freq')
    section('Daytime spillover','Descriptive comparison, not a causal estimate; both hour bands included for this section.')
    scope=orders[orders.city.isin(cities)&orders.launch_week.isin(weeks)&orders.experiment_group.isin(groups)]
    base=load_experiment(); base=base[base.city.isin(cities)&base.experiment_group.isin(groups)][['customer_id','experiment_group']].copy()
    counts=scope.groupby(['customer_id','hour_band']).size().unstack(fill_value=0).reindex(columns=['Day','Night'],fill_value=0)
    base=base.merge(counts,left_on='customer_id',right_index=True,how='left').fillna({'Day':0,'Night':0})
    base['night_segment']=np.where(base.Night.gt(0),'Night users','No selected night orders')
    spill=base.groupby(['experiment_group','night_segment']).agg(customers=('customer_id','size'),day_orders_per_user=('Day','mean')).reset_index()
    st.dataframe(spill.round(3),hide_index=True,use_container_width=True)
    st.caption('Spillover uses assigned home-city customers and orders in selected order cities. Conditioning on night usage introduces selection bias.')


def simulator(orders,cities,weeks):
    hero('Strategy Simulator','Design a profitable night.', 'Explore independent pricing, volume and fixed-cost scenarios.')
    st.caption('Night only, both groups; city and week filters apply. Assumes constant goods margin and variable cost per order. Not a forecast or causal pricing model.')
    d=orders[orders.city.isin(cities)&orders.launch_week.isin(weeks)&orders.hour_band.eq('Night')]
    if d.empty: st.warning('No matching night orders.'); return
    n=len(d); fixed=d.allocated_store_cost.sum(); actual=d.contribution_margin.sum(); fee0=d.delivery_fee.mean(); goods=(d.net_revenue-d.delivery_fee).mean(); var=d.variable_cost.mean()
    fee=st.slider('Average delivery fee (₹)',0.,40.,float(round(fee0,2)),.01)
    growth=st.slider('Order volume change (%)',-50,150,0)
    cut=st.slider('Fixed cost reduction (%)',0,80,0)
    projected=n*(1+growth/100); fixed_new=fixed*(1-cut/100); unit=goods+fee-var; cm=projected*unit-fixed_new
    cards([('Scenario contribution',format_inr(cm,True),'Selected period',margin_color(cm)),('Scenario orders',f'{projected:,.0f}','Assumed volume',ACCENT),('Change vs actual',format_inr(cm-actual,True),'Contribution difference',margin_color(cm-actual))])
    st.write(f'Break-even volume: {fixed_new/unit:,.0f} orders' if unit>0 else 'No finite break-even volume at this variable contribution.')
    x=np.arange(-50,151,5); y=np.arange(0,81,5); z=(n*(1+x[None,:]/100)*unit-fixed*(1-y[:,None]/100))/100000
    chart(go.Figure(go.Heatmap(x=x,y=y,z=z,colorscale='RdYlGn',zmid=0,colorbar=dict(title='CM ₹ lakh'))).update_layout(xaxis_title='Volume change (%)',yaxis_title='Fixed cost reduction (%)'),'s_heat')
    st.caption('Baseline fee rounded to two decimals for the slider; small baseline reconciliation differences may occur. Cost reductions are hypothetical and may affect service quality.')


def explorer(d):
    
   
    hero(
        'Data Explorer',
        'From insight to evidence.',
        'Explore and export aggregated business metrics.'
    )

    st.caption(
        'Global filters apply. Individual customer and '
        'order identifiers are not exposed.'
    )

    if d.empty:
        st.warning('No matching records.')
        return

    dimensions = [
        'city',
        'hour_band',
        'launch_week',
        'experiment_group'
    ]

    selected = st.multiselect(
        'Group data by',
        dimensions,
        default=['city', 'hour_band']
    )

    if not selected:
        st.info('Select at least one grouping dimension.')
        return

    summary = d.groupby(selected).agg(
        delivered_orders=('order_id', 'size'),
        unique_customers=('customer_id', 'nunique'),
        gross_gmv=('gmv', 'sum'),
        net_gmv=('net_gmv', 'sum'),
        refunds=('refund_amount', 'sum'),
        total_cm=('contribution_margin', 'sum'),
        on_time_pct=('on_time', 'mean')
    ).reset_index()

    summary['aov'] = (
        summary['gross_gmv'] /
        summary['delivered_orders']
    )

    summary['cm_per_order'] = (
        summary['total_cm'] /
        summary['delivered_orders']
    )

    summary['on_time_pct'] *= 100

    # Suppress small customer groups
    summary = summary[
        summary['unique_customers'] >= 10
    ].copy()

    summary = summary.round(2)

    st.caption(
        'Groups with fewer than 10 unique customers '
        'are excluded for privacy.'
    )

    st.dataframe(
        summary,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        'Download aggregated data',
        summary.to_csv(index=False),
        'zippto_aggregated.csv',
        'text/csv'
    )

    with st.expander('Data quality audit'):
        st.dataframe(
            load_report('data_quality_audit.csv'),
            hide_index=True,
            use_container_width=True
        )