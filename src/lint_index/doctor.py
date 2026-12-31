"""Health checks for local linter repos, registry, global hooks, and sibling gates."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from lint_index.registry import LinterEntry, Registry

HARDCODED_USER_RE = re.compile(r"/Users/[A-Za-z0-9._-]+/")

POST_TOOL_USE_LINTERS = frozenset(
    {
        "prose-lint",
        "diff-guard",
        "web-lint",
        "spec-lint",
        "lessons-lint",
        "py-lint",
        "comment-lint",
    }
)

GLOBAL_PRE_COMMIT_LINTERS = frozenset(
    {
        "diff-guard",
        "prose-lint",
        "lessons-lint",
        "prompt-lint",
        "web-lint",
        "spec-lint",
        "py-lint",
        "comment-lint",
    }
)


@dataclass(frozen=True)
class DoctorFinding:
    """Single diagnostic finding emitted by lint-index doctor."""

    linter: str
    code: str
    severity: str
    message: str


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


def _has_claude_hook_support(repo_dir: Path) -> bool:
    if (repo_dir / "hooks" / "claude").is_dir():
        return True
    for cli_path in repo_dir.glob("src/*/cli.py"):
        text = _read_text_safe(cli_path) or ""
        if "hook" in text:
            return True
    return False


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


def _resolve_gha_workflow_path(repo_dir: Path, gha_workflow: str) -> Path:
    rel = gha_workflow.split("@", 1)[0]
    if ".github/workflows/" in rel:
        rel = ".github/workflows/" + rel.split(".github/workflows/", 1)[1]
        return repo_dir / rel
    return repo_dir / ".github" / "workflows" / rel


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
