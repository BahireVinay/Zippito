"""Run from repo root: python analysis/build.py"""
import duckdb, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import stats
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
c=duckdb.connect()
for f in ('sql/01_clean.sql','sql/03_model.sql'): c.execute(open(f).read())
Q=lambda s:c.sql(s).df()
ans=[]
for block in open('sql/02_questions.sql').read().split('-- ')[1:]:
    title,sql=block.split('\n',1); df=Q(sql.strip().rstrip(';')); ans.append((title,sql.strip(),df))
def show(df): return '; '.join(', '.join(f'{k}={v}' for k,v in r.items()) for r in df.to_dict('records'))
open('analysis/answers.md','w').write('# Answer table\n\n'+''.join(f'## {t}\n**Answer:** {show(d)}\n\n```sql\n{s}\n```\n\n' for t,s,d in ans))
c.execute("COPY orders_clean TO 'data/orders_clean.csv.gz' (HEADER)")
c.execute("COPY (SELECT order_id,customer_id,store_id,city,ist,grp,gmv,discount,delivery_fee,refunded_gmv,cm,store_cost,(delivered_minutes<=promised_minutes) on_time FROM m) TO 'dashboard/orders.parquet' (FORMAT parquet, COMPRESSION zstd)")
m=Q('select * from m'); e=Q('select * from e'); P=m[m.since_launch].copy(); N=P[P.is_night].copy()
# M2
P['band']=pd.cut(P.ist.dt.hour,[-1,3,11,17,21,23],labels=['00-04','06-12','12-18','18-22','22-24'])
band=P.pivot_table(index='city',columns='band',values='cm',observed=True).round(1); band.to_csv('analysis/margin_city_hourband.csv')
# M4
A=e.experiment_group.value_counts(); T,C='free_delivery','control'
pre=m[~m.since_launch].groupby('customer_id').agg(pn=('gmv','size'),pg=('gmv','sum'))
u=e.set_index('customer_id').join(pre)
u['n']=N.groupby('customer_id').size(); u['g']=N.groupby('customer_id').gmv.sum()
u['dn']=P[~P.is_night].groupby('customer_id').size(); u['cm']=P.groupby('customer_id').apply(lambda z:(z.cm+z.store_cost).sum(),include_groups=False)
N['pre_cm']=N.cm+N.store_cost; u['ncm']=N.groupby('customer_id').pre_cm.sum()
u=u.fillna({k:0 for k in ['pn','pg','n','g','dn','cm','ncm']}); u['conv']=(u.n>0)*1.0
t,k=u[u.experiment_group==T],u[u.experiment_group==C]
def row(name,a,b,va,vb):
    d=a-b; se=np.sqrt(va+vb); return [name,round(a,4),round(b,4),round(d,4),f'{d-1.96*se:.4f} to {d+1.96*se:.4f}',('<1e-15' if abs(d/se)>8 else f'{2*stats.norm.sf(abs(d/se)):.2g}').replace('<','&lt;')]
def mean(col,name): return row(name,t[col].mean(),k[col].mean(),t[col].var()/len(t),k[col].var()/len(k))
def ratio(col,name):
    r=[]
    for z in (t,k):
        R=z[col].sum()/z.n.sum(); r.append((R,(z[col]-R*z.n).var()/(len(z)*z.n.mean()**2)))
    return row(name,r[0][0],r[1][0],r[0][1],r[1][1])
H=['Measure','Free','Control','Diff','95% CI','p']
bal=[H,mean('pn','Pre-launch orders/user'),mean('pg','Pre-launch GMV/user')]
exp=[H,mean('conv','Night conversion'),mean('n','Night orders/user'),ratio('g','Night AOV (Rs)'),ratio('ncm','Night margin/order, pre-store'),mean('ncm','Night margin/user, pre-store'),mean('dn','Day orders/user'),mean('cm','All margin/user, pre-store')]
srm=stats.chisquare(A.values).pvalue
cityp=stats.chi2_contingency(pd.crosstab(Q("select * from 'data/raw/customers.csv'").set_index('customer_id').city,e.set_index('customer_id').experiment_group)).pvalue
N['wk']=(N.ist-pd.Timestamp('2026-09-28')).dt.days//7+1
w=N.groupby(['wk','grp']).size().unstack()/A
lo,hi=[],[]
for i in w.index:
    x=N[N.wk==i].groupby('customer_id').size(); a=x.reindex(t.index,fill_value=0); b=x.reindex(k.index,fill_value=0)
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b)); lo.append(100*(d-1.96*se)/b.mean()); hi.append(100*(d+1.96*se)/b.mean())
lift=100*(w[T]/w[C]-1)
plt.figure(figsize=(7,2.8)); plt.plot(w.index,lift,marker='o'); plt.fill_between(w.index,lo,hi,alpha=.2); plt.axhline(0,c='k',lw=.7); plt.title('Free-delivery lift in night orders by week (%)'); plt.tight_layout(); plt.savefig('report/novelty.png',dpi=150); plt.close()
# break-even and scenario
city=N.groupby('city').agg(orders=('cm','size'),margin=('cm','mean'),loss=('cm','sum'),pre=('pre_cm','mean'))
ctl=N[N.grp==C].groupby('city').agg(n=('pre_cm','size'),pre=('pre_cm','mean'))
be=[['City','Night margin/order','Orders/store-night','If all like control: orders/store-night','Break-even','Scenario margin/order']]
for i in city.index:
    vol=ctl.n[i]/(A[C]/A.sum())/224
    be.append([i,round(city.margin[i],1),round(city.orders[i]/224,1),round(vol,1),round(2300/ctl.pre[i],1),round(ctl.pre[i]-2300/vol,1)])
# forecast
wk=N.groupby(['wk','city']).size().unstack()
def fc(h,method,n):
    if method=='last week': return np.repeat(h.values[-1],n)
    if method=='mean of 4': return np.repeat(h.tail(4).mean(),n)
    s,i=np.polyfit(h.index,h.values,1); return s*np.arange(h.index[-1]+1,h.index[-1]+n+1)+i
err={x:np.mean([np.abs(fc(wk[z][:6],x,2)-wk[z][6:].values).mean()/wk[z][6:].mean() for z in wk]) for x in ['last week','mean of 4','linear trend']}
best=min(err,key=err.get)
F=pd.DataFrame({z:fc(wk[z],best,4) for z in wk},index=pd.Index(range(9,13),name='week')).round().astype(int); F.to_csv('analysis/forecast.csv')
loss=-N.cm.sum(); day=P[~P.is_night].cm.sum(); refund_s=(N.cm-.22*N.refunded_gmv).mean(); nref=(N.cm-N.refunded_gmv).mean()
S=getSampleStyleSheet(); 
def p(x,s='BodyText'): return Paragraph(x,S[s])
def tb(d): 
    x=Table([[Paragraph(str(v),S['BodyText']) for v in r] for r in d]); x.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP')])); return x
g=N.groupby('grp').cm.mean(); cm=P.groupby('is_night').cm.mean()
s=[p('CFO memo: Zippto Night Owl','Title'),p(f'<b>Decision:</b> end the free night-delivery waiver. Keep Bengaluru and Mumbai nights on a time-limited trial; pause Gurugram and Hyderabad nights unless a store consolidation plan can reach break-even volume.'),
p('Evidence','Heading2'),p(f'1. Night margin is Rs {cm[True]:.1f} per order against Rs {cm[False]:.1f} by day: a loss of Rs {loss/1e5:.2f} lakh in 8 weeks (day contribution was Rs {day/1e7:.2f} crore).'),
p(f'2. Free-delivery lift in night orders fell from {lift.iloc[0]:.0f}% in week 1 to {lift.iloc[-1]:.0f}% in week 8. Night margin per order: Rs {g[T]:.1f} free, Rs {g[C]:.1f} paid.'),
p('3. Volume is too low to cover store cost in the two smaller cities.'),tb(be),
p('Risks and limits','Heading2'),p('Ending the waiver alone does not make nights profitable overall. The scenario assumes everyone would order like the control group; removing an offer users already have may behave differently. Only 8 weeks of data. Both groups had night delivery, so the data cannot show what nights add compared with no night delivery. Store consolidation assumes demand moves, which is untested.'),
p('<b>Next 4 weeks:</b> stop the waiver, track night orders per store-night against break-even weekly, and design a pause test in comparable stores to measure total customer orders.'),PageBreak(),
p('Data quality (M1)','Title'),tb([['Issue','Rows','Fix'],['Duplicate order_id rows','3,702','Standardise city and time, then deduplicate'],['UTC timestamps (legacy_pos)','102,224','Add 5h30m'],['City spelling variants','13 spellings','Map to 4 cities'],['Test orders','917 raw / 900 unique','Exclude'],['Refund rows (negative)','10,128 raw / 10,005 unique','Join to parent order, attribute to parent time'],['Cancelled orders','8,793 raw','Exclude'],['Blank delivered_minutes','18,921','All cancelled or refunded rows; no fill']]),
p('Counts: 340,249 raw, 336,547 after deduplication, 316,981 delivered non-test orders. Dimension files needed no changes.'),
p('Unit economics (M2)','Heading1'),p('Margin = 22% x (GMV - discount) + delivery fee - rider cost by IST hour - Rs 7 packaging - Rs 2,300 per enabled store-night spread over its orders. Night is not margin-positive. No orders exist from 04:00 to 06:00.'),
tb([['City']+list(band.columns)]+[[i]+list(r) for i,r in zip(band.index,band.values)]),
p(f'Sensitivity (night margin per order): deducting 22% of refunds gives Rs {refund_s:.1f}; deducting full refunded GMV gives Rs {nref:.1f}; excluding store cost gives Rs {N.pre_cm.mean():.1f}.'),
p('12 questions (M3): queries in analysis/answers.md','Heading1'),tb([['Question','Answer']]+[[t,show(d)] for t,_,d in ans]),
p('Experiment (M4)','Heading1'),p(f'Sample-ratio test p={srm:.2f}; city balance p={cityp:.2f}. Pre-launch balance:'),tb(bal),Spacer(1,8),p('Effects over 8 weeks, per assigned user unless stated. Ratio measures use user-clustered delta-method errors. No multiple-testing correction.'),tb(exp),Image('report/novelty.png',width=450,height=180),p('The shaded band is an approximate 95% interval. The 8-week average overstates the later effect.'),
p('Bonus: day ordering and forecast','Heading1'),p('The day-orders row above compares randomised groups: it tests whether the waiver changed day ordering, not whether night delivery as a whole did.'),p(f'Method chosen on a 2-week holdout (6 training weeks): {best}. Mean percentage error: '+', '.join(f'{a} {b:.1%}' for a,b in err.items())+'. A short history, so treat it as rough; it does not model the waiver ending or holidays.'),tb([['Week']+list(F.columns)]+[[i]+list(r) for i,r in zip(F.index,F.values)]),
p('AI judgment (M7)','Heading1'),p('AI (Claude) profiled the data, wrote the SQL, analysis, dashboard and this report. Checks by AI: key answers computed in pandas and again in DuckDB SQL; row counts reconciled; refund links and time-zone conversion tested against paired records. These are not independent human checks.'),p('<b>Where AI was wrong:</b> [Add a real example you found while checking. Do not submit this line unfilled.]')]
SimpleDocTemplate('report/zippto_report.pdf',leftMargin=45,rightMargin=45,topMargin=40,bottomMargin=40).build(s)
print(show(ans[0][2])); [print(t,'|',show(d)) for t,_,d in ans[1:]]; print(be,err,F,lift.round(1).tolist(),refund_s,nref,sep='\n'); print(*exp,sep='\n')
