"""Central settings. Everything overridable via environment variables."""
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    model: str = field(default_factory=lambda: os.getenv("DATAPILOT_MODEL", "claude-opus-5-5"))
    max_tokens: int = 16000
    # Hard cap on model<->tool round trips per agent run: a cost/runaway guard.
    max_iterations: int = 25
    # Orchestrator may delegate; sub-agents may not (prevents recursive fan-out).
    max_delegation_depth: int = field(
        default_factory=lambda: int(os.getenv("DATAPILOT_MAX_DELEGATION_DEPTH", "1"))
    )
    skills_dir: Path = ROOT / "skills"
    data_dir: Path = ROOT / "data"
    output_dir: Path = ROOT / "outputs"
    max_result_rows: int = 200
    max_result_chars: int = 20000
