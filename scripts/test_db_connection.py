#!/usr/bin/env python3
"""Test Supabase Postgres connection (prints host only, never password)."""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.data import resolve_database_url  # noqa: E402


def main() -> int:
    try:
        url = resolve_database_url()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    host = urlparse(url).hostname
    user = urlparse(url).username
    port = urlparse(url).port
    print(f"Connecting to {host}:{port} as {user} …")

    try:
        import psycopg
    except ImportError:
        print("ERROR: pip install 'psycopg[binary]>=3.2'", file=sys.stderr)
        return 1

    try:
        with psycopg.connect(url, connect_timeout=15) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM users")
                n = cur.fetchone()[0]
        print(f"SUCCESS — connected. users table has {n} rows.")
        return 0
    except psycopg.OperationalError as exc:
        err = str(exc).lower()
        print(f"FAILED: {exc}", file=sys.stderr)
        if "password authentication failed" in err:
            print(
                "\nThe host is reachable but the password is wrong.\n"
                "1. Supabase → Project Settings → Database → Reset database password\n"
                "2. Connection string → URI → Session pooler → copy full URI\n"
                "3. Paste into .env as one line with single quotes:\n"
                "   DATABASE_URL='postgresql://postgres.REF:NEW_PASSWORD@aws-0-….pooler.supabase.com:6543/postgres'\n"
                "4. Save .env, then: unset DATABASE_URL && ./run_golden.sh\n",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
