# Week 1 checklist (~8 hours)

## Day 1–2 (3h) — Environment

- [ ] Open folder `/Users/jordipardo/Projects/spendguard` in Cursor
- [ ] `python3 -m venv .venv && source .venv/bin/activate`
- [ ] `pip install -r requirements.txt`
- [ ] `python scripts/generate_synthetic_data.py --seed 42`
- [ ] Confirm files in `data/raw/`: `users.csv`, `transactions.csv`, `repayments.csv`

## Day 3–4 (3h) — Sanity checks

- [ ] Open CSVs: row counts feel right (~2k users, ~50k+ txns)
- [ ] In Excel or pandas: filter May 2025 + merchant `TechMart Online` — see spike
- [ ] Read `data/raw/data_dictionary.md`
- [ ] Skim `sql/schema.sql` (you will load this in Week 2)

## Day 5 (2h) — Golden questions prep

- [ ] Read `docs/golden_questions_v1.md`
- [ ] Try answering Q1–Q3 in Excel or a notebook (optional)
- [ ] Push repo to GitHub (private ok)

## Done when

- Synthetic data regenerates with one command
- You can explain the 4 planted stories to a friend in 2 minutes
- GitHub repo exists

## Do not (compliance)

- Paste Nestlé / NLA / SAP exports into this project
- Upload employer data to cloud LLM tools
