"""Builds the tool set for a session.

Tools are plain functions wrapped with @beta_tool (schema comes from type hints +
docstring). They close over a Workspace, so each session gets isolated state.
Every tool returns a *string* and never raises: errors come back as text so the
model can read them and recover (that is the whole point of an agent loop).
"""
from __future__ import annotations

import functools
from pathlib import Path
from typing import Callable

from anthropic import beta_tool

from ..sandbox import resolve_inside
from ..skills import SkillLibrary
from ..workspace import Workspace


def _safe(fn: Callable[..., str]) -> Callable[..., str]:
    @functools.wraps(fn)
    def wrapper(*a, **kw) -> str:
        try:
            return fn(*a, **kw)
        except Exception as e:  # noqa: BLE001 - deliberate: surface to the model
            return f"ERROR ({type(e).__name__}): {e}"

    return wrapper


def _table(cols, rows, max_rows: int, max_chars: int) -> str:
    shown = rows[:max_rows]
    lines = [" | ".join(cols)] + [" | ".join("" if v is None else str(v) for v in r) for r in shown]
    out = "\n".join(lines)
    if len(rows) > max_rows:
        out += f"\n... {len(rows) - max_rows} more rows truncated (add LIMIT / aggregate)"
    if len(out) > max_chars:
        out = out[:max_chars] + "\n... output truncated"
    return out


def build_tools(ws: Workspace, skills: SkillLibrary) -> dict[str, Callable]:
    s = ws.settings

    @beta_tool
    @_safe
    def list_data_files() -> str:
        """List CSV files available to load from the data directory."""
        files = sorted(p.name for p in Path(s.data_dir).glob("*.csv"))
        return "\n".join(files) or "(no csv files)"

    @beta_tool
    @_safe
    def load_csv(path: str, table: str) -> str:
        """Load a CSV from the data directory into an in-memory table.

        Args:
            path: File name relative to the data directory, e.g. sales.csv.
            table: Name for the new table (letters, digits, underscores).
        """
        return ws.load_csv(path, table)

    @beta_tool
    @_safe
    def describe_table(table: str) -> str:
        """Show column names, types and row count for a loaded table.

        Args:
            table: Name of a loaded table.
        """
        if table not in ws.tables():
            return f"unknown table '{table}'. Loaded: {ws.tables()}"
        cols, rows = ws.query(f'DESCRIBE "{table}"')
        n = ws.query(f'SELECT count(*) FROM "{table}"')[1][0][0]
        return f"{n} rows\n" + _table(cols, rows, s.max_result_rows, s.max_result_chars)

    @beta_tool
    @_safe
    def run_sql(query: str) -> str:
        """Run ONE read-only SELECT (DuckDB dialect) against loaded tables.

        Args:
            query: A single SELECT statement. Aggregate rather than dumping rows.
        """
        cols, rows = ws.query(query)
        return _table(cols, rows, s.max_result_rows, s.max_result_chars)

    @beta_tool
    @_safe
    def make_chart(sql: str, kind: str, x: str, y: str, title: str, filename: str) -> str:
        """Render a chart from a SQL result and save it as a PNG in the outputs directory.

        Args:
            sql: A SELECT whose result contains the x and y columns.
            kind: One of "line", "bar", "scatter".
            x: Column for the x axis.
            y: Column for the y axis.
            title: Chart title (state the takeaway, not just the metric).
            filename: Output file name ending in .png.
        """
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        if kind not in {"line", "bar", "scatter"}:
            return "kind must be line, bar or scatter"
        cols, rows = ws.query(sql)
        if x not in cols or y not in cols:
            return f"columns {x!r}/{y!r} not in result columns {cols}"
        xs, ys = [r[cols.index(x)] for r in rows], [r[cols.index(y)] for r in rows]
        out = resolve_inside(s.output_dir, filename)
        fig, ax = plt.subplots(figsize=(8, 4.5))
        {"line": ax.plot, "bar": ax.bar, "scatter": ax.scatter}[kind](xs, ys)
        ax.set_title(title)
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.spines[["top", "right"]].set_visible(False)
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(out, dpi=150)
        plt.close(fig)
        return f"saved {out.name} ({len(xs)} points)"

    @beta_tool
    @_safe
    def write_report(filename: str, markdown: str) -> str:
        """Save the final report as a markdown file in the outputs directory.

        Args:
            filename: File name ending in .md.
            markdown: Full report content. Reference charts as ![alt](chart.png).
        """
        if not filename.endswith(".md"):
            return "filename must end with .md"
        out = resolve_inside(s.output_dir, filename)
        out.write_text(markdown, encoding="utf-8")
        return f"wrote {out.name} ({len(markdown)} chars)"

    @beta_tool
    @_safe
    def load_skill(name: str) -> str:
        """Load the full instructions of a skill. Call this BEFORE starting work a skill covers.

        Args:
            name: Skill name from the available-skills list.
        """
        return skills.load(name)

    tools = [list_data_files, load_csv, describe_table, run_sql, make_chart, write_report, load_skill]
    return {t.name: t for t in tools}
