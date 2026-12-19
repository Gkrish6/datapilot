---
name: chart-design
description: Rules for choosing chart types and titling charts so they communicate one clear point.
---
# Chart design

- Trend over time -> line. Compare categories -> bar (sorted). Relationship of two measures -> scatter.
- One message per chart. The title states the takeaway ("EMEA drove the Q3 dip"), not the metric.
- Aggregate in SQL first: at most ~30 points. Sort bars by value unless the axis is ordinal.
- Never plot a table you have not looked at; check the result has the columns you expect.
- File names: lowercase-kebab, descriptive (`revenue-by-month.png`).
