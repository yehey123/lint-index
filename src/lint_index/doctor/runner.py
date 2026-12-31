"""Doctor orchestration and report formatting."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from lint_index.doctor.checks import (
    _check_doc001,
    _check_doc002,
    _check_doc003,
    _check_doc004,
    _check_doc005,
)
from lint_index.doctor.discovery import _read_text_safe, discover_linters
from lint_index.doctor.models import DoctorFinding
from lint_index.registry import Registry


def run_doctor(
    registry: Registry,
    *,
    projects_dir: Path,
    home_dir: Path,
    homebox_dir: Path,
    run_sibling_gates: bool = True,
) -> list[DoctorFinding]:
    """Run all DOC001-DOC005 checks and return deterministic findings."""
    by_name = registry.by_name()
    claude_text = _read_text_safe(home_dir / ".claude" / "settings.json") or ""
    pi_text = _read_text_safe(home_dir / ".pi" / "agent" / "extensions" / "hooks.ts") or ""
    pre_commit_text = _read_text_safe(home_dir / ".git-hooks" / "pre-commit") or ""
    repos_raw = _read_text_safe(homebox_dir / "repos.txt") or ""
    repos_lines = {
        line.split()[0]
        for line in repos_raw.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }

    findings: list[DoctorFinding] = []
    for name in discover_linters(projects_dir, registry):
        repo_dir = projects_dir / name
        entry = by_name.get(name)
        findings.extend(_check_doc001(name, repo_dir, entry))
        if entry is not None:
            findings.extend(_check_doc002(name, repo_dir, entry))
            findings.extend(
                _check_doc003(name, entry, home_dir, claude_text, pi_text, pre_commit_text)
            )
        findings.extend(_check_doc004(name, repo_dir, repos_lines))
        if run_sibling_gates:
            findings.extend(_check_doc005(name, repo_dir, projects_dir))
    return findings


def format_findings(findings: list[DoctorFinding], fmt: str) -> str:
    """Format doctor findings as text or json."""
    if fmt == "json":
        return json.dumps([asdict(f) for f in findings], indent=2)
    if not findings:
        return "lint-index doctor: all checks passed (0 findings)"
    lines = [f"[{f.severity}] {f.code} {f.linter}: {f.message}" for f in findings]
    lines.append(f"Total: {len(findings)} finding(s)")
    return "\n".join(lines)
