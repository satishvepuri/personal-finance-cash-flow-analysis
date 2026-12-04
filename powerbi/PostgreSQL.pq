let
    Source = PostgreSQL.Database("localhost:5432", "finance_demo"),
    Fact = Source{[Schema="public",Item="category_cash_flow"]}[Data],
    Selected = Table.SelectColumns(Fact,{"month","category","income_cents","expense_cents","budget_cents"}),
    Renamed = Table.RenameColumns(Selected,{{"month","Month"},{"category","Category"},{"income_cents","Income Cents"},{"expense_cents","Expense Cents"},{"budget_cents","Budget Cents"}}),
    Typed = Table.TransformColumnTypes(Renamed,{{"Month",type text},{"Category",type text},{"Income Cents",Int64.Type},{"Expense Cents",Int64.Type},{"Budget Cents",Int64.Type}})
in
    Typed
