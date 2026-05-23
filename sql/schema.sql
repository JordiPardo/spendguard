-- SpendGuard synthetic fintech schema (Week 1)
-- Run in Postgres/Supabase in Week 2

CREATE TABLE IF NOT EXISTS users (
    user_id         TEXT PRIMARY KEY,
    signup_date     DATE NOT NULL,
    country         TEXT NOT NULL,
    income_band     TEXT NOT NULL CHECK (income_band IN ('low', 'mid', 'high')),
    credit_limit    NUMERIC(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id  TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users (user_id),
    ts              TIMESTAMPTZ NOT NULL,
    amount          NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    merchant        TEXT NOT NULL,
    mcc             TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('approved', 'failed', 'reversed')),
    currency        TEXT NOT NULL DEFAULT 'EUR'
);

CREATE TABLE IF NOT EXISTS repayments (
    repayment_id    TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users (user_id),
    due_date        DATE NOT NULL,
    paid_date       DATE,
    amount          NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    status          TEXT NOT NULL CHECK (status IN ('paid', 'late', 'missed'))
);

CREATE INDEX IF NOT EXISTS idx_transactions_user_ts ON transactions (user_id, ts);
CREATE INDEX IF NOT EXISTS idx_transactions_merchant ON transactions (merchant);
CREATE INDEX IF NOT EXISTS idx_transactions_ts ON transactions (ts);
CREATE INDEX IF NOT EXISTS idx_repayments_user_due ON repayments (user_id, due_date);
