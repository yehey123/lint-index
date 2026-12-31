"""Linter discovery and hook-support detection for doctor."""

from __future__ import annotations

from pathlib import Path

from lint_index.registry import Registry


def _read_text_safe(path: Path) -> str | None:
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8", errors="replace")


def discover_linters(projects_dir: Path, registry: Registry) -> list[str]:
    """Return sorted union of local linter dirs and registered linters."""
    names = {item.name for item in registry.linters}
    if projects_dir.is_dir():
        for child in projects_dir.iterdir():
            if child.is_dir() and (child.name.endswith("-lint") or child.name == "diff-guard"):
                names.add(child.name)
    return sorted(names)


def _has_claude_hook_support(repo_dir: Path) -> bool:
    if (repo_dir / "hooks" / "claude").is_dir():
        return True
    for cli_path in repo_dir.glob("src/*/cli.py"):
        text = _read_text_safe(cli_path) or ""
        if "hook" in text:
            return True
    return False


def _resolve_gha_workflow_path(repo_dir: Path, gha_workflow: str) -> Path:
    rel = gha_workflow.split("@", 1)[0]
    if ".github/workflows/" in rel:
        rel = ".github/workflows/" + rel.split(".github/workflows/", 1)[1]
        return repo_dir / rel
    return repo_dir / ".github" / "workflows" / rel
