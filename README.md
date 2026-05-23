# SpendGuard

**Synthetic fintech spend & payments risk monitoring** — SQL-backed analytics, pandas validation, and an ops-style Streamlit dashboard.

> **Disclaimer:** All data is **fabricated** and generated for learning and portfolio demos only. Not real customers, not production, not affiliated with any employer. Do not use employer or bank exports in this project.

## Summary

SpendGuard simulates a card/spend portfolio: users, transactions, and repayments. Fixed **golden questions** are answered via versioned **Postgres SQL views** (not LLM guesses), checked against **pandas** on local CSVs, and explored in a **Streamlit console** connected to Supabase.

## What this demonstrates (portfolio)

- SQL-backed analytics for fintech ops / risk monitoring
- Reproducible synthetic data with planted anomaly stories
- Data validation discipline (golden questions + expected answers)
- Backend (Postgres) + dashboard integration
- Product thinking: internal console UX, signal breakdowns, investigation tables
- Roadmap for a **SQL-guarded copilot** (queries only, no invented metrics)

## Features

| Area | Description |
|------|-------------|
| **Data generation** | `scripts/generate_synthetic_data.py` — seed 42, ~2k users, ~52k transactions |
| **Schema** | `sql/schema.sql` — users, transactions, repayments |
| **Golden views** | `sql/golden_views.sql` — 13 views (`gq01`–`gq13`) |
| **SQL runner** | `./run_golden.sh` — apply views & print answers |
| **Pandas parity** | `./run_golden_pandas.sh --check` — local CSV validation, no DB required |
| **Dashboard** | `./run_dashboard.sh` — Streamlit ops console (Overview, Merchants, Risk, Registry) |

## Planted stories (seed 42)

1. **TechMart Online** — abnormal approved spend in May 2025  
2. **Limit breaches** — 30 users over `credit_limit` (30-day approved spend)  
3. **Near-duplicates** — 50 approved transaction pairs (≤10 minutes apart)  
4. **Late repayments** — 248 late installments  

Details: [docs/data_model.md](docs/data_model.md) · Expected answers: [docs/golden_answers_v1.md](docs/golden_answers_v1.md)

## Architecture

```text
generate_synthetic_data.py → data/raw/*.csv
        ↓ import
Supabase/Postgres (schema.sql + golden_views.sql)
        ↓
run_golden_views.py / Streamlit dashboard
        ↓
run_golden_pandas.py (parity check on CSVs)
```

See [docs/architecture.md](docs/architecture.md).

## Tech stack

- **Python 3.11+** — generation, runners, dashboard  
- **pandas / NumPy / Faker** — synthetic data & parity  
- **PostgreSQL (Supabase)** — storage & SQL views  
- **psycopg** — database connection  
- **Streamlit + Plotly** — ops dashboard  

## Golden questions

Business questions with answers defined in SQL views — see [docs/golden_questions_v1.md](docs/golden_questions_v1.md).

| Range | Topics |
|-------|--------|
| Q1–Q5 | Portfolio size, May 2025 spend, TechMart spike |
| Q6–Q10 | Top merchants, failures, segments, repayments |
| Q11–Q13 | Limit breaches, near-duplicates, compound risk |

## Screenshots

Ops console (synthetic data only):

| Overview | Merchants |
|----------|-----------|
| ![Overview workspace](docs/screenshots/Overview.png) | ![Merchants workspace](docs/screenshots/Merchants.png) |

| Risk | Registry |
|------|----------|
| ![Risk workspace](docs/screenshots/Risk.png) | ![Registry workspace](docs/screenshots/Registry.png) |

Sidebar controls:

![Sidebar controls](docs/screenshots/Control.png)

## Quick start (local)

Use your actual project path (example):

```bash
cd ~/Desktop/Projects/spendguard

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1) Generate synthetic CSVs (no database needed)
python scripts/generate_synthetic_data.py --seed 42

# 2) Pandas parity (no Supabase needed)
./run_golden_pandas.sh --check
```

### Supabase path (SQL + dashboard)

1. Create a [Supabase](https://supabase.com) project.  
2. Run `sql/schema.sql` in the SQL editor.  
3. Import `data/raw/users.csv`, `transactions.csv`, `repayments.csv` (users first).  
4. Configure environment:

```bash
cp .env.example .env
# Paste Supabase → Database → Connection string → URI → **Session pooler**
# Use single quotes if the password contains !  (do not run: source .env in zsh)
```

5. Apply views and run:

```bash
./run_golden.sh --apply-views   # first time or after SQL changes
./run_golden.sh                 # print Q1–Q13 answers
./run_dashboard.sh              # http://localhost:8501
```

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | For SQL & dashboard | Postgres URI (Supabase connection string). **Never commit `.env`.** |

Template: [.env.example](.env.example)

### Database connection troubleshooting

| Error | Fix |
|-------|-----|
| `nodename nor servname` / host `db.*.supabase.co` | Use the **Session pooler** URI (`aws-0-….pooler.supabase.com`, port **6543**), not the direct `db.` host. |
| `password authentication failed` | Reset the DB password in Supabase, paste the new URI into `.env` (single quotes). |
| `source .env` behaves oddly | Use `./run_golden.sh` / `./run_dashboard.sh` — they load `.env` via Python (safe for `!` in passwords). |

## Repository structure

```text
spendguard/
  app/                    # Streamlit dashboard (dashboard.py, data.py, ui.py)
  scripts/                # Data generation + golden runners
  sql/                    # schema.sql, golden_views.sql
  data/raw/               # Generated CSVs (gitignored; .gitkeep only in repo)
  docs/                   # Architecture, CV copy, golden Q&A, screenshots
  run_golden.sh           # SQL golden questions
  run_golden_pandas.sh    # Pandas parity
  run_dashboard.sh        # Streamlit
  requirements.txt
  LICENSE                 # MIT
```

## Roadmap

| Phase | Status |
|-------|--------|
| Synthetic data + schema | Done |
| Golden views Q1–Q13 | Done |
| Pandas parity | Done |
| Ops dashboard | Done |
| SQL-guarded copilot + eval | Planned |

Full list: [docs/roadmap.md](docs/roadmap.md)

## Limitations

- Synthetic data only; metrics are not representative of real portfolios.  
- CSV import to Supabase is manual in v1 (no automated loader).  
- Copilot / production auth not implemented yet.  
- Q13 compound risk is 0 on seed 42 (cohorts do not overlap by design).  

## CV / portfolio text

Ready-made descriptions: [docs/cv_description.md](docs/cv_description.md)

## Publish checklist

Before pushing to GitHub: [docs/github_publish_checklist.md](docs/github_publish_checklist.md)

## License

MIT — see [LICENSE](LICENSE).
