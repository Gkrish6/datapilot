"""Skills = on-demand instructions. Descriptions live in the system prompt (cheap);
the full SKILL.md body is only loaded when the model calls load_skill (progressive
disclosure). Layout: skills/<name>/SKILL.md with `name` and `description` frontmatter.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import frontmatter


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    body: str


class SkillLibrary:
    def __init__(self, directory: Path):
        self.skills: dict[str, Skill] = {}
        for f in sorted(Path(directory).glob("*/SKILL.md")):
            meta, body = frontmatter.parse(f.read_text(encoding="utf-8"))
            name = meta.get("name", f.parent.name)
            self.skills[name] = Skill(name, meta.get("description", ""), body)

    def catalog(self) -> str:
        if not self.skills:
            return ""
        lines = [f"- {s.name}: {s.description}" for s in self.skills.values()]
        return "Available skills (use the load_skill tool to read one before relevant work):\n" + "\n".join(lines)

    def load(self, name: str) -> str:
        if name not in self.skills:
            return f"unknown skill '{name}'. Available: {sorted(self.skills)}"
        return self.skills[name].body
