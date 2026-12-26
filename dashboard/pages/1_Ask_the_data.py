from pathlib import Path
import duckdb, streamlit as st
st.title('Ask the data')
try: key=st.secrets['ANTHROPIC_API_KEY']
except Exception: st.info('Add ANTHROPIC_API_KEY in the app secrets to enable this page.'); st.stop()
import anthropic
def run(sql):
    c=duckdb.connect()
    c.execute(f"CREATE TABLE orders AS SELECT * FROM '{Path(__file__).parents[1]/'orders.parquet'}'")
    c.execute('SET enable_external_access=false')
    s=c.extract_statements(sql)
    if len(s)!=1 or s[0].type!=duckdb.StatementType.SELECT: raise ValueError('Only one SELECT query is allowed.')
    return c.execute(sql).df().head(200)
SYSTEM="""Return only one DuckDB SELECT query, no markdown. Table orders (delivered, cleaned, 16 weeks):
order_id, customer_id, store_id, city (Bengaluru, Mumbai, Gurugram, Hyderabad), ist (timestamp, IST),
grp ('free_delivery' or 'control'), gmv, discount, delivery_fee, refunded_gmv, cm (margin per order after store cost),
store_cost, on_time (boolean). Night = hour(ist)<4. Since launch = ist>='2026-09-28'.
If the columns cannot answer the question, return SELECT 'Not available in this data' AS note."""
q=st.text_input('Question', placeholder='Night margin per order by city since launch')
if q:
    try:
        r=anthropic.Anthropic(api_key=key).messages.create(model='claude-haiku-5-5',max_tokens=2000,system=SYSTEM,messages=[{'role':'user','content':q}])
        sql=''.join(b.text for b in r.content if b.type=='text').replace('```sql','').replace('```','').strip().rstrip(';')
        st.code(sql,language='sql'); st.dataframe(run(sql))
        st.caption('AI-written query: read it before trusting the result.')
    except Exception as ex: st.error(f'Could not answer: {ex}')
