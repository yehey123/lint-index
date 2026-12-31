"""Doctor check implementations DOC001 to DOC005."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from lint_index.doctor.discovery import (
    _has_claude_hook_support,
    _read_text_safe,
    _resolve_gha_workflow_path,
)
from lint_index.doctor.models import (
    GLOBAL_PRE_COMMIT_LINTERS,
    HARDCODED_USER_RE,
    POST_TOOL_USE_LINTERS,
    DoctorFinding,
)
from lint_index.registry import LinterEntry


def _check_doc001(
    name: str,
    repo_dir: Path,
    entry: LinterEntry | None,
) -> list[DoctorFinding]:
    findings: list[DoctorFinding] = []
    if entry is None:
        findings.append(
            DoctorFinding(name, "DOC001", "error", f"Local repo {repo_dir} is not in registry.toml")
        )
    if not repo_dir.is_dir():
        findings.append(
            DoctorFinding(name, "DOC001", "error", f"Registered linter missing at {repo_dir}")
        )
    return findings


def _check_doc002_agy(name: str, repo_dir: Path) -> list[DoctorFinding]:
    agy_text = _read_text_safe(repo_dir / "hooks" / "agy" / "hooks.json")
    if agy_text is None:
        return [DoctorFinding(name, "DOC002", "error", "Missing hooks/agy/hooks.json")]
    if "$HOME" not in agy_text or HARDCODED_USER_RE.search(agy_text):
        return [
            DoctorFinding(
                name,
                "DOC002",
                "error",
                "hooks/agy/hooks.json must use $HOME and avoid /Users/",
            )
        ]
    return []


def _check_doc002(name: str, repo_dir: Path, entry: LinterEntry) -> list[DoctorFinding]:
    if entry.kind == "plugin" or not repo_dir.is_dir():
        return []
    findings: list[DoctorFinding] = []
    if "gha" in entry.surfaces:
        wf_dir = repo_dir / ".github" / "workflows"
        if (
            entry.gha_workflow
            and not _resolve_gha_workflow_path(repo_dir, entry.gha_workflow).is_file()
        ):
            findings.append(
                DoctorFinding(name, "DOC002", "error", f"Missing workflow {entry.gha_workflow}")
            )
        elif not entry.gha_workflow and not list(wf_dir.glob("*.yml")):
            findings.append(
                DoctorFinding(name, "DOC002", "error", "Missing .github/workflows/*.yml")
            )
    if "pre-commit" in entry.surfaces and not (repo_dir / ".pre-commit-hooks.yaml").is_file():
        findings.append(DoctorFinding(name, "DOC002", "error", "Missing .pre-commit-hooks.yaml"))
    if "agy-hook" in entry.surfaces:
        findings.extend(_check_doc002_agy(name, repo_dir))
    if "claude-hook" in entry.surfaces and not _has_claude_hook_support(repo_dir):
        findings.append(
            DoctorFinding(name, "DOC002", "error", "Missing hooks/claude/ or hook CLI support")
        )
    return findings


def _check_doc003_pi_and_git(
    name: str,
    entry: LinterEntry,
    pi_text: str,
    pre_commit_text: str,
) -> list[DoctorFinding]:
    findings: list[DoctorFinding] = []
    if (
        ("claude-hook" in entry.surfaces or "agy-hook" in entry.surfaces)
        and name in POST_TOOL_USE_LINTERS
        and (name not in pi_text or HARDCODED_USER_RE.search(pi_text))
    ):
        findings.append(
            DoctorFinding(
                name,
                "DOC003",
                "error",
                "Not wired cleanly (without /Users/) in .pi/agent/extensions/hooks.ts",
            )
        )
    if (
        "pre-commit" in entry.surfaces
        and name in GLOBAL_PRE_COMMIT_LINTERS
        and (
            name not in pre_commit_text
            or "$HOME" not in pre_commit_text
            or HARDCODED_USER_RE.search(pre_commit_text)
        )
    ):
        findings.append(
            DoctorFinding(
                name,
                "DOC003",
                "error",
                "Not wired with $HOME (without /Users/) in .git-hooks/pre-commit",
            )
        )
    return findings


def _check_doc003(
    name: str,
    entry: LinterEntry,
    home_dir: Path,
    claude_text: str,
    pi_text: str,
    pre_commit_text: str,
) -> list[DoctorFinding]:
    findings: list[DoctorFinding] = []
    if "claude-hook" in entry.surfaces and (
        f"$HOME/projects/{name}" not in claude_text or HARDCODED_USER_RE.search(claude_text)
    ):
        findings.append(
            DoctorFinding(
                name,
                "DOC003",
                "error",
                "Not wired with $HOME (without /Users/) in .claude/settings.json",
            )
        )
    if "agy-hook" in entry.surfaces:
        agy_live = _read_text_safe(
            home_dir / ".gemini" / "config" / "plugins" / name / "hooks.json"
        )
        if agy_live is None or "$HOME" not in agy_live or HARDCODED_USER_RE.search(agy_live):
            findings.append(
                DoctorFinding(
                    name,
                    "DOC003",
                    "error",
                    f"Missing portable .gemini/config/plugins/{name}/hooks.json",
                )
            )
    findings.extend(_check_doc003_pi_and_git(name, entry, pi_text, pre_commit_text))
    return findings


def _check_doc004(name: str, repo_dir: Path, repos_lines: set[str]) -> list[DoctorFinding]:
    findings: list[DoctorFinding] = []
    if f"projects/{name}" not in repos_lines:
        findings.append(
            DoctorFinding(
                name, "DOC004", "error", f"projects/{name} missing from homebox/repos.txt"
            )
        )
    if repo_dir.is_dir():
        git_cfg = _read_text_safe(repo_dir / ".git" / "config") or ""
        if '[remote "origin"]' not in git_cfg:
            findings.append(
                DoctorFinding(name, "DOC004", "error", "Git remote 'origin' not configured")
            )
    return findings


def _run_gate_cmd(
    name: str,
    gate_name: str,
    module_name: str,
    projects_dir: Path,
    targets: list[Path],
) -> DoctorFinding | None:
    gate_src = projects_dir / gate_name / "src"
    if not gate_src.is_dir() or not targets:
        return None
    env_pythonpath = str(gate_src)
    cmd = [sys.executable, "-m", module_name, "check", *(str(t) for t in targets)]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env={
            "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
            "PYTHONPATH": env_pythonpath,
        },
        check=False,
    )
    combined = f"{proc.stdout}\n{proc.stderr}"
    if proc.returncode != 0 or "[ERROR]" in combined or "[WARN]" in combined:
        detail = (proc.stdout or proc.stderr).strip().splitlines()[:1]
        msg = detail[0] if detail else f"exit {proc.returncode}"
        return DoctorFinding(name, "DOC005", "error", f"{gate_name} failed: {msg}")
    return None


def _check_doc005(name: str, repo_dir: Path, projects_dir: Path) -> list[DoctorFinding]:
    if not repo_dir.is_dir():
        return []
    findings: list[DoctorFinding] = []
    if (repo_dir / "src").is_dir():
        for gate_name, mod in (("py-lint", "py_lint.cli"), ("comment-lint", "comment_lint.cli")):
            hit = _run_gate_cmd(name, gate_name, mod, projects_dir, [repo_dir])
            if hit is not None:
                findings.append(hit)
    readme = repo_dir / "README.md"
    if readme.is_file():
        hit = _run_gate_cmd(name, "prose-lint", "prose_lint.cli", projects_dir, [readme])
        if hit is not None:
            findings.append(hit)
    wf_dir = repo_dir / ".github" / "workflows"
    if wf_dir.is_dir() and list(wf_dir.glob("*.yml")):
        hit = _run_gate_cmd(name, "deploy-lint", "deploy_lint.cli", projects_dir, [wf_dir])
        if hit is not None:
            findings.append(hit)
    return findings
