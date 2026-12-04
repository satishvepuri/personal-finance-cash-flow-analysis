"""Recreate a fixed, fictional 12-month dataset. No bank data or PII."""
import random, csv
from pathlib import Path
from finance.analytics import CATEGORIES, ROOT

def generate(root=ROOT):
    rng=random.Random(42)
    rows=[]; budgets=[]
    plans=dict(zip(CATEGORIES,[1350,420,250,210,180,160,110,75,75]))
    merchants={'Housing':['Apartment rent'],'Groceries':['Grocery store','Neighborhood market'], 'Transport':['Fuel station','Transit pass','Parking garage'], 'Utilities':['Electric bill','Internet bill','Phone bill'], 'Dining':['Coffee shop','Restaurant','Pizza place'], 'Shopping':['Online shop','Clothing store'], 'Health':['Pharmacy','Clinic'], 'Entertainment':['Streaming subscription','Cinema'], 'Other':['Miscellaneous purchase']}
    count={'Housing':1,'Groceries':8,'Transport':6,'Utilities':3,'Dining':7,'Shopping':4,'Health':2,'Entertainment':3,'Other':2}
    def add(month,day,description,kind,amount):
        rows.append([f'T{len(rows)+1:05d}',f'{month}-{day:02d}',description,kind,f'{amount/100:.2f}'])
    for i in range(1,13):
        month=f'2025-{i:02d}'
        add(month,1,'Payroll deposit','income',220000)
        add(month,15,'Payroll deposit','income',220000)
        if i%3==0: add(month,21,'Freelance income','income',rng.randint(15000,40000))
        add(month,18,'Internal savings transfer','transfer',30000)
        for cat,plan in plans.items():
            budgets.append([month,cat,f'{plan:.2f}'])
            n=count[cat]
            total=plan*100 if cat=='Housing' else round(plan*100*rng.uniform(.65,1.35))
            weights=[rng.randint(1,8) for _ in range(n)]
            parts=[total*w//sum(weights) for w in weights];parts[-1]+=total-sum(parts)
            for j,amount in enumerate(parts): add(month,1 if cat=='Housing' else rng.randint(2,28),rng.choice(merchants[cat]),'expense',amount)
    (root/'data').mkdir(exist_ok=True)
    for file,header,records in [('transactions.csv',['transaction_id','date','description','kind','amount'],rows),('budgets.csv',['month','category','budget'],budgets)]:
        with (root/'data'/file).open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(header);w.writerows(records)
if __name__=='__main__':generate()
