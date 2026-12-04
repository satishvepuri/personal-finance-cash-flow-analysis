import json, sqlite3
import pandas as pd
import pytest
from finance.analytics import ROOT,cents,categorize,clean_transactions,clean_budgets,read_demo,summarize
from finance.database import load,reconcile
from finance.powerbi import MEASURES

@pytest.mark.parametrize('description,kind,expected',[('Monthly rent','expense','Housing'),('Coffee shop','expense','Dining'),('Payroll','income','Income'),('Internal savings transfer','transfer','Transfer'),('Unknown vendor','expense','Other'),('Electric bill','expense','Utilities')])
def test_category(description,kind,expected):assert categorize(description,kind)==expected

@pytest.mark.parametrize('value',['-1','1.001','NaN','Infinity','abc'])
def test_invalid_money(value):
    with pytest.raises(ValueError):cents(value)

def test_cents_exact():assert cents('10.29')==1029

def test_duplicates():
    raw=pd.read_csv(ROOT/'data/transactions.csv',dtype=str).iloc[:1];assert len(clean_transactions(pd.concat([raw,raw])))==1
    changed=raw.copy();changed['amount']='3.00'
    with pytest.raises(ValueError,match='conflicting'):clean_transactions(pd.concat([raw,changed]))

def test_bad_budget():
    raw=pd.DataFrame([['2025-01','Housing','100'],['2025-01','Housing','200']],columns=['month','category','budget'])
    with pytest.raises(ValueError,match='duplicate'):clean_budgets(raw)

def test_transfers_and_totals():
    t,b=read_demo();f,m=summarize(t,b)
    assert len(m)==12 and len(t)==472 and len(b)==108
    assert m.income_cents.sum()==t.loc[t.kind=='income','amount_cents'].sum()
    assert m.expense_cents.sum()==t.loc[t.kind=='expense','amount_cents'].sum()
    assert 'Transfer' not in set(f.category)
    assert (m.net_cents==m.income_cents-m.expense_cents).all()
    assert (m.variance_cents==m.budget_cents-m.expense_cents).all()

def test_zero_income_and_unbudgeted():
    t=clean_transactions(pd.DataFrame([['1','2025-01-01','Coffee shop','expense','20.00']],columns=['transaction_id','date','description','kind','amount']))
    b=clean_budgets(pd.DataFrame([['2025-01','Housing','100']],columns=['month','category','budget']))
    f,m=summarize(t,b);assert len(f)==2;assert m.iloc[0].variance_cents==8000;assert pd.isna(m.iloc[0].savings_ratio)

def test_sql_reconciliation_and_reload():
    t,b=read_demo();conn=sqlite3.connect(':memory:');load(conn,t,b,postgres=False);reconcile(conn,t,b);load(conn,t,b,postgres=False);reconcile(conn,t,b);conn.close()

def test_summary_and_csv():
    t,b=read_demo();_,m=summarize(t,b);s=json.loads((ROOT/'reports/summary.json').read_text());assert s['net_cash_flow']==m.net_cents.sum()/100
    report=pd.read_csv(ROOT/'reports/monthly_cash_flow.csv');assert len(report)==12;assert abs(report.income.sum()-s['income'])<.001

def test_powerbi_refs_and_data():
    p=ROOT/'powerbi';model=json.loads((p/'PersonalFinance.SemanticModel/model.bim').read_text());table=model['model']['tables'][0];names={x['name'] for x in table['columns']+table['measures']};assert set(MEASURES)<=names
    files=list((p/'PersonalFinance.Report/definition/pages').glob('*/visuals/*/visual.json'));assert len(files)==9
    for file in files:
        v=json.loads(file.read_text());assert file.parent.name==v['name'];pos=v['position'];assert pos['x']+pos['width']<=1440 and pos['y']+pos['height']<=900
        for role in v['visual']['query']['queryState'].values():
            for proj in role['projections']:
                field=next(iter(proj['field'].values()));assert field['Property'] in names;assert field['Expression']['SourceRef']['Entity']==table['name']
    t,b=read_demo();f,_=summarize(t,b);expression='\n'.join(table['partitions'][0]['source']['expression']);assert sum(line.startswith('    {"') for line in expression.splitlines())==len(f)
