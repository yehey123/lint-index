"""Auto-detect project languages/frameworks and sync CI/pre-commit gates."""

from __future__ import annotations

import re
from pathlib import Path

from lint_index.generators import generate_gha_workflow, generate_pre_commit_config
from lint_index.registry import Registry

_EXCLUDE = frozenset(
    {
        ".git",
        ".claude",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".next",
        "out",
        "dist",
        "build",
        "vendor",
        ".dart_tool",
        "public",
    }
)
_ACID_DEPS_RE = re.compile(r"\b(?:sqlalchemy|alembic|asyncpg|aiosqlite|fastapi)\b", re.IGNORECASE)
_PYDANTIC_DEPS_RE = re.compile(r"\bpydantic(?:[-_]settings)?\b", re.IGNORECASE)


def _read_dep_manifests(repo_root: Path) -> str:
    chunks: list[str] = []
    for p in repo_root.rglob("*"):
        if not p.is_file() or (set(p.parts) & _EXCLUDE):
            continue
        name = p.name.lower()
        if (
            name == "pyproject.toml"
            or (name.startswith("requirements") and name.endswith((".txt", ".in")))
            or ("/requirements/" in p.as_posix().lower() and name.endswith((".txt", ".in")))
        ):
            try:
                chunks.append(p.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
    return "\n".join(chunks)


def _is_deploy_artifact(path: Path) -> bool:
    name = path.name.lower()
    posix = path.as_posix().lower()
    return (
        name == "dockerfile"
        or name.startswith("dockerfile.")
        or name.endswith(".dockerfile")
        or ("docker-compose" in name and name.endswith((".yml", ".yaml")))
        or name in {"compose.yml", "compose.yaml"}
        or name.endswith(".sh")
        or "/.githooks/" in posix
        or ("/.github/workflows/" in posix and name.endswith((".yml", ".yaml")))
        or ("nginx" in posix and name.endswith(".conf"))
    )


_SUFFIX_LANG: dict[str, str] = {
    ".py": "py",
    ".ts": "ts",
    ".tsx": "ts",
    ".jsx": "ts",
    ".go": "go",
    ".dart": "flutter",
    ".html": "web",
    ".css": "web",
    ".astro": "web",
}
_NAME_LANG: dict[str, str] = {
    "tsconfig.json": "ts",
    "go.mod": "go",
    "pubspec.yaml": "flutter",
    ".web-lint": "web",
    ".spec-lint": "spec",
    "requirements.md": "spec",
}


def _scan_languages(root: Path) -> set[str]:
    langs: set[str] = set()
    for p in root.rglob("*"):
        if not p.is_file() or (set(p.parts) & _EXCLUDE):
            continue
        lang = _SUFFIX_LANG.get(p.suffix.lower()) or _NAME_LANG.get(p.name.lower())
        if lang:
            langs.add(lang)
        if _is_deploy_artifact(p):
            langs.add("deploy")
    return langs


def detect_project_gates(
    repo_root: Path,
    reg: Registry,
    *,
    include_comments: bool = False,
) -> list[str]:
    """Scan *repo_root* and return ordered registry gate names matching present languages."""
    root = repo_root.resolve()
    langs = _scan_languages(root)
    detected: list[str] = []
    available = reg.by_name()

    if "py" in langs and "py-lint" in available:
        detected.append("py-lint")
        dep_text = _read_dep_manifests(root)
        if "py-lint-acid" in available and _ACID_DEPS_RE.search(dep_text):
            detected.append("py-lint-acid")
        if "py-lint-pydantic" in available and _PYDANTIC_DEPS_RE.search(dep_text):
            detected.append("py-lint-pydantic")

    for lang, gate in (
        ("ts", "ts-lint"),
        ("go", "go-lint"),
        ("flutter", "flutter-lint"),
        ("deploy", "deploy-lint"),
        ("web", "web-lint"),
        ("spec", "spec-lint"),
    ):
        if lang in langs and gate in available:
            detected.append(gate)
    if include_comments and "comment-lint" in available:
        detected.append("comment-lint")
    return detected


def sync_project_files(
    repo_root: Path,
    reg: Registry,
    *,
    mode: str = "diff",
    include_comments: bool = False,
    write_files: bool = False,
) -> tuple[list[str], bool]:
    """Compare detected gates with repo's quality-gates.yml & pre-commit; optionally write them.

    Returns (detected_gates, changed).
    """
    root = repo_root.resolve()
    gates = detect_project_gates(root, reg, include_comments=include_comments)
    if not gates:
        return [], False

    gha_content = generate_gha_workflow(reg, gates, mode=mode)
    pc_content = generate_pre_commit_config(reg, gates)

    gha_path = root / ".github/workflows/quality-gates.yml"
    pc_path = root / ".pre-commit-config.yaml"

    gha_cur = gha_path.read_text(encoding="utf-8") if gha_path.is_file() else ""
    pc_cur = pc_path.read_text(encoding="utf-8") if pc_path.is_file() else ""
    changed = (gha_cur != gha_content) or (pc_cur != pc_content)

    if write_files and changed:
        gha_path.parent.mkdir(parents=True, exist_ok=True)
        gha_path.write_text(gha_content, encoding="utf-8")
        pc_path.write_text(pc_content, encoding="utf-8")

    return gates, changed
