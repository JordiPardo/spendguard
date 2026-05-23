# SpendGuard data dictionary (Week 1)

Synthetic data only — not real customers or bank data.

## users.csv (2,000 rows)

| Column | Type | Description |
|--------|------|-------------|
| user_id | string | Primary key |
| signup_date | date | Account opening |
| country | string | ISO-like country code (ES, FR, …) |
| income_band | string | low / mid / high |
| credit_limit | decimal | Monthly-style spend cap for anomaly rules |

## transactions.csv (51,959 rows)

| Column | Type | Description |
|--------|------|-------------|
| transaction_id | string | Primary key |
| user_id | string | FK → users |
| ts | timestamp | Transaction time |
| amount | decimal | Positive spend amount (EUR) |
| merchant | string | Merchant descriptor |
| mcc | string | Merchant category code |
| status | string | approved / failed / reversed |
| currency | string | Always EUR in v1 |

## repayments.csv (4,975 rows)

| Column | Type | Description |
|--------|------|-------------|
| repayment_id | string | Primary key |
| user_id | string | FK → users |
| due_date | date | Scheduled repayment |
| paid_date | date | Actual payment (empty if missed) |
| amount | decimal | Installment amount |
| status | string | paid / late / missed |

## Planted stories (for golden questions)

1. **TechMart Online spike** — abnormal volume in May 2025 vs other months.
2. **Limit breaches** — ~30 users with >30-day approved spend above `credit_limit`.
3. **Near-duplicates** — same user, merchant, amount within ~10 minutes.
4. **Late repayments** — ~100 users with `status = late` on repayments.
