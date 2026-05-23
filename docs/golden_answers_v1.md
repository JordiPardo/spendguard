# Golden answers v1 (seed 42)

Recorded from **deterministic** `python3 scripts/generate_synthetic_data.py --seed 42` (fixed in v1.1).  
Pandas parity: `./run_golden_pandas.sh --check` (reads `data/raw/*.csv`, no Supabase).  
SQL: `./run_golden.sh` after re-importing CSVs into Supabase.  
Full question list: [golden_questions_v1.md](golden_questions_v1.md).

## Q1–Q5

| # | Answer |
|---|--------|
| 1 | 2,000 users |
| 2 | 4,425 approved transactions in May 2025 |
| 3 | €506,098.22 total approved spend in May 2025 |
| 4 | TechMart Online — €454,303.49 (May 2025) |
| 5 | TechMart Online: April €4,085.30 vs May €454,303.49 |

## Q6–Q10

| # | Answer |
|---|--------|
| 6 | Top 5 merchants (all-time approved spend): TechMart Online €529,801.36; Apple Store €84,676.45; Netflix €83,362.63; Decathlon €82,489.16; Glovo €81,491.84 |
| 7 | 2,551 failed transactions |
| 8 | 49 users (high income band, ES) |
| 9 | 248 late repayments |
| 10 | Avg credit_limit: low €500; mid €1,500; high €5,000 |

## Q11–Q13 (anomalies, seed 42)

| # | Answer |
|---|--------|
| 11 | **30 users** over credit_limit in last 30 days of approved spend (top: e.g. `usr_7b1cf221daac` at €5,423.96 vs €5,000 limit) |
| 12 | **50 pairs** of near-duplicate approved txns (same user, merchant, amount, 2–10 min apart; use `t1.ts < t2.ts`) |
| 13 | **0 users** with both late repayments and limit breach (cohorts don’t overlap on seed 42) |

## After changing the generator

Re-run generation, pandas check, **re-import CSVs to Supabase**, then `./run_golden.sh --apply-views` so SQL matches CSVs.
