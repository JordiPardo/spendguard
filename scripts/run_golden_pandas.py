#!/usr/bin/env python3
"""
Compute golden questions Q1–Q13 from data/raw CSVs (pandas parity with SQL views).

Requires: python scripts/generate_synthetic_data.py --seed 42

Usage:
  python scripts/run_golden_pandas.py
  python scripts/run_golden_pandas.py --check   # fail if answers differ from seed-42 expected
"""

from __future__ import annotations

import argparse
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw"

MAY_START = pd.Timestamp("2025-05-01", tz="UTC")
MAY_END = pd.Timestamp("2025-06-01", tz="UTC")
APR_START = pd.Timestamp("2025-04-01", tz="UTC")
APR_END = pd.Timestamp("2025-05-01", tz="UTC")

# Expected values for seed 42 (must match sql/golden_views + Supabase)
EXPECTED: dict[str, object] = {
    "q1_user_count": 2000,
    "q2_may_approved_txn_count": 4425,
    "q3_may_approved_spend_total": Decimal("506098.22"),
    "q4_top_merchant": ("TechMart Online", Decimal("454303.49")),
    "q5_techmart_apr": Decimal("4085.30"),
    "q5_techmart_may": Decimal("454303.49"),
    "q6_top5": [
        ("TechMart Online", Decimal("529801.36")),
        ("Apple Store", Decimal("84676.45")),
        ("Netflix", Decimal("83362.63")),
        ("Decathlon", Decimal("82489.16")),
        ("Glovo", Decimal("81491.84")),
    ],
    "q7_failed_txn_count": 2551,
    "q8_high_es_user_count": 49,
    "q9_late_repayment_count": 248,
    "q10_avg_credit_limit": {
        "high": Decimal("5000.00"),
        "low": Decimal("500.00"),
        "mid": Decimal("1500.00"),
    },
    "q11_over_limit_user_count": 30,
    "q12_near_duplicate_pair_count": 50,
    "q13_late_and_over_limit_user_count": 0,
}


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    for name in ("users.csv", "transactions.csv", "repayments.csv"):
        path = DATA_DIR / name
        if not path.is_file():
            print(
                f"ERROR: Missing {path.relative_to(ROOT)}\n"
                "  Run: python scripts/generate_synthetic_data.py --seed 42",
                file=sys.stderr,
            )
            sys.exit(1)

    users = pd.read_csv(DATA_DIR / "users.csv")
    transactions = pd.read_csv(DATA_DIR / "transactions.csv", parse_dates=["ts"])
    repayments = pd.read_csv(DATA_DIR / "repayments.csv")
    if transactions["ts"].dt.tz is None:
        transactions["ts"] = transactions["ts"].dt.tz_localize("UTC")
    return users, transactions, repayments


def money(value: float | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def compute_all(
    users: pd.DataFrame, transactions: pd.DataFrame, repayments: pd.DataFrame
) -> dict[str, object]:
    approved = transactions[transactions["status"] == "approved"]
    may = approved[(approved["ts"] >= MAY_START) & (approved["ts"] < MAY_END)]
    techmart = approved[approved["merchant"] == "TechMart Online"]

    q6 = (
        approved.groupby("merchant", as_index=False)["amount"]
        .sum()
        .sort_values("amount", ascending=False)
        .head(5)
    )

    q10 = (
        users.groupby("income_band", as_index=False)["credit_limit"]
        .mean()
        .assign(avg_credit_limit=lambda d: d["credit_limit"].map(money))
        .sort_values("income_band")
    )

    window_end = approved["ts"].max()
    window_start = window_end - pd.Timedelta(days=30)
    recent = approved[(approved["ts"] >= window_start) & (approved["ts"] <= window_end)]
    spend_30d = recent.groupby("user_id")["amount"].sum()
    limits = users.set_index("user_id")["credit_limit"]
    q11 = spend_30d[spend_30d > limits.reindex(spend_30d.index)].sort_values(ascending=False)

    dupes = approved.merge(approved, on=["user_id", "merchant", "amount"], suffixes=("_1", "_2"))
    dupes = dupes[dupes["ts_1"] < dupes["ts_2"]]
    dupes["minutes_apart"] = (dupes["ts_2"] - dupes["ts_1"]).dt.total_seconds() / 60
    dupes = dupes[(dupes["minutes_apart"] > 0) & (dupes["minutes_apart"] <= 10)]

    late_users = set(repayments.loc[repayments["status"] == "late", "user_id"].unique())
    q13_users = sorted(late_users & set(q11.index))

    return {
        "q1_user_count": len(users),
        "q2_may_approved_txn_count": len(may),
        "q3_may_approved_spend_total": money(may["amount"].sum()),
        "q4_top_merchant": (
            may.groupby("merchant")["amount"].sum().idxmax(),
            money(may.groupby("merchant")["amount"].sum().max()),
        ),
        "q5_techmart_apr": money(
            techmart[(techmart["ts"] >= APR_START) & (techmart["ts"] < APR_END)]["amount"].sum()
        ),
        "q5_techmart_may": money(
            techmart[(techmart["ts"] >= MAY_START) & (techmart["ts"] < MAY_END)]["amount"].sum()
        ),
        "q6_top5": [
            (row.merchant, money(row.amount))
            for row in q6.itertuples(index=False)
        ],
        "q7_failed_txn_count": int((transactions["status"] == "failed").sum()),
        "q8_high_es_user_count": int(
            ((users["income_band"] == "high") & (users["country"] == "ES")).sum()
        ),
        "q9_late_repayment_count": int((repayments["status"] == "late").sum()),
        "q10_avg_credit_limit": {
            row.income_band: row.avg_credit_limit for row in q10.itertuples(index=False)
        },
        "q11_over_limit_user_count": len(q11),
        "q11_top3": list(q11.head(3).items()),
        "q12_near_duplicate_pair_count": len(dupes),
        "q13_late_and_over_limit_user_count": len(q13_users),
        "q13_user_ids": q13_users,
    }


def print_results(results: dict[str, object]) -> None:
    print("Pandas answers from data/raw/ (seed 42)\n")

    print("--- Q1: How many users are in the dataset?")
    print(f"    user_count={results['q1_user_count']}\n")

    print("--- Q2: How many approved transactions in May 2025?")
    print(f"    approved_txn_count={results['q2_may_approved_txn_count']}\n")

    print("--- Q3: Total approved spend in May 2025?")
    print(f"    approved_spend_total={results['q3_may_approved_spend_total']}\n")

    merchant, spend = results["q4_top_merchant"]
    print("--- Q4: Top merchant by approved spend in May 2025?")
    print(f"    merchant={merchant}, approved_spend_total={spend}\n")

    print("--- Q5: TechMart Online approved spend: Apr vs May 2025?")
    print(
        f"    april_2025_approved_spend={results['q5_techmart_apr']}, "
        f"may_2025_approved_spend={results['q5_techmart_may']}\n"
    )

    print("--- Q6: Top 5 merchants by approved spend (all time)?")
    for merchant, spend in results["q6_top5"]:
        print(f"    merchant={merchant}, approved_spend_total={spend}")
    print()

    print("--- Q7: How many transactions have status = failed?")
    print(f"    failed_txn_count={results['q7_failed_txn_count']}\n")

    print("--- Q8: How many users have income_band = high and country = ES?")
    print(f"    user_count={results['q8_high_es_user_count']}\n")

    print("--- Q9: How many repayments are late?")
    print(f"    late_repayment_count={results['q9_late_repayment_count']}\n")

    print("--- Q10: Average credit_limit by income_band?")
    for band in ("high", "low", "mid"):
        avg = results["q10_avg_credit_limit"][band]
        print(f"    income_band={band}, avg_credit_limit={avg}")
    print()

    print("--- Q11: Users over credit_limit (approved spend, last 30 days)?")
    print(f"    over_limit_user_count={results['q11_over_limit_user_count']}")
    for user_id, spend in results["q11_top3"]:
        print(f"    user_id={user_id}, approved_spend_30d={money(spend)}")
    print()

    print("--- Q12: Near-duplicate approved transactions (≤10 min apart)?")
    print(f"    near_duplicate_pair_count={results['q12_near_duplicate_pair_count']}\n")

    print("--- Q13: Users with late repayments AND limit breaches?")
    print(f"    user_count={results['q13_late_and_over_limit_user_count']}")
    if results["q13_user_ids"]:
        for user_id in results["q13_user_ids"]:
            print(f"    user_id={user_id}")
    print()


def check_parity(results: dict[str, object]) -> bool:
    ok = True
    for key, expected in EXPECTED.items():
        if results[key] != expected:
            print(f"MISMATCH {key}: pandas={results[key]!r} expected={expected!r}", file=sys.stderr)
            ok = False
    if ok:
        print("Parity check: pandas matches seed-42 SQL expected values.")
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute golden questions Q1–Q13 from CSVs (pandas)."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify results match seed-42 SQL expected values",
    )
    args = parser.parse_args()

    users, transactions, repayments = load_data()
    results = compute_all(users, transactions, repayments)
    print_results(results)

    if args.check:
        sys.exit(0 if check_parity(results) else 1)


if __name__ == "__main__":
    main()
