"""Database access for the SpendGuard dashboard."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import psycopg
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]

_PLACEHOLDER_MARKERS = (
    "[YOUR_PASSWORD]",
    "[PROJECT_REF]",
    "@HOST:",
    ":PASSWORD@",
    "://USER:",
    "USER:PASSWORD@",
)


def load_dotenv() -> None:
    """Load .env from project root (fills missing or empty environment variables)."""
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'\"")
        if not key:
            continue
        current = os.environ.get(key)
        if not current or not str(current).strip():
            os.environ[key] = value


def validate_database_url(url: str) -> str:
    """Return hostname if valid. Raises ValueError with a safe message (no password)."""
    if not url or not url.strip():
        raise ValueError(
            "DATABASE_URL is missing or empty. Copy .env.example to .env and set your "
            "Supabase Postgres URI (Project Settings → Database → Connection string → URI)."
        )

    url = url.strip()
    for marker in _PLACEHOLDER_MARKERS:
        if marker in url:
            raise ValueError(
                "DATABASE_URL still looks like a template (placeholder text found). "
                "Edit .env with your real Supabase connection URI."
            )

    parsed = urlparse(url)
    if parsed.scheme not in ("postgresql", "postgres"):
        raise ValueError(
            f"DATABASE_URL must start with postgresql:// (found scheme {parsed.scheme!r})."
        )

    hostname = (parsed.hostname or "").strip()
    if not hostname:
        raise ValueError(
            "DATABASE_URL has no hostname. Expected format: "
            "postgresql://USER:PASSWORD@HOST:PORT/postgres"
        )

    if hostname.upper() in ("HOST", "USER", "PASSWORD", "DBNAME"):
        raise ValueError(
            "DATABASE_URL hostname is still a placeholder. "
            "Use the host from Supabase (e.g. aws-0-….pooler.supabase.com)."
        )

    if " " in hostname:
        raise ValueError(
            "DATABASE_URL hostname contains spaces — check for line breaks or bad quotes in .env."
        )

    if hostname.startswith("db.") and hostname.endswith(".supabase.co"):
        raise ValueError(
            "DATABASE_URL uses the direct host (db.*.supabase.co), which often fails from local "
            "networks (IPv6-only DNS). In Supabase use Connection string → URI → Session pooler "
            "(host aws-0-….pooler.supabase.com, port 6543)."
        )

    return hostname


def resolve_database_url() -> str:
    """Load .env and return a validated DATABASE_URL (no Streamlit dependency)."""
    load_dotenv()
    url = os.environ.get("DATABASE_URL", "").strip()
    validate_database_url(url)
    return url


def get_database_url() -> str:
    try:
        return resolve_database_url()
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    return ""


def _connect():
    url = resolve_database_url()
    hostname = validate_database_url(url)
    try:
        return psycopg.connect(url)
    except psycopg.OperationalError as exc:
        err = str(exc).lower()
        if "nodename" in err or "servname" in err or "name or service not known" in err:
            raise ValueError(
                f"Cannot resolve database host '{hostname}'. "
                "Check the host in .env matches Supabase exactly (no typos or extra spaces). "
                "Confirm your network is online and the Supabase project is active."
            ) from exc
        raise ValueError(
            f"Cannot connect to database at host '{hostname}'. "
            "Check DATABASE_URL in .env (password, port, project status). "
            f"Details: {exc}"
        ) from exc


@st.cache_data(ttl=300, show_spinner=False)
def query_df(sql: str) -> pd.DataFrame:
    with _connect() as conn:
        return pd.read_sql(sql, conn)


@st.cache_data(ttl=300, show_spinner="Loading portfolio data…")
def load_dashboard_data() -> dict[str, pd.DataFrame]:
    return {
        "kpis": query_df(
            """
            SELECT
                (SELECT COUNT(*) FROM users) AS users,
                (SELECT COUNT(*) FROM transactions) AS transactions,
                (SELECT COUNT(*) FROM transactions WHERE status = 'approved') AS approved_txns,
                (SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE status = 'approved') AS approved_volume,
                (SELECT COUNT(*) FROM transactions WHERE status = 'failed') AS failed_txns,
                (SELECT COUNT(*) FROM repayments WHERE status = 'late') AS late_repayments,
                (SELECT COUNT(*) FROM gq11_users_over_credit_limit_30d) AS over_limit_users,
                (SELECT COUNT(*) FROM gq12_near_duplicate_approved_txns) AS near_duplicate_pairs,
                (SELECT COUNT(*) FROM gq13_users_late_and_over_limit) AS overlap_risk_users,
                (SELECT approved_spend_total FROM gq03_may_2025_approved_spend_total) AS may_approved_spend,
                (SELECT MAX(ts) FROM transactions) AS latest_txn_ts
            """
        ),
        "techmart_monthly": query_df(
            """
            SELECT
                DATE_TRUNC('month', ts) AS month,
                SUM(amount)::numeric(12, 2) AS approved_spend
            FROM transactions
            WHERE status = 'approved' AND merchant = 'TechMart Online'
              AND ts >= TIMESTAMPTZ '2025-01-01' AND ts < TIMESTAMPTZ '2025-07-01'
            GROUP BY 1 ORDER BY 1
            """
        ),
        "techmart_compare": query_df("SELECT * FROM gq05_techmart_apr_vs_may_2025"),
        "top_may": query_df(
            """
            SELECT merchant, SUM(amount)::numeric(12, 2) AS approved_spend
            FROM transactions
            WHERE status = 'approved'
              AND ts >= TIMESTAMPTZ '2025-05-01' AND ts < TIMESTAMPTZ '2025-06-01'
            GROUP BY merchant ORDER BY approved_spend DESC LIMIT 10
            """
        ),
        "daily_volume": query_df(
            """
            SELECT DATE(ts) AS day, COUNT(*) AS txn_count,
                   SUM(amount) FILTER (WHERE status = 'approved')::numeric(12,2) AS approved_spend
            FROM transactions
            WHERE ts >= (SELECT MAX(ts) FROM transactions) - INTERVAL '90 days'
            GROUP BY 1 ORDER BY 1
            """
        ),
        "status_mix": query_df(
            """
            SELECT status, COUNT(*) AS count
            FROM transactions GROUP BY status ORDER BY count DESC
            """
        ),
        "repayments": query_df(
            """
            SELECT status, COUNT(*) AS count, SUM(amount)::numeric(12,2) AS total_amount
            FROM repayments GROUP BY status ORDER BY count DESC
            """
        ),
        "spend_by_country": query_df(
            """
            SELECT u.country, SUM(t.amount)::numeric(12,2) AS approved_spend
            FROM transactions t
            JOIN users u ON u.user_id = t.user_id
            WHERE t.status = 'approved'
            GROUP BY u.country ORDER BY approved_spend DESC
            """
        ),
        "income_mix": query_df(
            """
            SELECT income_band, COUNT(*) AS users,
                   ROUND(AVG(credit_limit), 2)::numeric(12,2) AS avg_limit
            FROM users GROUP BY income_band ORDER BY income_band
            """
        ),
        "over_limit": query_df(
            """
            SELECT user_id, credit_limit, approved_spend_30d, over_by
            FROM gq11_users_over_credit_limit_30d ORDER BY over_by DESC
            """
        ),
        "dupes": query_df(
            """
            SELECT transaction_id_1, transaction_id_2, user_id, merchant, amount, minutes_apart
            FROM gq12_near_duplicate_approved_txns ORDER BY minutes_apart LIMIT 25
            """
        ),
        "approval_monthly": query_df(
            """
            SELECT TO_CHAR(DATE_TRUNC('month', ts), 'YYYY-MM') AS month,
                   COUNT(*) FILTER (WHERE status = 'approved') AS approved,
                   COUNT(*) FILTER (WHERE status = 'failed') AS failed,
                   COUNT(*) AS total
            FROM transactions
            WHERE ts >= TIMESTAMPTZ '2025-01-01' AND ts < TIMESTAMPTZ '2025-07-01'
            GROUP BY 1 ORDER BY 1
            """
        ),
        "golden_snapshot": query_df(
            """
            SELECT 'Users in portfolio' AS metric, user_count::text AS value FROM gq01_user_count
            UNION ALL SELECT 'May 2025 approved txns', approved_txn_count::text FROM gq02_may_2025_approved_txn_count
            UNION ALL SELECT 'May 2025 approved spend (€)', approved_spend_total::text FROM gq03_may_2025_approved_spend_total
            UNION ALL SELECT 'Failed transactions', failed_txn_count::text FROM gq07_failed_txn_count
            UNION ALL SELECT 'Late repayments', late_repayment_count::text FROM gq09_late_repayment_count
            UNION ALL SELECT 'Over-limit users (30d)', COUNT(*)::text FROM gq11_users_over_credit_limit_30d
            UNION ALL SELECT 'Near-duplicate pairs', COUNT(*)::text FROM gq12_near_duplicate_approved_txns
            """
        ),
    }


# Load .env when Streamlit imports this module (works even without run_dashboard.sh)
load_dotenv()
