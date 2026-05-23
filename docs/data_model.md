# Data model

All entities are **synthetic**. See `sql/schema.sql` for DDL.

## users

| Column | Description |
|--------|-------------|
| user_id | Primary key |
| signup_date | Account opening |
| country | ES, FR, DE, … |
| income_band | low / mid / high |
| credit_limit | Spend cap for anomaly rules |

## transactions

| Column | Description |
|--------|-------------|
| transaction_id | Primary key |
| user_id | FK → users |
| ts | Transaction timestamp (UTC) |
| amount | Positive EUR amount |
| merchant | Merchant descriptor |
| mcc | Merchant category code |
| status | approved / failed / reversed |
| currency | EUR |

## repayments

| Column | Description |
|--------|-------------|
| repayment_id | Primary key |
| user_id | FK → users |
| due_date | Scheduled repayment |
| paid_date | Actual payment (nullable) |
| amount | Installment amount |
| status | paid / late / missed |

## Planted demo stories (seed 42)

1. **TechMart Online** — May 2025 spend spike.
2. **Limit breaches** — 30 users over `credit_limit` in rolling 30 days (seed 42).
3. **Near-duplicates** — 50 approved pairs (same user, merchant, amount, ≤10 min).
4. **Late repayments** — 248 late installments; ~100 users in late cohort (seed 42).

Regenerate: `python scripts/generate_synthetic_data.py --seed 42`
