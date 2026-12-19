"""The agent runtime: one function that runs any AgentSpec to completion.

Sub-agents are just tools. `delegate` starts a fresh run_agent() with its own empty
context, its own (smaller) tool set, and cheaper effort, and returns only its final
text. That isolation is the point: the orchestrator's context never fills with a
specialist's raw tool output.
"""
from __future__ import annotations

import anthropic
from anthropic import beta_tool

from .agents.registry import AgentSpec, load_agents
from .config import Settings
from .skills import SkillLibrary
from .tools import build_tools
from .workspace import Workspace


class Session:
    def __init__(self, settings: Settings | None = None, client: anthropic.Anthropic | None = None):
        self.settings = settings or Settings()
        self.client = client or anthropic.Anthropic()
        self.workspace = Workspace(self.settings)
        self.skills = SkillLibrary(self.settings.skills_dir)
        self.agents = load_agents()
        self.tools = build_tools(self.workspace, self.skills)
        self.tools["delegate"] = self._make_delegate_tool()

    def _make_delegate_tool(self):
        names = [n for n, a in self.agents.items() if "delegate" not in a.tools]
        roster = "\n".join(f"- {n}: {self.agents[n].description}" for n in names)

        def delegate(agent: str, task: str) -> str:
            if agent not in names:
                return f"ERROR: unknown agent '{agent}'. Choose from {names}"
            return self.run(self.agents[agent], task, depth=1)

        # Docstring is the tool description the model sees, so build it with the roster.
        delegate.__doc__ = (
            "Hand a self-contained task to a specialist agent and get back its final answer.\n\n"
            f"Specialists:\n{roster}\n\n"
            "Args:\n"
            "    agent: Specialist name from the list above.\n"
            "    task: Complete instructions. The specialist cannot see this conversation.\n"
        )
        delegate = beta_tool(delegate)
        return delegate

    def system_prompt(self, spec: AgentSpec) -> str:
        parts = [spec.prompt]
        if "load_skill" in spec.tools and self.skills.catalog():
            parts.append(self.skills.catalog())
        if "delegate" in spec.tools:
            parts.append("Specialists you can delegate to:\n" + "\n".join(
                f"- {n}: {a.description}" for n, a in self.agents.items() if "delegate" not in a.tools))
        return "\n\n".join(parts)

    def run(self, spec: AgentSpec, task: str, depth: int = 0) -> str:
        tools = [self.tools[t] for t in spec.tools if t in self.tools]
        if depth >= self.settings.max_delegation_depth:
            tools = [t for t in tools if t.name != "delegate"]
        runner = self.client.beta.messages.tool_runner(
            model=self.settings.model,
            max_tokens=self.settings.max_tokens,
            system=self.system_prompt(spec),
            output_config={"effort": spec.effort},
            tools=tools,
            messages=[{"role": "user", "content": task}],
            max_iterations=self.settings.max_iterations,
        )
        final = runner.until_done()
        if final.stop_reason == "refusal":
            return f"ERROR: {spec.name} declined the request"
        return "".join(b.text for b in final.content if b.type == "text") or "(no text output)"

    def ask(self, question: str) -> str:
        return self.run(self.agents["lead-analyst"], question)
