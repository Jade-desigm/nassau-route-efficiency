import streamlit as st, pandas as pd, plotly.express as px
st.set_page_config(page_title="Nassau Candy – Route Efficiency", layout="wide")
@st.cache_data
def load():
    d=pd.read_csv('orders_clean.csv',parse_dates=['Order Date','Est Ship Date']); return d
O=load()
st.title("Nassau Candy – Factory-to-Customer Shipping Route Efficiency")
st.caption("Lead time = Ship Date − Order Date after removing the fixed date shift found in the raw file (see paper). Route = Factory → Customer State / Region.")
with st.sidebar:
    st.header("Filters")
    dmin,dmax=O['Order Date'].min().date(),O['Order Date'].max().date()
    dr=st.date_input("Order date range",(dmin,dmax),min_value=dmin,max_value=dmax)
    regs=st.multiselect("Region",sorted(O['Region'].unique()),default=sorted(O['Region'].unique()))
    sts=st.multiselect("State / Province (empty = all)",sorted(O['State'].unique()))
    modes=st.multiselect("Ship mode",sorted(O['Ship Mode'].unique()),default=sorted(O['Ship Mode'].unique()))
    thr=st.slider("Delay threshold (days)",1,10,5,help="A shipment is delayed if its lead time is above this many days")
    minn=st.number_input("Minimum shipments per route",1,200,30)
D=O.copy()
if len(dr)==2: D=D[(D['Order Date'].dt.date>=dr[0])&(D['Order Date'].dt.date<=dr[1])]
D=D[D['Region'].isin(regs)&D['Ship Mode'].isin(modes)]
if sts: D=D[D['State'].isin(sts)]
if D.empty: st.warning("No shipments match these filters."); st.stop()
D=D.assign(Delayed=(D['Lead Time']>thr).astype(int))
mode_mean=O.groupby('Ship Mode')['Lead Time'].mean()
D['vs_mode']=D['Lead Time']-D['Ship Mode'].map(mode_mean)
def routes(keys):
    g=D.groupby(keys).agg(Shipments=('Lead Time','size'),Avg_Lead_Time=('Lead Time','mean'),Variability_SD=('Lead Time','std'),Delay_Pct=('Delayed','mean'),Gap_vs_Mode_Expectation=('vs_mode','mean'),Sales=('Sales','sum')).reset_index()
    g['Delay_Pct']*=100; g=g[g.Shipments>=minn].copy()
    if len(g)>1:
        lo,hi=g.Avg_Lead_Time.min(),g.Avg_Lead_Time.max(); g['Efficiency_Score']=100*(1-(g.Avg_Lead_Time-lo)/(hi-lo)) if hi>lo else 100.0
    else: g['Efficiency_Score']=100.0
    base=D['Delayed'].mean()*100
    g['Risk']=g['Delay_Pct'].apply(lambda x:'High' if x>=base*1.3 else ('Medium' if x>=base*1.0 else 'Low'))
    g['Action']=g['Risk'].map({'High':'Investigate carrier/mode; shift volume to faster ship mode','Medium':'Monitor weekly; review ship-mode mix','Low':'Keep as is; use as benchmark'})
    return g.round(2)
RS=routes(['Factory','State']); RR=routes(['Factory','Region'])
t1,t2,t3,t4=st.tabs(["Route Efficiency Overview","Geographic Shipping Map","Ship Mode Comparison","Route Drill-Down"])
with t1:
    c=st.columns(5)
    c[0].metric("Shipments",f"{len(D):,}"); c[1].metric("Average Lead Time",f"{D['Lead Time'].mean():.2f} days")
    c[2].metric("Delay Frequency",f"{D['Delayed'].mean()*100:.1f}%",f"{int(D['Delayed'].sum()):,} shipments > {thr} days")
    c[3].metric("Routes ranked",f"{len(RS)}",f"state routes with ≥ {minn} shipments")
    c[4].metric("Avg Route Efficiency Score",f"{RS['Efficiency_Score'].mean():.0f}/100" if len(RS) else "–")
    st.subheader("Average lead time by route (Factory → Region)")
    if len(RR): st.plotly_chart(px.bar(RR.assign(Route=RR.Factory+' → '+RR.Region),x='Route',y='Avg_Lead_Time',color='Factory',hover_data=['Shipments','Delay_Pct']),width='stretch')
    cols=['Factory','State','Shipments','Avg_Lead_Time','Variability_SD','Delay_Pct','Efficiency_Score','Risk']
    if len(RS):
        a,b=st.columns(2)
        a.subheader("Top 10 most efficient routes"); a.dataframe(RS.sort_values('Avg_Lead_Time').head(10)[cols],hide_index=True,width='stretch')
        b.subheader("Bottom 10 least efficient routes"); b.dataframe(RS.sort_values('Avg_Lead_Time',ascending=False).head(10)[cols],hide_index=True,width='stretch')
        st.subheader("Route risk classification (delay frequency vs. overall rate)")
        k=RS.groupby('Risk').agg(Routes=('Shipments','size'),Shipments=('Shipments','sum')).reset_index()
        k['Share of routes %']=(k.Routes/k.Routes.sum()*100).round(1); k['Action']=k.Risk.map({'High':'Investigate carrier/mode; shift volume to faster ship mode','Medium':'Monitor weekly; review ship-mode mix','Low':'Keep as is; use as benchmark'})
        st.dataframe(k,hide_index=True,width='stretch'); st.caption("High: delay frequency ≥ 1.3 × overall; Medium: at or above overall; Low: below overall.")
        st.subheader("Full route leaderboard"); st.dataframe(RS.sort_values('Efficiency_Score',ascending=False)[cols+['Action']],hide_index=True,width='stretch')
    else: st.info("No state route has enough shipments. Lower the minimum shipments in the sidebar.")
with t2:
    st.subheader("US shipping efficiency map")
    metric=st.radio("Colour by",["Average lead time (days)","Delay frequency (%)","Shipments"],horizontal=True)
    us=D[D['Country']=='United States'].groupby(['State','State Code']).agg(Shipments=('Lead Time','size'),Avg=('Lead Time','mean'),Delay=('Delayed','mean')).reset_index(); us['Delay']*=100
    col={'Average lead time (days)':'Avg','Delay frequency (%)':'Delay','Shipments':'Shipments'}[metric]
    fig=px.choropleth(us,locations='State Code',locationmode='USA-states',color=col,scope='usa',hover_name='State',hover_data={'State Code':False,'Shipments':True,'Avg':':.2f','Delay':':.1f'},color_continuous_scale='RdYlGn_r' if col!='Shipments' else 'Blues')
    st.plotly_chart(fig,width='stretch')
    st.subheader("Regional bottlenecks (high volume and high delay)")
    rg=D.groupby('Region').agg(Shipments=('Lead Time','size'),Avg_Lead_Time=('Lead Time','mean'),Delay_Pct=('Delayed','mean')).reset_index(); rg['Delay_Pct']*=100
    rg['Bottleneck']=((rg.Shipments>rg.Shipments.median())&(rg.Delay_Pct>D['Delayed'].mean()*100)).map({True:'Yes – high volume and above-average delays',False:'No'})
    st.dataframe(rg.round(2),hide_index=True,width='stretch')
    sb=us[us.Shipments>=minn].sort_values('Avg',ascending=False).head(10)
    st.subheader("10 slowest states (min shipments applied)"); st.dataframe(sb.round(2).rename(columns={'Avg':'Avg lead time','Delay':'Delay %'}),hide_index=True,width='stretch')
with t3:
    st.subheader("Lead time by ship mode")
    sm=D.groupby('Ship Mode').agg(Shipments=('Lead Time','size'),Avg_Lead_Time=('Lead Time','mean'),Max_Lead_Time=('Lead Time','max'),Delay_Pct=('Delayed','mean'),Avg_Profit_per_Order=('Gross Profit','mean'),Margin_Pct=('Gross Profit','sum')).reset_index()
    sm['Margin_Pct']=sm['Margin_Pct']/D.groupby('Ship Mode')['Sales'].sum().values*100; sm['Delay_Pct']*=100
    sm['Share_of_Shipments_%']=sm.Shipments/sm.Shipments.sum()*100
    st.dataframe(sm.round(2),hide_index=True,width='stretch')
    a,b=st.columns(2)
    a.plotly_chart(px.bar(sm,x='Ship Mode',y='Avg_Lead_Time',text_auto='.2f',title='Average lead time (days)'),width='stretch')
    b.plotly_chart(px.bar(sm,x='Ship Mode',y='Margin_Pct',text_auto='.1f',title='Gross margin % (cost–time trade-off)'),width='stretch')
    D['Group']=D['Ship Mode'].apply(lambda m:'Standard' if m=='Standard Class' else 'Expedited (First / Second / Same Day)')
    g=D.groupby('Group').agg(Shipments=('Lead Time','size'),Avg_Lead_Time=('Lead Time','mean'),Delay_Pct=('Delayed','mean'),Avg_Profit=('Gross Profit','mean')).reset_index(); g['Delay_Pct']*=100
    st.subheader("Standard vs expedited"); st.dataframe(g.round(2),hide_index=True,width='stretch')
    st.caption("Profit and margin are shown only as a descriptive cost–time view; the data has no separate shipping cost.")
with t4:
    st.subheader("State drill-down")
    avail=sorted(D['State'].unique()); st_sel=st.selectbox("State / Province",avail,index=avail.index('Texas') if 'Texas' in avail else 0)
    S=D[D['State']==st_sel]
    c=st.columns(4); c[0].metric("Shipments",f"{len(S):,}"); c[1].metric("Avg lead time",f"{S['Lead Time'].mean():.2f} days"); c[2].metric("Delay frequency",f"{S['Delayed'].mean()*100:.1f}%",f"{int(S['Delayed'].sum())} shipments"); c[3].metric("Longest lead time",f"{int(S['Lead Time'].max())} days")
    a,b=st.columns(2)
    fr=S.groupby('Factory').agg(Shipments=('Lead Time','size'),Avg_Lead_Time=('Lead Time','mean'),Delay_Pct=('Delayed','mean')).reset_index(); fr['Delay_Pct']*=100
    a.write("Routes into this state"); a.dataframe(fr.round(2),hide_index=True,width='stretch')
    b.plotly_chart(px.histogram(S,x='Lead Time',color='Ship Mode',nbins=12,title='Lead-time distribution'),width='stretch')
    st.subheader("Order-level shipment timeline (latest 30 orders)")
    T=S.sort_values('Order Date',ascending=False).head(30).copy(); T['Finish']=T['Est Ship Date']+pd.Timedelta(hours=8)
    st.plotly_chart(px.timeline(T,x_start='Order Date',x_end='Finish',y='Order ID',color='Ship Mode',hover_data=['Lead Time','Factory','Product']),width='stretch')
    st.dataframe(S.sort_values('Order Date',ascending=False)[['Order ID','Order Date','Est Ship Date','Ship Mode','Factory','City','Product','Lead Time','Delayed']].head(200),hide_index=True,width='stretch')
