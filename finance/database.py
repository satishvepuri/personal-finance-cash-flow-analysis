"""Load the demo into a dedicated database; SQL views reconcile against pandas."""
import os
from finance.analytics import ROOT, read_demo, summarize
import pandas as pd

def load(conn,t,b,postgres=True):
    placeholder='%s' if postgres else '?'
    with (conn.transaction() if postgres else conn): # atomic writes
        cur=conn.cursor()
        for statement in (ROOT/'sql/schema.sql').read_text().split(';'):
            if statement.strip(): cur.execute(statement)
        cur.execute('DROP VIEW IF EXISTS monthly_cash_flow')
        cur.execute('DROP VIEW IF EXISTS category_cash_flow')
        for statement in (ROOT/'sql/views.sql').read_text().split(';'):
            if statement.strip():cur.execute(statement)
        # This loader replaces only the project's dedicated demo tables.
        cur.execute('DELETE FROM transactions');cur.execute('DELETE FROM budgets')
        for name,frame in [('transactions',t),('budgets',b)]:
            fields=','.join(frame.columns);params=','.join([placeholder]*len(frame.columns))
            cur.executemany(f'INSERT INTO {name} ({fields}) VALUES ({params})',list(frame.itertuples(index=False,name=None)))
        cur.close()

def reconcile(conn,t,b):
    f,m=summarize(t,b)
    cur=conn.cursor()
    for view,expected in [('category_cash_flow',f),('monthly_cash_flow',m)]:
        order='month,category' if view.startswith('category') else 'month'
        cur.execute(f'SELECT * FROM {view} ORDER BY {order}')
        actual=pd.DataFrame(cur.fetchall(),columns=[x[0] for x in cur.description])
        for c in actual.columns:
            if c.endswith('_cents') or c=='savings_ratio':actual[c]=pd.to_numeric(actual[c])
        pd.testing.assert_frame_equal(actual,expected,check_dtype=False,atol=1e-10)
    cur.close()

if __name__=='__main__':
    import psycopg
    dsn=os.environ.get('FINANCE_DSN')
    if not dsn: raise SystemExit('Set FINANCE_DSN to a dedicated demo PostgreSQL database first.')
    t,b=read_demo()
    with psycopg.connect(dsn) as conn:
        load(conn,t,b);reconcile(conn,t,b)
    print(f'PostgreSQL loaded and reconciled: {len(t)} transactions, {len(b)} budget rows.')
