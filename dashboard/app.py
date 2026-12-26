from pathlib import Path
import pandas as pd, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
@st.cache_data
def load():
    d=pd.read_parquet(Path(__file__).parent/'orders.parquet')
    d['week']=d.ist.dt.to_period('W').dt.start_time.dt.date
    d['band']=pd.cut(d.ist.dt.hour,[-1,3,11,17,21,23],labels=['00-04','06-12','12-18','18-22','22-24']).astype(str)
    return d
d=load(); st.title('Zippto Night Owl')
def pick(label,col):
    opts=sorted(d[col].unique()); return st.sidebar.multiselect(label,opts,default=opts)
mask=d.city.isin(pick('City','city'))&d.band.isin(pick('Hour band','band'))&d.grp.isin(pick('Experiment group','grp'))&d.week.isin(pick('Week (starting)','week'))
f=d[mask]
if f.empty: st.warning('No orders match these filters.'); st.stop()
rep=(f.groupby('customer_id').size()>=2).mean()
vals=[('Orders',f'{len(f):,}'),('GMV',f'₹{f.gmv.sum()/1e7:.2f} cr'),('AOV',f'₹{f.gmv.mean():.0f}'),('Margin/order',f'₹{f.cm.mean():.1f}'),('Repeat rate',f'{rep:.1%}'),('On-time',f'{f.on_time.mean():.1%}')]
for col,(a,b) in zip(st.columns(6),vals): col.metric(a,b)
st.caption('Delivered, cleaned orders in IST. Repeat rate = customers with 2+ orders within the current filters. Store cost applies to night orders since 28 Sep 2026.')
def agg(by): return f.groupby(by).agg(orders=('gmv','size'),gmv=('gmv','sum'),aov=('gmv','mean'),margin_per_order=('cm','mean'),on_time=('on_time','mean')).round(2)
metric=st.selectbox('Weekly trend',['orders','gmv','aov','margin_per_order','on_time'])
st.line_chart(f.groupby(['week','grp']).agg(orders=('gmv','size'),gmv=('gmv','sum'),aov=('gmv','mean'),margin_per_order=('cm','mean'),on_time=('on_time','mean'))[metric].unstack())
st.subheader('Drill-down: city → store → orders')
st.dataframe(agg('city'))
city=st.selectbox('City to open',sorted(f.city.unique()))
g=f[f.city==city]; st.dataframe(agg('store_id').loc[sorted(g.store_id.unique())])
store=st.selectbox('Store to open',sorted(g.store_id.unique()))
st.dataframe(g[g.store_id==store].sort_values('ist',ascending=False).head(500))
st.subheader('Night break-even (what-if)')
a,b,c=st.columns(3)
fee=a.slider('Night delivery fee ₹',0,50,25); rider=b.slider('Night rider cost ₹',30,80,58); store_cost=c.slider('Store cost per night ₹',1000,4000,2300,100)
n=d[(d.band=='00-04')&(d.ist>='2026-09-28')]
contrib=0.22*(n.gmv-n.discount).mean()+fee-rider-7
if contrib>0: st.metric('Orders per store-night needed to break even',f'{store_cost/contrib:.1f}')
else: st.error('Each order loses money before store cost.')
st.caption('Uses observed night AOV and discount. It does not model how demand reacts to the fee.')
