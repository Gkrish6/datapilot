"""Path sandboxing: tools may only read from data/ and write to outputs/."""
from __future__ import annotations

from pathlib import Path


class SandboxError(ValueError):
    pass


def resolve_inside(base: Path, user_path: str) -> Path:
    """Resolve `user_path` relative to `base`; reject anything that escapes it."""
    base = base.resolve()
    candidate = Path(user_path)
    resolved = (candidate if candidate.is_absolute() else base / candidate).resolve()
    if resolved != base and base not in resolved.parents:
        raise SandboxError(f"path '{user_path}' is outside the allowed directory")
    return resolved
