---
name: exploratory-analysis
description: Checklist for profiling a new dataset and spotting data-quality problems before analysis.
---
# Exploratory analysis

Run these in order and stop to report anything surprising:
1. `DESCRIBE` the table; note types that look wrong (dates as strings, numbers as text).
2. Row count and per-column null counts: `SELECT count(*) - count(col) ...`.
3. Duplicate keys: `GROUP BY key HAVING count(*) > 1`.
4. Numeric columns: min, max, avg, median. Negative or zero where impossible = flag.
5. Date columns: min/max, gaps, future dates.
6. Categorical columns: distinct values. Look for case/spelling variants ("EMEA" vs "emea").
Report problems as findings, never silently fix them. Say what the problem would do to the analysis.
