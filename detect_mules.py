"""Compare two transparent, account-level mule scores on generated transactions."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent


def features(accounts, tx):
    base = accounts[["account_id", "account_age_days"]].set_index("account_id")
    if not base.index.is_unique:
        raise ValueError("Account IDs must be unique.")
    incoming = tx[tx.receiver.isin(base.index)].rename(columns={"receiver": "account_id"})
    outgoing = tx[tx.sender.isin(base.index)].rename(columns={"sender": "account_id"})
    credits = incoming.groupby("account_id").agg(inbound_count=("txn_id", "size"), total_in=("amount", "sum"),
                                                 unique_senders=("sender", "nunique"))
    debits = outgoing.groupby("account_id").agg(outbound_count=("txn_id", "size"), total_out=("amount", "sum"))
    left = outgoing[["account_id", "timestamp", "amount"]].sort_values("timestamp", kind="stable")
    right = incoming[["account_id", "timestamp", "amount"]].rename(columns={"timestamp": "credit_at", "amount": "credit"})
    pairs = pd.merge_asof(left, right.sort_values("credit_at", kind="stable"),
                          left_on="timestamp", right_on="credit_at", by="account_id", direction="backward",
                          allow_exact_matches=False)
    pairs["hours"] = (pairs.timestamp - pairs.credit_at).dt.total_seconds() / 3600
    pairs["mirror"] = pairs.amount.div(pairs.credit.where(pairs.credit > 0))
    timing = pairs.groupby("account_id").agg(median_hold_hours=("hours", "median"), median_mirror_ratio=("mirror", "median"))
    result = base.join([credits, debits, timing])
    for col in ["inbound_count", "total_in", "unique_senders", "outbound_count", "total_out"]:
        result[col] = result[col].fillna(0)
    result["pass_through_ratio"] = result.total_out.div(result.total_in.where(result.total_in > 0))
    return result


def score(feat):
    signals = pd.DataFrame({
        "many_senders": feat.unique_senders.ge(15),
        "high_outflow": feat.pass_through_ratio.ge(0.8),
        "short_hold": feat.median_hold_hours.le(24),
        "mirrored_amount": feat.median_mirror_ratio.between(0.8, 1),
        "new_account": feat.account_age_days.le(90),
    }, index=feat.index)
    weights = {"v1": [30, 25, 30, 0, 15], "v2": [25, 15, 20, 25, 15]}
    result = feat.join(signals)
    for version, values in weights.items():
        result[version] = signals.to_numpy(dtype=int) @ np.array(values)
        result["flagged_" + version] = result[version].ge(70)
    return result


def evaluate(scored, labels):
    report = scored.join(labels.set_index("account_id")[["role", "is_mule"]], validate="one_to_one")
    rows = []
    for version in ("v1", "v2"):
        for group, frame in [("all", report), *report.groupby("role")]:
            flagged = frame["flagged_" + version]
            mule = frame.is_mule.eq(1)
            tp, fp, fn = int((flagged & mule).sum()), int((flagged & ~mule).sum()), int((~flagged & mule).sum())
            rows.append(dict(version=version, group=group, accounts=len(frame), flagged=int(flagged.sum()),
                             tp=tp, fp=fp, fn=fn, tn=int((~flagged & ~mule).sum()),
                             precision=tp/(tp+fp) if tp+fp else np.nan, recall=tp/(tp+fn) if tp+fn else np.nan,
                             mean_score=frame[version].mean()))
    return report, pd.DataFrame(rows)


def chart(report, path):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for role, color in {"normal": "#99a4aa", "spender": "#47828b", "merchant": "#d19536", "mule": "#ab4154"}.items():
        g = report[report.role == role]
        ax.scatter(g.unique_senders, g.median_mirror_ratio, label=role, alpha=0.65, s=18, color=color)
    ax.axhspan(0.8, 1, color="#abcdaf", alpha=0.2)
    ax.set_yscale("log")
    ax.set(xlabel="Distinct senders in 30 days", ylabel="Median debit / preceding credit (log scale)",
           title="Weekly settlements and near-matching debits")
    ax.legend(frameon=False, ncol=2)
    ax.spines[["right", "top"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    accounts = pd.read_csv(args.output / "accounts.csv")
    tx = pd.read_csv(args.output / "transactions.csv", parse_dates=["timestamp"])
    scored = score(features(accounts, tx))
    scored.sort_values("v2", ascending=False, kind="stable").to_csv(args.output / "mule_scores.csv")
    report, metrics = evaluate(scored, accounts)
    metrics.to_csv(args.output / "evaluation.csv", index=False)
    chart(report, args.output / "account_features.png")
    print(metrics.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
