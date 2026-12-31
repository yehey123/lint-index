"""Typed loader and query helpers for registry.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RuleEntry:
    """Single rule documented in registry.toml."""

    id: str
    severity: str
    summary: str


@dataclass(frozen=True)
class LinterEntry:
    """Single linter repository entry in registry.toml."""

    name: str
    kind: str
    repo: str
    languages: tuple[str, ...]
    surfaces: tuple[str, ...]
    summary: str
    rules: tuple[RuleEntry, ...]
    gha_workflow: str | None = None
    pre_commit_hooks: tuple[str, ...] = ()
    host: str | None = None
    pip_spec: str | None = None


@dataclass(frozen=True)
class Registry:
    """Complete linter index."""

    owner: str
    default_branch: str
    linters: tuple[LinterEntry, ...]

    def by_name(self) -> dict[str, LinterEntry]:
        """Map linter name -> LinterEntry."""
        return {item.name: item for item in self.linters}

    def search(self, query: str) -> list[tuple[LinterEntry, RuleEntry | None]]:
        """Search linters and rules by case-insensitive substring."""
        needle = query.lower()
        hits: list[tuple[LinterEntry, RuleEntry | None]] = []
        for linter in self.linters:
            matched_rules = [
                r for r in linter.rules if needle in r.id.lower() or needle in r.summary.lower()
            ]
            if matched_rules:
                hits.extend((linter, r) for r in matched_rules)
            elif (
                needle in linter.name.lower()
                or needle in linter.summary.lower()
                or any(needle in lang.lower() for lang in linter.languages)
            ):
                hits.append((linter, None))
        return hits


def _str_tuple(raw: Any) -> tuple[str, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(str(x) for x in raw)


def load_registry(path: Path) -> Registry:
    """Load and validate registry.toml from *path*."""
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    owner = str(data.get("owner", ""))
    branch = str(data.get("default_branch", "main"))
    entries: list[LinterEntry] = []
    for raw in data.get("linters", []):
        rules = tuple(
            RuleEntry(
                id=str(r["id"]),
                severity=str(r.get("severity", "warning")),
                summary=str(r.get("summary", "")),
            )
            for r in raw.get("rules", [])
        )
        entries.append(
            LinterEntry(
                name=str(raw["name"]),
                kind=str(raw["kind"]),
                repo=str(raw["repo"]),
                languages=_str_tuple(raw.get("languages")),
                surfaces=_str_tuple(raw.get("surfaces")),
                summary=str(raw.get("summary", "")),
                rules=rules,
                gha_workflow=str(raw["gha_workflow"]) if raw.get("gha_workflow") else None,
                pre_commit_hooks=_str_tuple(raw.get("pre_commit_hooks")),
                host=str(raw["host"]) if raw.get("host") else None,
                pip_spec=str(raw["pip_spec"]) if raw.get("pip_spec") else None,
            )
        )
    return Registry(owner=owner, default_branch=branch, linters=tuple(entries))


def _default_registry_path() -> Path:
    cwd_reg = Path.cwd() / "registry.toml"
    if cwd_reg.is_file():
        return cwd_reg
    return Path(__file__).resolve().parents[2] / "registry.toml"
