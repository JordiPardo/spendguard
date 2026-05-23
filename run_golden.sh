#!/usr/bin/env bash
# Run golden views from any new terminal with one command:
#   cd ~/Desktop/Projects/spendguard && ./run_golden.sh
# First time: edit .env and set your real password in DATABASE_URL.

set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -f .env ]]; then
  echo "ERROR: Missing .env — copy .env.example to .env and set DATABASE_URL." >&2
  exit 1
fi

if [[ ! -d .venv ]]; then
  echo "ERROR: Missing .venv — run: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt" >&2
  exit 1
fi

source .venv/bin/activate
# Load .env via Python (zsh breaks URLs when passwords contain "!")
export DATABASE_URL="$(
  .venv/bin/python3 -c 'import sys; sys.path.insert(0, "."); from app.data import resolve_database_url; print(resolve_database_url())'
)" || exit 1
.venv/bin/python3 scripts/check_database_url.py || exit 1
.venv/bin/python3 scripts/run_golden_views.py "$@"
