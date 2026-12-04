from pathlib import Path
from decimal import Decimal, InvalidOperation
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ('Housing','Groceries','Transport','Utilities','Dining','Shopping','Health','Entertainment','Other')
RULES = {'housing': ('rent','mortgage'), 'groceries': ('grocery','market','supermarket'),
         'transport': ('fuel','gas station','transit','parking','rideshare'),
         'utilities': ('electric','internet','water bill','phone bill'),
         'dining': ('restaurant','coffee','pizza','cafe'),
         'shopping': ('retail','clothing','online shop'), 'health': ('pharmacy','clinic','dentist'),
         'entertainment': ('cinema','streaming','concert')}

def cents(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount != amount.quantize(Decimal('.01')) or amount < 0 or amount > 100000000:
            raise ValueError('amount must be nonnegative, finite, at most two decimal places')
        return int(amount * 100)
    except (InvalidOperation, TypeError) as e:
        raise ValueError('invalid amount') from e

def categorize(description, kind):
    if kind == 'income': return 'Income'
    if kind == 'transfer': return 'Transfer'
    desc = description.casefold()
    for cat, keywords in RULES.items():
        if any(k in desc for k in keywords): return cat.title()
    return 'Other'

def clean_transactions(raw):
    required = ['transaction_id','date','description','kind','amount']
    if not set(required).issubset(raw.columns): raise ValueError('missing transaction fields')
    t = raw[required].copy()
    if t.isna().any().any(): raise ValueError('missing transaction value')
    for col in ['transaction_id','description','kind']:
        t[col] = t[col].astype(str).str.strip()
        if t[col].eq('').any(): raise ValueError(f'empty {col}')
    t['kind'] = t.kind.str.lower()
    if not t.kind.isin(['income','expense','transfer']).all(): raise ValueError('invalid transaction kind')
    t['date'] = pd.to_datetime(t.date, format='%Y-%m-%d', errors='raise').dt.strftime('%Y-%m-%d')
    t['amount_cents'] = t.amount.map(cents)
    if t.amount_cents.le(0).any(): raise ValueError('transaction amounts must be positive')
    t = t.drop(columns='amount').drop_duplicates()
    if t.transaction_id.duplicated().any(): raise ValueError('conflicting transaction ID')
    t['month'] = t.date.str[:7]
    t['category'] = [categorize(d,k) for d,k in zip(t.description,t.kind)]
    return t[['transaction_id','date','month','description','kind','category','amount_cents']].sort_values(['date','transaction_id']).reset_index(drop=True)

def clean_budgets(raw):
    b = raw[['month','category','budget']].copy()
    if b.isna().any().any(): raise ValueError('missing budget value')
    b['month'] = b.month.astype(str)
    if not b.month.str.fullmatch(r'\d{4}-(0[1-9]|1[0-2])').all(): raise ValueError('invalid budget month')
    if not b.category.isin(CATEGORIES).all(): raise ValueError('invalid budget category')
    if b.duplicated(['month','category']).any(): raise ValueError('duplicate budget allocation')
    b['budget_cents'] = b.budget.map(cents)
    return b.drop(columns='budget').sort_values(['month','category']).reset_index(drop=True)

def summarize(t,b):
    # Month/category grid includes budget-only and unbudgeted actuals; transfers are excluded.
    actual = t[t.kind != 'transfer'].pivot_table(index=['month','category'],columns='kind',values='amount_cents',aggfunc='sum',fill_value=0)
    actual = actual.reindex(columns=['income','expense'],fill_value=0).reset_index().rename(columns={'income':'income_cents','expense':'expense_cents'})
    f = b.merge(actual,how='outer',on=['month','category']).fillna(0)
    money = ['income_cents','expense_cents','budget_cents']
    f[money] = f[money].astype('int64')
    f['variance_cents'] = f.budget_cents-f.expense_cents
    f['net_cents'] = f.income_cents-f.expense_cents
    f = f[['month','category',*money,'variance_cents','net_cents']].sort_values(['month','category']).reset_index(drop=True)
    m = f.groupby('month',as_index=False)[money+['variance_cents','net_cents']].sum()
    m['savings_ratio'] = m.net_cents.div(m.income_cents.where(m.income_cents.ne(0)))
    return f,m

def read_demo(root=ROOT):
    return (clean_transactions(pd.read_csv(root/'data/transactions.csv',dtype=str)),
            clean_budgets(pd.read_csv(root/'data/budgets.csv',dtype=str)))
