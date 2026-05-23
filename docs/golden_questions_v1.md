# Golden questions v1 (Week 1)

Use these to verify SQL / pandas answers once data is loaded.  
All answers must come from **query results**, not LLM guesses.

**Setup:** Run `python scripts/generate_synthetic_data.py --seed 42` first.

| # | Question | Hint / table |
|---|----------|----------------|
| 1 | How many users are in the dataset? | `users` |
| 2 | How many approved transactions occurred in May 2025? | `transactions`, filter `status` |
| 3 | What is total approved spend in May 2025? | sum `amount` |
| 4 | Which merchant has the highest approved spend in May 2025? | group by `merchant` |
| 5 | How much did **TechMart Online** approve in May 2025 vs April 2025? | month compare |
| 6 | Top 5 merchants by approved spend (all time)? | group + order |
| 7 | How many transactions have `status = failed`? | count |
| 8 | How many users have `income_band = high` and `country = ES`? | `users` |
| 9 | How many repayments are `late`? | `repayments` |
| 10 | What is the average `credit_limit` by `income_band`? | `users` |

## Anomaly rules (Q11–Q13)

| # | Question |
|---|----------|
| 11 | Which users exceeded `credit_limit` on approved spend in the last 30 days? |
| 12 | List near-duplicate approved transactions (same user, merchant, amount within 10 minutes). |
| 13 | Which users have both late repayments and limit breaches? |

Record your answers in `docs/golden_answers_v1.md` after you run SQL.
