"""Project config at .claude/scope.json: {"allow": [globs], "pin": [globs]}.

Globs use fnmatch rules on forward-slash paths relative to the project root, so `*` also
matches across `/` (`src/*` covers everything under src/).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path

CONFIG_PATH = Path(".claude") / "scope.json"
MANIFEST_PATH = Path(".claude") / "pins.sha256"


@dataclass
class Config:
    allow: list[str] = field(default_factory=list)
    pin: list[str] = field(default_factory=list)

    @classmethod
    def load(cls, root: Path) -> Config:
        path = root / CONFIG_PATH
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(allow=list(data.get("allow", [])), pin=list(data.get("pin", [])))


def matches(rel: str, patterns: list[str]) -> bool:
    return any(fnmatchcase(rel, p) for p in patterns)
