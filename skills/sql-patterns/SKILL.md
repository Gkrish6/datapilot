---
name: sql-patterns
description: DuckDB SQL recipes for period-over-period change, top-N, shares, and reconciliation checks.
---
# SQL patterns (DuckDB)

- Monthly rollup: `date_trunc('month', order_date) AS month`.
- Period-over-period: `sum(x) - lag(sum(x)) OVER (ORDER BY month)` over a monthly CTE.
- Share of total: `sum(x) / sum(sum(x)) OVER ()`.
- Top-N per group: `QUALIFY row_number() OVER (PARTITION BY g ORDER BY x DESC) <= N`.
- Contribution to a change: compute per-segment delta between periods, then order by delta.
- Always reconcile: segment sums must equal the grand total; if not, find out why.
- Quote the exact SQL in your answer. Never report a number you did not query.
