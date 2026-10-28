# When a merchant looks like a mule

The seed-42 exercise generated **1,000 accounts and 32,431 transactions** over 30 days. It included 50 mules, 40 merchants, 100 salary spenders and 810 ordinary accounts. Mules generally forward most of an individual credit. Merchants settle a week's takings together. Salary spenders send a large share of their pay onward but receive money from few sources.

| Score at cutoff 70 | Flagged | True positives | False positives | Misses | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| V1 | 90 | 50 | 40 | 0 | 55.56% | 100% |
| V2 | 50 | 50 | 0 | 0 | 100% | 100% |

All 40 V1 false positives were merchants. Neither version flagged an ordinary account or a salary spender in this run.

| Role | Median distinct senders | Median out / in | Median hold (hours) | Median debit / preceding credit |
|---|---:|---:|---:|---:|
| Merchant | 187 | 0.86 | 2.84 | 41.79 |
| Mule | 42 | 0.91 | 7.89 | 0.91 |
| Salary spender | 2.5 | 0.91 | 166.41 | 0.02 |
| Ordinary | 3 | 0.55 | 154.86 | 0.23 |

Each column summarises account-level features within a role. A merchant's weekly settlement often comes shortly after a customer payment simply because payments arrive all day. That produced a shorter measured hold time for merchants than for mules. The settlement size told a different story. The typical merchant debit was around 42 times the preceding credit. For mules the ratio was 0.91.

V2 gave amount mirroring 25 points and reduced the weights for the common signals. The average merchant score fell from 85 to 60, below the review cutoff. This comparison measures the combined feature and weight change.

![Sender concentration and debit-to-credit ratios by simulated role](docs/account_features.png)

## Limits of the exercise

The simulation defines both the roles and the payment patterns. Perfect V2 precision and recall on this cohort establish that the score distinguishes those generated patterns. A real evaluation would need independent labels, a later time period and merchants with different settlement schedules. The preceding credit can also be unrelated to a debit, especially in active accounts.

Account alerts support review. The score alone cannot establish that funds were stolen or that an account holder acted knowingly.
