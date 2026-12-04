# Personal Finance and Cash Flow Analysis

A reproducible portfolio project for analyzing fictional personal finances with Python, Pandas, SQL, PostgreSQL and Power BI. No paid APIs, cloud subscriptions or real banking data required.

## What it does

- Organizes and validates transaction records, removes exact duplicates and rejects conflicting IDs; categorizes expenses using transparent merchant-description rules.
- Aggregates monthly income, expenses, net cash flow and savings ratio; compares actual spending to budget allocations by month and category.
- Supplies an editable Power BI Project (PBIP/PBIR), with a semantic model, seven DAX measures, four KPI cards, four charts and a month slicer. Includes a PostgreSQL Power Query connector and an offline interactive HTML preview.

## Demo results (fictional, 2025)

| Metric | Result |
|---|---:|
| Transactions | 472 |
| Budget allocations | 108 |
| Income | $53,963.40 |
| Expenses | $34,372.63 |
| Net cash flow | $19,590.77 |
| Savings ratio | 36.30% |
| Budget | $33,960.00 |
| Budget variance | -$412.63 |

**Definitions:** Net cash flow = income − expenses. Savings ratio = net cash flow / income (undefined when income is zero; overall ratio is weighted by income, not an average of monthly ratios). Budget variance = budget − actual expenses (negative = overspending). Internal transfers are excluded from income/expenses, avoiding double-counting. All money is calculated in integer cents. This is cash-flow analysis, not a net-worth or investment return model.

## Architecture

```mermaid
flowchart LR
  A[Transactions CSV] --> B[Python/Pandas validation and categorization]
  C[Budget CSV] --> B
  B --> D[PostgreSQL tables]
  D --> E[SQL cash-flow and budget views]
  B --> F[Pandas aggregates]
  E --> G[Reconciliation]
  F --> G
  F --> H[Portable snapshot / Power BI semantic model]
  E --> I[Optional PostgreSQL Power Query source]
  I --> H
  H --> J[Power BI report]
  F --> K[Offline HTML preview]
```

## Open the demo immediately

Open `reports/dashboard.html` in your browser. It contains all assets and synthetic data, and supports month filtering, hovering, legend toggles and zooming. It is **not** a Power BI report; the native report is under `powerbi/`.

## Run locally (Windows)

Python 3.10+ and PowerShell required. In the extracted repository:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1
```

This creates a venv, installs dependencies, recreates the sample data and all exports, runs tests and opens the HTML preview. Or run `python -m finance.generate_data`, `python -m finance.export`, `python -m finance.powerbi`, `python -m finance.preview`, `python -m pytest -q` in a configured virtual environment.

## PostgreSQL (optional for offline preview; required for live database demo)

Use the free PostgreSQL server installed locally, or an existing Docker Engine with Compose (`compose.yaml` is included). Create a **dedicated disposable** database called `finance_demo` and a demo user with permission to create tables/views. Do not point the loader at an existing financial database: it replaces rows in its demo tables.

For Docker Compose (PowerShell, choose a local demo password, never commit it):

```powershell
$env:FINANCE_DB_PASSWORD = 'replace-with-a-local-demo-password'
docker compose up -d --wait
$env:FINANCE_DSN = 'postgresql://finance_demo:' + $env:FINANCE_DB_PASSWORD + '@localhost:5432/finance_demo'
.\.venv\Scripts\python.exe -m finance.database
```

If your password contains URI-reserved characters, URL-encode it or use psycopg's key/value connection string. The database loader creates tables/indexes, replaces demo records in a transaction, creates `category_cash_flow` and `monthly_cash_flow` SQL views and checks both against Pandas results. Query examples:

```sql
SELECT * FROM monthly_cash_flow ORDER BY month;
SELECT month, category, expense_cents / 100.0 AS actual_usd,
       budget_cents / 100.0 AS budget_usd, variance_cents / 100.0 AS variance_usd
FROM category_cash_flow WHERE category <> 'Income' ORDER BY month, category;
```

## Power BI Desktop (free local authoring on Windows)

1. Install/update [Power BI Desktop](https://powerbi.microsoft.com/desktop/). Enable the Power BI Project and enhanced report format options if your installed version requires them; restart Desktop.
2. Open `powerbi/PersonalFinance.pbip` (keep its two sibling folders intact). The semantic model includes the fictional month/category snapshot in Power Query, with no machine-specific file path. Refresh if prompted. The report definition includes native visuals and the month slicer.
3. For a PostgreSQL-backed report, load the demo database first, then use **Transform data → Cash Flow → Advanced Editor**, replace the current query with `powerbi/PostgreSQL.pq`, adjust server/database as necessary, authenticate with the local demo account and refresh. The field names and types remain unchanged.
4. Inspect the four KPI cards, monthly income/expense/net trend, expense category chart, savings-ratio trend and monthly actual/budget/variance chart. Select a month to filter the report. Save locally if desired; no Power BI Service account or paid sharing license is necessary for local use.

If Desktop rejects the generated project metadata, use the included `reports/category_cash_flow.csv` or the database view and the exact DAX measures in `powerbi/measures.dax`. For CSV use `reports/clean_transactions.csv` only for drill-down, not for budget measures; the category summary CSV is in dollars, so multiply income/expense/budget columns by 100 and rename to the model's `Income Cents`, `Expense Cents`, `Budget Cents` if using the supplied DAX. Recreate the four cards and four charts described above with a Month slicer. The preferred source is the native PBIP project.

**Validation status:** 19 automated tests passed locally, including Pandas calculations, duplicate handling, SQL view parity using SQLite, and Power BI field-reference/layout/source-row checks. PostgreSQL integration is configured in CI, but was not executed in the creation environment. Power BI Desktop rendering, official JSON schema validation and Windows scripts were not executed in that environment; the PBIP is authored source, not a Desktop-verified PBIX. The HTML preview is separate. GitHub CI will verify the live PostgreSQL integration after publishing if Actions is enabled. See [Microsoft PBIP documentation](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) and [report definition](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report).

## Data and limitations

The dataset is generated deterministically with a fixed random seed; it is not real customer data or evidence of financial outcomes. Description rules are deliberately transparent and limited: ambiguous or unknown merchants are categorized as Other; no machine-learning accuracy is claimed. Refunds, account balances, multiple currencies, credit-card reconciliation, tax advice and investment recommendations are outside scope. Do not place real financial records or database secrets in Git.

## Publish to GitHub

After extracting the ZIP, run `powershell -NoProfile -ExecutionPolicy Bypass -File .\publish.ps1` from this directory. Uses the existing authenticated GitHub CLI for `satishvepuri`, creates a private repo, pushes main and compares the local commit with the remote SHA. It never force-pushes, and stops if a conflicting repository already exists. Requires Git and GitHub CLI.

## Resume alignment

- **Python, SQL, Pandas, PostgreSQL:** validated transaction records, rule-based expense categories, monthly cash flows, and actual-to-budget comparison.
- **Power BI:** authored editable report and semantic model showing income trends, expense breakdowns, savings ratios, and monthly budget variances. Complete the Desktop opening/refresh check before describing it as a tested Power BI dashboard in interviews.
