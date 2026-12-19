from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .. import frontmatter

AGENT_DIR = Path(__file__).parent


@dataclass(frozen=True)
class AgentSpec:
    name: str
    description: str
    tools: list[str]
    effort: str
    prompt: str = field(repr=False)


def load_agents() -> dict[str, AgentSpec]:
    agents = {}
    for f in sorted(AGENT_DIR.glob("*.md")):
        meta, body = frontmatter.parse(f.read_text(encoding="utf-8"))
        agents[meta["name"]] = AgentSpec(
            meta["name"], meta.get("description", ""), meta.get("tools", []), meta.get("effort", "medium"), body
        )
    return agents
