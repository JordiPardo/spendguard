# Architecture

SpendGuard is a small analytics pipeline: **synthetic data → Postgres → SQL views → validation → dashboard**.

```text
┌─────────────────────┐
│ generate_synthetic  │  seed 42 → data/raw/*.csv
│ _data.py            │
└──────────┬──────────┘
           │ import (manual / Table Editor)
           ▼
┌─────────────────────┐
│ Supabase / Postgres │  schema.sql (tables)
│                     │  golden_views.sql (gq01–gq13)
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     ▼           ▼
┌─────────┐  ┌──────────────┐
│ run_    │  │ run_golden_  │  local CSV parity
│ golden  │  │ pandas.py    │
│ _views  │  └──────────────┘
└────┬────┘
     ▼
┌─────────────────────┐
│ Streamlit dashboard │  app/dashboard.py → Supabase
└─────────────────────┘
```

## Design principles

- **SQL as source of truth** for metrics (golden views), not LLM guesses.
- **Reproducibility** via fixed seed and documented expected answers.
- **Separation**: generation (Python), storage (Postgres), presentation (Streamlit).

## Planned (roadmap)

- SQL-guarded copilot: natural-language questions mapped only to approved views/queries.
- Eval set against golden answers.
