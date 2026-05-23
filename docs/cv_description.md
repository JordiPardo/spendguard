# CV / portfolio copy — SpendGuard

## One bullet

Built **SpendGuard**, a synthetic fintech spend & payments risk console with Postgres/Supabase SQL views, pandas validation, and a Streamlit ops dashboard.

## Two bullets

- Designed reproducible **golden-question SQL views** (Q1–Q13) on synthetic users, transactions, and repayments, with pandas parity checks for data quality.
- Shipped a **Streamlit risk monitoring dashboard** connected to Supabase, surfacing limit breaches, duplicate transactions, and merchant spend anomalies.

## LinkedIn / GitHub short description

SpendGuard — synthetic fintech portfolio project. SQL-backed spend & payments analytics on Postgres (Supabase), golden-view metrics, pandas validation, and an internal-style Streamlit ops dashboard. All data is generated; for learning and demos only.

## Interview explanation (30 seconds)

“I built SpendGuard to practice how fintech ops teams monitor spend and repayment risk. I generate synthetic users and transactions with planted stories—like a merchant spike or users over their credit limit. I load that into Postgres, answer fixed business questions with versioned SQL views, and verify the same numbers in pandas. Then a Streamlit dashboard reads live from the database so it behaves like a real internal tool, not a slide deck. Next step is a copilot that can only query approved SQL, not invent numbers.”

## Skills demonstrated

- SQL analytics (CTEs, windowed spend, self-joins for duplicates)
- Python (pandas, data generation, psycopg)
- Cloud Postgres (Supabase)
- Data validation mindset (golden questions)
- Product thinking (ops console UX, planted narratives)
- Documentation & reproducibility (seed 42, expected answers)
