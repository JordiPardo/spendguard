# Roadmap

| Phase | Status | Deliverable |
|-------|--------|-------------|
| 1. Synthetic data | Done | CSVs + `data_dictionary.md` |
| 2. Postgres / Supabase | Done | `schema.sql`, CSV load |
| 3. Golden SQL views Q1–Q10 | Done | `golden_views.sql`, `run_golden.sh` |
| 4. Pandas parity | Done | `run_golden_pandas.sh --check` |
| 5. Anomaly views Q11–Q13 | Done | Limit breach, duplicates, compound risk |
| 6. Ops dashboard | Done | Streamlit console |
| 7. GitHub / portfolio | In progress | README, docs, screenshots |
| 8. SQL-guarded copilot | Planned | NL → approved queries only |
| 9. Eval harness | Planned | Golden answer regression tests |
| 10. Demo video | Planned | 2–3 min walkthrough |

Not in scope: real bank data, production auth, or live payment processing.
