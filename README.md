# UPI Money Mule Account Detector

An account that receives payments from many senders and quickly moves them on can resemble a busy merchant. This project compares two explainable account scores on a generated, 30-day UPI-style ledger with labelled mules, merchants, salary spenders and ordinary accounts.

**50 of 50 simulated mules detected. False positives fell from 40 merchants to 0.** Both versions used a cutoff of 70. Version 2 added amount mirroring and redistributed the weights. The data generator deliberately separates mule forwarding from merchant settlement, so these results apply to this exercise.

![Account-level relationships between sender count and debit-to-credit ratio](docs/account_features.png)

## What the score measures

| Signal | Why it matters | V1 points | V2 points |
|---|---|---:|---:|
| At least 15 distinct senders | Funds arrive from many counterparties | 30 | 25 |
| Outflow / inflow ≥ 0.8 | Most received value leaves the account | 25 | 15 |
| Median time since the preceding credit ≤ 24 hours | Outgoing payments follow credits quickly | 30 | 20 |
| Median debit / preceding credit from 0.8 to 1.0 inclusive | Debits resemble individual credits in size | 0 | 25 |
| Account age ≤ 90 days at observation start | A recently opened account adds context | 15 | 15 |

The scorer uses only transaction features and account age. The `role` and `is_mule` columns are joined back for evaluation. Payments pair with the latest strictly earlier credit to the same account. This is a timing and amount proxy. Actual fund tracing would require more evidence.

## Run

From this repository, using Python 3.10+ in a virtual environment, run the following commands.

```bash
python -m pip install -r requirements.txt
python generate_data.py --seed 42
python detect_mules.py
python -m unittest discover -s tests
```

The generator produces `outputs/accounts.csv` and `outputs/transactions.csv`. The detector writes per-account signals and scores to `outputs/mule_scores.csv`, metrics by role to `outputs/evaluation.csv`, and the feature chart to `outputs/account_features.png`. All counterparties are synthetic. The ledger uses INR amounts and Asia/Kolkata timestamps.

The findings explain why the median measured hold time was shorter for merchants than for mules. [Results and limitations](FINDINGS.md)
