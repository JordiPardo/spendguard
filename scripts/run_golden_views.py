#!/usr/bin/env python3
"""
Apply and query golden-question SQL views (Q1–Q13) against Supabase Postgres.

Requires:
  - Tables from sql/schema.sql loaded into the database
  - DATABASE_URL (Supabase → Project Settings → Database → Connection string URI)

Usage:
  export DATABASE_URL='postgresql://...'
  python scripts/run_golden_views.py --apply-views   # create/replace views, then query
  python scripts/run_golden_views.py                 # query existing views only
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIEWS_SQL = ROOT / "sql" / "golden_views.sql"

GOLDEN_VIEWS: list[tuple[int, str, str]] = [
    (1, "gq01_user_count", "How many users are in the dataset?"),
    (2, "gq02_may_2025_approved_txn_count", "How many approved transactions in May 2025?"),
    (3, "gq03_may_2025_approved_spend_total", "Total approved spend in May 2025?"),
    (4, "gq04_may_2025_top_merchant", "Top merchant by approved spend in May 2025?"),
    (5, "gq05_techmart_apr_vs_may_2025", "TechMart Online approved spend: Apr vs May 2025?"),
    (6, "gq06_top5_merchants_all_time", "Top 5 merchants by approved spend (all time)?"),
    (7, "gq07_failed_txn_count", "How many transactions have status = failed?"),
    (8, "gq08_high_income_es_user_count", "How many users have income_band = high and country = ES?"),
    (9, "gq09_late_repayment_count", "How many repayments are late?"),
    (10, "gq10_avg_credit_limit_by_income_band", "Average credit_limit by income_band?"),
    (11, "gq11_users_over_credit_limit_30d", "Users over credit_limit (approved spend, last 30 days)?"),
    (12, "gq12_near_duplicate_approved_txns", "Near-duplicate approved transactions (≤10 min apart)?"),
    (13, "gq13_users_late_and_over_limit", "Users with late repayments AND limit breaches?"),
]


def get_database_url() -> str:
    sys.path.insert(0, str(ROOT))
    from app.data import resolve_database_url

    try:
        return resolve_database_url()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


def connect(url: str):
    try:
        import psycopg
    except ImportError as exc:
        print(
            "ERROR: psycopg is required. Run: pip install 'psycopg[binary]>=3.2'",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    from app.data import validate_database_url

    hostname = validate_database_url(url)
    try:
        return psycopg.connect(url, connect_timeout=15)
    except psycopg.OperationalError as exc:
        err = str(exc).lower()
        if "nodename" in err or "servname" in err or "name or service not known" in err:
            hint = (
                f"Cannot resolve host '{hostname}'. "
                "Use the Session pooler URI from Supabase (host like aws-0-….pooler.supabase.com, port 6543), "
                "not the direct db.*.supabase.co host if your network has no IPv6."
            )
        else:
            hint = f"Cannot connect to '{hostname}'. Check password, port, and Supabase project status. Details: {exc}"
        print(f"ERROR: {hint}", file=sys.stderr)
        raise SystemExit(1) from exc


def _sql_statements(path: Path) -> list[str]:
    """Split a .sql file into executable statements (psycopg runs one at a time)."""
    lines: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.split("--", 1)[0].strip()
        if stripped:
            lines.append(stripped)
    return [stmt.strip() for stmt in " ".join(lines).split(";") if stmt.strip()]


def apply_views(conn) -> None:
    statements = _sql_statements(VIEWS_SQL)
    with conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)
    conn.commit()
    print(f"Applied {len(statements)} views from {VIEWS_SQL.relative_to(ROOT)}\n")


def run_view_queries(conn) -> None:
    with conn.cursor() as cur:
        for num, view_name, question in GOLDEN_VIEWS:
            cur.execute(f"SELECT * FROM {view_name}")
            rows = cur.fetchall()
            colnames = [desc[0] for desc in cur.description]

            print(f"--- Q{num}: {question}")
            print(f"    view: {view_name}")
            if not rows:
                print("    (no rows)\n")
                continue
            if len(rows) > 8:
                for row in rows[:3]:
                    parts = [f"{col}={val}" for col, val in zip(colnames, row, strict=True)]
                    print(f"    {', '.join(parts)}")
                print(f"    ... {len(rows) - 6} more rows ...")
                for row in rows[-3:]:
                    parts = [f"{col}={val}" for col, val in zip(colnames, row, strict=True)]
                    print(f"    {', '.join(parts)}")
                print(f"    (total rows: {len(rows)})\n")
            else:
                for row in rows:
                    parts = [f"{col}={val}" for col, val in zip(colnames, row, strict=True)]
                    print(f"    {', '.join(parts)}")
                print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run golden question SQL views on Supabase.")
    parser.add_argument(
        "--apply-views",
        action="store_true",
        help="Execute sql/golden_views.sql before querying (CREATE OR REPLACE VIEW)",
    )
    args = parser.parse_args()

    if args.apply_views and not VIEWS_SQL.is_file():
        print(f"ERROR: Missing {VIEWS_SQL}", file=sys.stderr)
        sys.exit(1)

    url = get_database_url()
    with connect(url) as conn:
        if args.apply_views:
            apply_views(conn)
        run_view_queries(conn)


if __name__ == "__main__":
    main()
