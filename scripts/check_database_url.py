#!/usr/bin/env python3
"""Validate DATABASE_URL in .env (prints host only; never the password)."""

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
    print(f"DATABASE_URL OK (host: {host})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
