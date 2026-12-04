CREATE VIEW category_cash_flow AS
WITH keys AS (
 SELECT month,category FROM transactions WHERE kind <> 'transfer'
 UNION SELECT month,category FROM budgets
), actual AS (
 SELECT month,category,
 SUM(CASE WHEN kind='income' THEN amount_cents ELSE 0 END) AS income_cents,
 SUM(CASE WHEN kind='expense' THEN amount_cents ELSE 0 END) AS expense_cents
 FROM transactions WHERE kind <> 'transfer' GROUP BY month,category
)
SELECT k.month,k.category, COALESCE(a.income_cents,0) AS income_cents,
 COALESCE(a.expense_cents,0) AS expense_cents, COALESCE(b.budget_cents,0) AS budget_cents,
 COALESCE(b.budget_cents,0)-COALESCE(a.expense_cents,0) AS variance_cents,
 COALESCE(a.income_cents,0)-COALESCE(a.expense_cents,0) AS net_cents
FROM keys k LEFT JOIN actual a ON a.month=k.month AND a.category=k.category
LEFT JOIN budgets b ON b.month=k.month AND b.category=k.category;
CREATE VIEW monthly_cash_flow AS
SELECT month,SUM(income_cents) AS income_cents,SUM(expense_cents) AS expense_cents,
 SUM(budget_cents) AS budget_cents,SUM(variance_cents) AS variance_cents,SUM(net_cents) AS net_cents,
 1.0*SUM(net_cents)/NULLIF(SUM(income_cents),0) AS savings_ratio
FROM category_cash_flow GROUP BY month;
