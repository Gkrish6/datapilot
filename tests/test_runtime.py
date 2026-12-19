"""Offline wiring tests using a stub client (no network)."""
from types import SimpleNamespace

from datapilot.runtime import Session


class StubRunner:
    def __init__(self, kw):
        self.kw = kw

    def until_done(self):
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="done")])


class StubClient:
    def __init__(self):
        self.calls = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(tool_runner=self._tr))

    def _tr(self, **kw):
        self.calls.append(kw)
        return StubRunner(kw)


def test_orchestrator_gets_delegate_and_specialists_do_not():
    client = StubClient()
    s = Session(client=client)
    assert s.ask("q") == "done"
    lead = {t.name for t in client.calls[0]["tools"]}
    assert "delegate" in lead
    s.run(s.agents["profiler"], "profile it", depth=1)
    assert "delegate" not in {t.name for t in client.calls[1]["tools"]}


def test_delegate_runs_specialist_and_system_prompt_lists_skills():
    client = StubClient()
    s = Session(client=client)
    assert s.tools["delegate"].call({"agent": "profiler", "task": "x"}) == "done"
    assert "load_skill" in {t.name for t in client.calls[0]["tools"]}
    assert "sql-patterns" in client.calls[0]["system"]
    assert client.calls[0]["output_config"] == {"effort": "low"}
    assert "profiler" in s.tools["delegate"].description
    assert s.tools["delegate"].call({"agent": "nope", "task": "x"}).startswith("ERROR")
