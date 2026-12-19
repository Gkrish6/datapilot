"""Shared state for one session: an in-memory DuckDB plus sandboxed I/O dirs."""
from __future__ import annotations

import re

import duckdb

from .config import Settings
from .sandbox import resolve_inside

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class Workspace:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.settings.output_dir.mkdir(parents=True, exist_ok=True)
        self.db = duckdb.connect(":memory:")
        # Queries must not be able to read arbitrary files (read_csv('/etc/passwd')).
        # load_csv flips this on for one validated path, then off again.
        self.db.execute("SET enable_external_access=false")

    # -- data -----------------------------------------------------------
    def load_csv(self, path: str, table: str) -> str:
        if not _IDENT.match(table):
            raise ValueError("table must be a plain identifier like 'sales'")
        file = resolve_inside(self.settings.data_dir, path)
        if not file.is_file():
            raise FileNotFoundError(f"no such file under data/: {path}")
        # DuckDB cannot re-enable external access once disabled, so a throwaway
        # connection (with file access) reads the CSV and hands rows over as Arrow.
        loader = duckdb.connect(":memory:")
        try:
            arrow = loader.read_csv(str(file)).to_arrow_table()
        finally:
            loader.close()
        self.db.register("_incoming", arrow)
        try:
            self.db.execute(f'CREATE OR REPLACE TABLE "{table}" AS SELECT * FROM _incoming')
        finally:
            self.db.unregister("_incoming")
        rows = self.db.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        return f"loaded {rows} rows into '{table}'"

    def tables(self) -> list[str]:
        return [r[0] for r in self.db.execute("SHOW TABLES").fetchall()]

    def query(self, sql: str):
        """Run a single read-only SELECT. Returns (columns, rows)."""
        stmts = duckdb.extract_statements(sql)
        if len(stmts) != 1 or stmts[0].type != duckdb.StatementType.SELECT:
            raise PermissionError("only a single SELECT statement is allowed")
        cur = self.db.execute(sql)
        cols = [d[0] for d in cur.description]
        return cols, cur.fetchall()
