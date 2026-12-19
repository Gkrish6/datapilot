# datapilot

A small, readable **multi-agent data analyst** built directly on the Anthropic Python SDK.
Ask a business question about a CSV; a lead agent plans, delegates to specialists, and writes a report with charts.

```
datapilot "Why did revenue dip in Q3? Use sales.csv" 
```

## Concepts, and where to find each

| Concept | Where | Idea |
|---|---|---|
| **Agent loop** | `runtime.py` | SDK tool runner drives model -> tool -> model; capped by `max_iterations` |
| **Agents** | `src/datapilot/agents/*.md` | Prompt + allowed tools + effort level per agent, as markdown |
| **Sub-agents** | `Session.delegate` | A specialist is a *tool*: fresh context, fewer tools, cheaper effort, returns only its final text |
| **Tools** | `tools/registry.py` | Typed functions -> JSON schema. Errors return as text so the model can recover |
| **Skills** | `skills/*/SKILL.md` | Descriptions sit in the prompt; full body loads on demand via `load_skill` |
| **Guardrails** | `workspace.py`, `sandbox.py` | SELECT-only SQL, file access disabled in DuckDB, paths confined to `data/` and `outputs/` |
| **Tests w/o an API key** | `tests/` | Tools are deterministic; the runtime is tested with a stub client |

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
export ANTHROPIC_API_KEY=...
.venv/bin/pytest                      # offline
.venv/bin/datapilot "Which region drove the Q3 dip in sales.csv? Write a report."
ls outputs/                           # report.md + charts
```

`data/sales.csv` has a planted story (EMEA drops ~45% in Jul-Sep), one negative amount and one
duplicate order id, so you can check the agents find them.

## Extend it

- **New tool:** add a `@beta_tool` function in `tools/registry.py`, list its name in an agent's `tools:`.
- **New skill:** add `skills/<name>/SKILL.md` with `name` and `description` frontmatter.
- **New agent:** add `agents/<name>.md`; it becomes delegable automatically.
- **Different domain:** swap the data tools and skills; the runtime does not change.

## Ideas for next steps

1. An **eval set** (questions with known answers over `sales.csv`) to measure changes to prompts/effort.
2. Human **approval gate** for `write_report` (put the check inside the tool).
3. Prompt caching on the system prompt + **context compaction** for long sessions.
4. Run specialists **in parallel** (threads) when tasks are independent.
5. Swap local DuckDB for an **MCP server** exposing a real database.
