#!/usr/bin/env python3
"""
Generate synthetic SpendGuard datasets for Week 1.

Outputs (under data/raw/):
  - users.csv
  - transactions.csv
  - repayments.csv
  - data_dictionary.md

Planted stories (for demos and golden questions):
  - ~30 users exceed credit limit in the last 30 days
  - Merchant "TechMart Online" spikes in May 2025
  - ~50 near-duplicate transactions (same user, merchant, amount within 10 minutes)
  - ~100 users with late repayments
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw"

COUNTRIES = ["ES", "FR", "DE", "IT", "PT", "NL"]
INCOME_BANDS = ["low", "mid", "high"]
LIMIT_BY_BAND = {"low": 500.0, "mid": 1500.0, "high": 5000.0}

MERCHANTS = [
    ("Mercadona", "5411"),
    ("Amazon EU", "5399"),
    ("Uber", "4121"),
    ("Netflix", "4899"),
    ("Spotify", "4899"),
    ("El Corte Ingles", "5311"),
    ("Zara", "5651"),
    ("Starbucks", "5814"),
    ("Booking.com", "4722"),
    ("TechMart Online", "5732"),
    ("Bolt", "4121"),
    ("Glovo", "5812"),
    ("Decathlon", "5941"),
    ("IKEA", "5712"),
    ("Apple Store", "5732"),
]

SPIKE_MERCHANT = "TechMart Online"
SPIKE_MONTH_START = date(2025, 5, 1)
SPIKE_MONTH_END = date(2025, 5, 31)


def new_id(prefix: str, rng: np.random.Generator) -> str:
    return f"{prefix}_{rng.integers(0, 16**12):012x}"


def generate_users(fake: Faker, rng: np.random.Generator, n_users: int) -> pd.DataFrame:
    rows = []
    start = date(2023, 1, 1)
    end = date(2025, 4, 1)

    for _ in range(n_users):
        band = rng.choice(INCOME_BANDS, p=[0.45, 0.40, 0.15])
        rows.append(
            {
                "user_id": new_id("usr", rng),
                "signup_date": fake.date_between(start_date=start, end_date=end),
                "country": rng.choice(COUNTRIES),
                "income_band": band,
                "credit_limit": LIMIT_BY_BAND[band],
            }
        )

    return pd.DataFrame(rows)


def random_merchant(rng: np.random.Generator) -> tuple[str, str]:
    idx = rng.integers(0, len(MERCHANTS))
    return MERCHANTS[idx]


def generate_transactions(
    users: pd.DataFrame,
    rng: np.random.Generator,
    n_transactions: int,
    over_limit_user_ids: set[str],
    duplicate_pairs_target: int,
) -> pd.DataFrame:
    user_ids = users["user_id"].tolist()
    weights = rng.dirichlet(np.ones(len(user_ids)) * 1.2)
    chosen_users = rng.choice(user_ids, size=n_transactions, p=weights)

    start_ts = datetime(2024, 1, 1)
    end_ts = datetime(2025, 6, 30, 23, 59, 59)
    span_seconds = int((end_ts - start_ts).total_seconds())

    rows = []
    for user_id in chosen_users:
        merchant, mcc = random_merchant(rng)
        ts = start_ts + timedelta(seconds=int(rng.integers(0, span_seconds)))
        amount = round(float(rng.lognormal(mean=2.8, sigma=0.9)), 2)
        amount = max(1.0, min(amount, 2500.0))
        status = rng.choice(["approved", "failed", "reversed"], p=[0.93, 0.05, 0.02])
        rows.append(
            {
                "transaction_id": new_id("txn", rng),
                "user_id": user_id,
                "ts": ts.isoformat(sep=" "),
                "amount": amount,
                "merchant": merchant,
                "mcc": mcc,
                "status": status,
                "currency": "EUR",
            }
        )

    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["ts"])

    # --- Planted story: May spike at TechMart Online ---
    spike_mask = (df["ts"] >= pd.Timestamp(SPIKE_MONTH_START)) & (
        df["ts"] <= pd.Timestamp(SPIKE_MONTH_END)
    )
    spike_idx = df[spike_mask].sample(frac=0.15, random_state=42).index
    extra_spike_rows = []
    for _ in range(1800):
        user_id = rng.choice(user_ids)
        day = SPIKE_MONTH_START + timedelta(days=int(rng.integers(0, 30)))
        hour = int(rng.integers(8, 22))
        ts = datetime.combine(day, datetime.min.time()) + timedelta(hours=hour)
        amount = round(float(rng.uniform(40, 450)), 2)
        extra_spike_rows.append(
            {
                "transaction_id": new_id("txn", rng),
                "user_id": user_id,
                "ts": ts,
                "amount": amount,
                "merchant": SPIKE_MERCHANT,
                "mcc": "5732",
                "status": "approved",
                "currency": "EUR",
            }
        )
    df.loc[spike_idx, "merchant"] = SPIKE_MERCHANT
    df.loc[spike_idx, "mcc"] = "5732"
    df = pd.concat([df, pd.DataFrame(extra_spike_rows)], ignore_index=True)

    # --- Planted story: users over limit (last 30 days window) ---
    window_end = df["ts"].max()
    window_start = window_end - timedelta(days=30)
    recent = df[(df["ts"] >= window_start) & (df["status"] == "approved")]

    for user_id in sorted(over_limit_user_ids):
        user_limit = float(users.loc[users["user_id"] == user_id, "credit_limit"].iloc[0])
        current_spend = float(
            recent.loc[recent["user_id"] == user_id, "amount"].sum()
        )
        gap = user_limit + float(rng.uniform(80, 900))
        needed = max(gap - current_spend, 120.0)
        n_bumps = int(rng.integers(2, 6))
        for _ in range(n_bumps):
            bump_ts = window_start + timedelta(
                seconds=int(rng.integers(0, int((window_end - window_start).total_seconds())))
            )
            merchant, mcc = random_merchant(rng)
            rows_bump = {
                "transaction_id": new_id("txn", rng),
                "user_id": user_id,
                "ts": bump_ts,
                "amount": round(needed / n_bumps, 2),
                "merchant": merchant,
                "mcc": mcc,
                "status": "approved",
                "currency": "EUR",
            }
            df = pd.concat([df, pd.DataFrame([rows_bump])], ignore_index=True)

    # --- Planted story: near-duplicate transactions ---
    approved = df[df["status"] == "approved"].copy()
    duplicate_seed = approved.sample(n=duplicate_pairs_target, random_state=43)
    dup_rows = []
    for _, row in duplicate_seed.iterrows():
        dup_ts = row["ts"] + timedelta(minutes=int(rng.integers(2, 9)))
        dup_rows.append(
            {
                "transaction_id": new_id("txn", rng),
                "user_id": row["user_id"],
                "ts": dup_ts,
                "amount": row["amount"],
                "merchant": row["merchant"],
                "mcc": row["mcc"],
                "status": "approved",
                "currency": "EUR",
            }
        )
    df = pd.concat([df, pd.DataFrame(dup_rows)], ignore_index=True)

    df = df.sort_values("ts").reset_index(drop=True)
    df["ts"] = df["ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return df


def generate_repayments(
    users: pd.DataFrame,
    rng: np.random.Generator,
    late_user_ids: set[str],
) -> pd.DataFrame:
    rows = []
    for _, user in users.iterrows():
        n_loans = int(rng.integers(1, 5))
        for _ in range(n_loans):
            due = date(2024, 1, 1) + timedelta(days=int(rng.integers(0, 540)))
            amount = round(float(rng.uniform(50, 800)), 2)
            user_id = user["user_id"]

            if user_id in late_user_ids:
                status = "late"
                paid_date = due + timedelta(days=int(rng.integers(5, 45)))
            else:
                if rng.random() < 0.08:
                    status = "missed"
                    paid_date = None
                else:
                    status = "paid"
                    paid_date = due + timedelta(days=int(rng.integers(0, 3)))

            rows.append(
                {
                    "repayment_id": new_id("rep", rng),
                    "user_id": user_id,
                    "due_date": due.isoformat(),
                    "paid_date": paid_date.isoformat() if paid_date else "",
                    "amount": amount,
                    "status": status,
                }
            )

    return pd.DataFrame(rows)


def write_data_dictionary(path: Path, users: pd.DataFrame, txns: pd.DataFrame, reps: pd.DataFrame) -> None:
    content = f"""# SpendGuard data dictionary (Week 1)

Synthetic data only — not real customers or bank data.

## users.csv ({len(users):,} rows)

| Column | Type | Description |
|--------|------|-------------|
| user_id | string | Primary key |
| signup_date | date | Account opening |
| country | string | ISO-like country code (ES, FR, …) |
| income_band | string | low / mid / high |
| credit_limit | decimal | Monthly-style spend cap for anomaly rules |

## transactions.csv ({len(txns):,} rows)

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

## repayments.csv ({len(reps):,} rows)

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
"""
    path.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SpendGuard synthetic CSVs")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--users", type=int, default=2000)
    parser.add_argument("--transactions", type=int, default=50000)
    parser.add_argument("--over-limit-users", type=int, default=30)
    parser.add_argument("--duplicate-pairs", type=int, default=50)
    parser.add_argument("--late-users", type=int, default=100)
    args = parser.parse_args()

    fake = Faker("es_ES")
    Faker.seed(args.seed)
    rng = np.random.default_rng(args.seed)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating users...")
    users = generate_users(fake, rng, args.users)

    over_limit_ids = set(users.sample(args.over_limit_users, random_state=args.seed)["user_id"])
    late_user_ids = set(
        users.sample(args.late_users, random_state=args.seed + 1)["user_id"]
    )

    print("Generating transactions (this may take a minute)...")
    transactions = generate_transactions(
        users,
        rng,
        n_transactions=args.transactions,
        over_limit_user_ids=over_limit_ids,
        duplicate_pairs_target=args.duplicate_pairs,
    )

    print("Generating repayments...")
    repayments = generate_repayments(users, rng, late_user_ids)

    users.to_csv(OUT_DIR / "users.csv", index=False)
    transactions.to_csv(OUT_DIR / "transactions.csv", index=False)
    repayments.to_csv(OUT_DIR / "repayments.csv", index=False)
    write_data_dictionary(OUT_DIR / "data_dictionary.md", users, transactions, repayments)

    print("\nDone.")
    print(f"  users:        {len(users):,} -> {OUT_DIR / 'users.csv'}")
    print(f"  transactions: {len(transactions):,} -> {OUT_DIR / 'transactions.csv'}")
    print(f"  repayments:   {len(repayments):,} -> {OUT_DIR / 'repayments.csv'}")
    print(f"  dictionary:   {OUT_DIR / 'data_dictionary.md'}")
    print("\nPlanted cohorts:")
    print(f"  over-limit users (sample): {len(over_limit_ids)}")
    print(f"  late repayment users:      {len(late_user_ids)}")


if __name__ == "__main__":
    main()
