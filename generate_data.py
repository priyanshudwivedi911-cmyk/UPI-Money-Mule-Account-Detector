"""Create a labelled UPI-style exercise with legitimate lookalike accounts."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
START = pd.Timestamp("2026-01-01", tz="Asia/Kolkata")
DAYS = 30


def generate(seed=42):
    rng = np.random.default_rng(seed)
    roles = rng.permutation(["mule"] * 50 + ["merchant"] * 40 + ["spender"] * 100 + ["normal"] * 810)
    new_mules = (roles == "mule") & (rng.random(len(roles)) < 0.7)
    age = np.where(new_mules, rng.integers(5, 90, len(roles)), rng.integers(60, 3000, len(roles)))
    accounts = pd.DataFrame({"account_id": [f"A{i:04d}" for i in range(len(roles))],
                             "account_age_days": age, "role": roles, "is_mule": (roles == "mule").astype(int)})
    rows = []

    def add(hour, sender, receiver, amount):
        rows.append((START + pd.Timedelta(seconds=round(hour * 3600)), sender, receiver, round(amount, 2)))

    def party(low, high):
        return f"P{rng.integers(low, high):07d}"

    for acc, _, role, _ in accounts.itertuples(index=False, name=None):
        if role in ("normal", "spender"):
            salary = rng.uniform(20_000, 80_000)
            add(34, party(1, 50), acc, salary)
            if role == "spender":
                add(34 + rng.uniform(2, 20), acc, party(100, 600), salary * rng.uniform(0.85, 0.95))
            for _ in range(rng.integers(10, 30)):
                value = rng.uniform(100, 3000) if role == "normal" else rng.uniform(50, 300)
                add(rng.uniform(35, DAYS * 24 - 1), acc, party(1000, 1300), value)
            for _ in range(rng.integers(0, 5)):
                add(rng.uniform(0, DAYS * 24 - 1), party(2000, 8000), acc, rng.uniform(200, 5000))
        elif role == "merchant":
            credits = []
            for _ in range(rng.integers(100, 300)):
                hour, value = rng.uniform(0, DAYS * 24 - 1), rng.uniform(50, 2000)
                credits.append((hour, value))
                add(hour, party(10_000, 30_000), acc, value)
            destination = party(30_000, 40_000)
            for week in range(4):
                end = 168 * (week + 1)
                settled = sum(v for h, v in credits if end - 168 <= h < end)
                if settled:
                    add(end, acc, destination, settled * rng.uniform(0.87, 0.97))
        else:
            collectors = [party(40_000, 40_020) for _ in range(rng.integers(1, 4))]
            for _ in range(rng.integers(20, 60)):
                hour, value = rng.uniform(0, DAYS * 24 - 37), rng.uniform(2000, 20_000)
                add(hour, party(50_000, 150_000), acc, value)
                add(hour + rng.uniform(0.5, 36), acc, rng.choice(collectors), value * rng.uniform(0.85, 0.98))
    tx = pd.DataFrame(rows, columns=["timestamp", "sender", "receiver", "amount"]).sort_values("timestamp", kind="stable")
    tx.insert(0, "txn_id", [f"T{i:07d}" for i in range(len(tx))])
    return accounts, tx


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    accounts, tx = generate(args.seed)
    args.output.mkdir(parents=True, exist_ok=True)
    accounts.to_csv(args.output / "accounts.csv", index=False)
    tx.to_csv(args.output / "transactions.csv", index=False)
    print(f"{len(accounts):,} accounts, {len(tx):,} transactions, {accounts.is_mule.sum()} labelled mules")
