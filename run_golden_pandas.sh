#!/usr/bin/env bash
# Pandas parity for golden Q1–Q10 (no Supabase needed):
#   cd ~/Desktop/Projects/spendguard && ./run_golden_pandas.sh
#   ./run_golden_pandas.sh --check

set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -d .venv ]]; then
  echo "ERROR: Missing .venv — run: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt" >&2
  exit 1
fi

source .venv/bin/activate
python3 scripts/run_golden_pandas.py "$@"
