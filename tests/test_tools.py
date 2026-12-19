"""Offline tests: no API key needed. These cover the parts that must be deterministic."""
import pytest

from datapilot.config import Settings
from datapilot.sandbox import SandboxError, resolve_inside
from datapilot.skills import SkillLibrary
from datapilot.tools import build_tools
from datapilot.workspace import Workspace
from datapilot.agents.registry import load_agents


@pytest.fixture
def env(tmp_path):
    s = Settings(output_dir=tmp_path / "out")
    ws = Workspace(s)
    tools = build_tools(ws, SkillLibrary(s.skills_dir))
    return ws, tools


def call(tools, name, **kw):
    return tools[name].call(kw)


def test_load_and_query(env):
    ws, tools = env
    assert "loaded" in call(tools, "load_csv", path="sales.csv", table="sales")
    out = call(tools, "run_sql", query="SELECT region, count(*) n FROM sales GROUP BY 1 ORDER BY 1")
    assert "EMEA" in out


@pytest.mark.parametrize("q", [
    "DROP TABLE sales", "SELECT 1; SELECT 2", "COPY sales TO '/tmp/x.csv'",
    "SELECT * FROM read_csv('/etc/passwd')",
])
def test_sql_guard(env, q):
    ws, tools = env
    call(tools, "load_csv", path="sales.csv", table="sales")
    assert call(tools, "run_sql", query=q).startswith("ERROR")
    assert "sales" in ws.tables()


def test_path_traversal_blocked(env):
    _, tools = env
    assert call(tools, "load_csv", path="../pyproject.toml", table="x").startswith("ERROR")
    with pytest.raises(SandboxError):
        resolve_inside(Settings().output_dir, "../secrets")


def test_chart_and_report_written_to_outputs(env):
    ws, tools = env
    call(tools, "load_csv", path="sales.csv", table="sales")
    r = call(tools, "make_chart", sql="SELECT region, sum(amount) total FROM sales GROUP BY 1",
             kind="bar", x="region", y="total", title="t", filename="c.png")
    assert r.startswith("saved")
    assert (ws.settings.output_dir / "c.png").exists()
    assert call(tools, "write_report", filename="r.md", markdown="# hi").startswith("wrote")
    assert call(tools, "write_report", filename="../r.md", markdown="x").startswith("ERROR")


def test_skills_and_agents_load():
    lib = SkillLibrary(Settings().skills_dir)
    assert {"sql-patterns", "chart-design"} <= set(lib.skills)
    assert "unknown skill" in lib.load("nope")
    agents = load_agents()
    assert "delegate" in agents["lead-analyst"].tools
    assert all("delegate" not in a.tools for n, a in agents.items() if n != "lead-analyst")
