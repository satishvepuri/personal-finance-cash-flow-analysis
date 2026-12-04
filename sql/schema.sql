CREATE TABLE IF NOT EXISTS transactions (
  transaction_id TEXT PRIMARY KEY, date DATE NOT NULL, month TEXT NOT NULL,
  description TEXT NOT NULL, kind TEXT NOT NULL CHECK (kind IN ('income','expense','transfer')),
  category TEXT NOT NULL, amount_cents BIGINT NOT NULL CHECK (amount_cents > 0),
  CHECK (length(month)=7), CHECK ((kind='income' AND category='Income') OR
      (kind='transfer' AND category='Transfer') OR (kind='expense' AND category IN
       ('Housing','Groceries','Transport','Utilities','Dining','Shopping','Health','Entertainment','Other')))
);
CREATE TABLE IF NOT EXISTS budgets (
  month TEXT NOT NULL, category TEXT NOT NULL CHECK (category IN
  ('Housing','Groceries','Transport','Utilities','Dining','Shopping','Health','Entertainment','Other')),
  budget_cents BIGINT NOT NULL CHECK (budget_cents>=0), PRIMARY KEY(month,category)
);
CREATE INDEX IF NOT EXISTS ix_transactions_month_category ON transactions(month,category);
