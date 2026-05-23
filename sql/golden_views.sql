-- Golden question views (Q1–Q13) — SpendGuard
-- Requires schema.sql tables loaded with synthetic CSVs (seed 42).
-- Apply: psql "$DATABASE_URL" -f sql/schema.sql -f sql/golden_views.sql
-- Or:    python scripts/run_golden_views.py --apply-views

-- Q1: How many users are in the dataset?
CREATE OR REPLACE VIEW gq01_user_count AS
SELECT COUNT(*)::bigint AS user_count
FROM users;

-- Q2: How many approved transactions occurred in May 2025?
CREATE OR REPLACE VIEW gq02_may_2025_approved_txn_count AS
SELECT COUNT(*)::bigint AS approved_txn_count
FROM transactions
WHERE status = 'approved'
  AND ts >= TIMESTAMPTZ '2025-05-01 00:00:00+00'
  AND ts < TIMESTAMPTZ '2025-06-01 00:00:00+00';

-- Q3: What is total approved spend in May 2025?
CREATE OR REPLACE VIEW gq03_may_2025_approved_spend_total AS
SELECT COALESCE(SUM(amount), 0)::numeric(12, 2) AS approved_spend_total
FROM transactions
WHERE status = 'approved'
  AND ts >= TIMESTAMPTZ '2025-05-01 00:00:00+00'
  AND ts < TIMESTAMPTZ '2025-06-01 00:00:00+00';

-- Q4: Which merchant has the highest approved spend in May 2025?
CREATE OR REPLACE VIEW gq04_may_2025_top_merchant AS
SELECT
    merchant,
    SUM(amount)::numeric(12, 2) AS approved_spend_total
FROM transactions
WHERE status = 'approved'
  AND ts >= TIMESTAMPTZ '2025-05-01 00:00:00+00'
  AND ts < TIMESTAMPTZ '2025-06-01 00:00:00+00'
GROUP BY merchant
ORDER BY approved_spend_total DESC
LIMIT 1;

-- Q5: How much did TechMart Online approve in May 2025 vs April 2025?
CREATE OR REPLACE VIEW gq05_techmart_apr_vs_may_2025 AS
SELECT
    COALESCE(
        SUM(amount) FILTER (
            WHERE ts >= TIMESTAMPTZ '2025-04-01 00:00:00+00'
              AND ts < TIMESTAMPTZ '2025-05-01 00:00:00+00'
        ),
        0
    )::numeric(12, 2) AS april_2025_approved_spend,
    COALESCE(
        SUM(amount) FILTER (
            WHERE ts >= TIMESTAMPTZ '2025-05-01 00:00:00+00'
              AND ts < TIMESTAMPTZ '2025-06-01 00:00:00+00'
        ),
        0
    )::numeric(12, 2) AS may_2025_approved_spend
FROM transactions
WHERE status = 'approved'
  AND merchant = 'TechMart Online'
  AND ts >= TIMESTAMPTZ '2025-04-01 00:00:00+00'
  AND ts < TIMESTAMPTZ '2025-06-01 00:00:00+00';

-- Q6: Top 5 merchants by approved spend (all time)
CREATE OR REPLACE VIEW gq06_top5_merchants_all_time AS
SELECT
    merchant,
    SUM(amount)::numeric(12, 2) AS approved_spend_total
FROM transactions
WHERE status = 'approved'
GROUP BY merchant
ORDER BY approved_spend_total DESC
LIMIT 5;

-- Q7: How many transactions have status = failed?
CREATE OR REPLACE VIEW gq07_failed_txn_count AS
SELECT COUNT(*)::bigint AS failed_txn_count
FROM transactions
WHERE status = 'failed';

-- Q8: How many users have income_band = high and country = ES?
CREATE OR REPLACE VIEW gq08_high_income_es_user_count AS
SELECT COUNT(*)::bigint AS user_count
FROM users
WHERE income_band = 'high'
  AND country = 'ES';

-- Q9: How many repayments are late?
CREATE OR REPLACE VIEW gq09_late_repayment_count AS
SELECT COUNT(*)::bigint AS late_repayment_count
FROM repayments
WHERE status = 'late';

-- Q10: Average credit_limit by income_band
CREATE OR REPLACE VIEW gq10_avg_credit_limit_by_income_band AS
SELECT
    income_band,
    ROUND(AVG(credit_limit), 2)::numeric(12, 2) AS avg_credit_limit
FROM users
GROUP BY income_band
ORDER BY income_band;

-- Q11: Users who exceeded credit_limit on approved spend in the last 30 days
CREATE OR REPLACE VIEW gq11_users_over_credit_limit_30d AS
WITH bounds AS (
    SELECT MAX(ts) AS window_end
    FROM transactions
    WHERE status = 'approved'
),
recent_spend AS (
    SELECT
        t.user_id,
        SUM(t.amount)::numeric(12, 2) AS approved_spend_30d
    FROM transactions AS t
    CROSS JOIN bounds AS b
    WHERE t.status = 'approved'
      AND t.ts >= b.window_end - INTERVAL '30 days'
      AND t.ts <= b.window_end
    GROUP BY t.user_id
)
SELECT
    rs.user_id,
    u.credit_limit,
    rs.approved_spend_30d,
    (rs.approved_spend_30d - u.credit_limit)::numeric(12, 2) AS over_by
FROM recent_spend AS rs
INNER JOIN users AS u ON u.user_id = rs.user_id
WHERE rs.approved_spend_30d > u.credit_limit
ORDER BY over_by DESC;

-- Q12: Near-duplicate approved transactions (same user, merchant, amount within 10 minutes)
CREATE OR REPLACE VIEW gq12_near_duplicate_approved_txns AS
SELECT
    t1.transaction_id AS transaction_id_1,
    t2.transaction_id AS transaction_id_2,
    t1.user_id,
    t1.merchant,
    t1.amount,
    ROUND(
        EXTRACT(EPOCH FROM (t2.ts - t1.ts)) / 60,
        2
    )::numeric(8, 2) AS minutes_apart
FROM transactions AS t1
INNER JOIN transactions AS t2
    ON t1.user_id = t2.user_id
   AND t1.merchant = t2.merchant
   AND t1.amount = t2.amount
   AND t1.ts < t2.ts
   AND t2.ts - t1.ts <= INTERVAL '10 minutes'
WHERE t1.status = 'approved'
  AND t2.status = 'approved'
ORDER BY minutes_apart, t1.user_id;

-- Q13: Users with both late repayments and limit breaches (last 30 days)
CREATE OR REPLACE VIEW gq13_users_late_and_over_limit AS
SELECT DISTINCT late_users.user_id
FROM (
    SELECT DISTINCT user_id
    FROM repayments
    WHERE status = 'late'
) AS late_users
INNER JOIN gq11_users_over_credit_limit_30d AS breach_users
    ON late_users.user_id = breach_users.user_id
ORDER BY late_users.user_id;
