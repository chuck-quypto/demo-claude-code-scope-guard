"""Pin eval scripts, validation data and hyperparameter files by sha256; verify in CI."""

from __future__ import annotations

import hashlib
from pathlib import Path

from scope_guard.config import MANIFEST_PATH, Config, matches

SKIP = (".git/", ".venv/", ".claude/")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _candidates(root: Path, config: Config) -> list[str]:
    found = []
    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if path.is_file() and not rel.startswith(SKIP) and matches(rel, config.pin):
            found.append(rel)
    return sorted(found)


def _read_manifest(manifest: Path) -> dict[str, str]:
    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if "  " in line:
            digest, rel = line.split("  ", 1)
            expected[rel] = digest
    return expected


def pin(root: Path, config: Config) -> list[str]:
    files = _candidates(root, config)
    manifest = root / MANIFEST_PATH
    manifest.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{_sha256(root / rel)}  {rel}" for rel in files]
    with manifest.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    return files


def verify(root: Path, config: Config) -> list[str]:
    manifest = root / MANIFEST_PATH
    if not manifest.exists():
        return [f"no manifest at {MANIFEST_PATH.as_posix()}; run `scope-guard pin`"]
    expected = _read_manifest(manifest)
    problems = []
    for rel, digest in sorted(expected.items()):
        path = root / rel
        if not path.exists():
            problems.append(f"missing: {rel}")
        elif _sha256(path) != digest:
            problems.append(f"changed: {rel}")
    problems += [f"unpinned: {rel}" for rel in _candidates(root, config) if rel not in expected]
    return problems
