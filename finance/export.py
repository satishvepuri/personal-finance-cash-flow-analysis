import json
from finance.analytics import ROOT,read_demo,summarize

def export(root=ROOT):
    t,b=read_demo(root); f,m=summarize(t,b)
    (root/'reports').mkdir(exist_ok=True)
    t.to_csv(root/'reports/clean_transactions.csv',index=False)
    for name,frame in [('category_cash_flow',f),('monthly_cash_flow',m)]:
        out=frame.copy()
        for col in list(out.columns):
            if col.endswith('_cents'):out[col[:-6]]=out.pop(col)/100
        out.to_csv(root/f'reports/{name}.csv',index=False,float_format='%.8f')
    income=int(m.income_cents.sum());expenses=int(m.expense_cents.sum());budget=int(m.budget_cents.sum())
    result={'dataset':'synthetic','transactions':len(t),'expense_transactions':int(t.kind.eq('expense').sum()),'excluded_transfers':int(t.kind.eq('transfer').sum()),'months':len(m),'budget_allocations':len(b),'income':income/100,'expenses':expenses/100,'net_cash_flow':(income-expenses)/100,'budget':budget/100,'budget_variance':(budget-expenses)/100,'savings_ratio':(income-expenses)/income if income else None}
    (root/'reports/summary.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
if __name__=='__main__':print(json.dumps(export(),indent=2))
