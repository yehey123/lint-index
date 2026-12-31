"""Tests for lint-index doctor checks DOC001-DOC005 and CLI wiring."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from lint_index.cli import main
from lint_index.doctor import format_findings, run_doctor
from lint_index.registry import LinterEntry, Registry


def _make_registry(*entries: LinterEntry) -> Registry:
    return Registry(owner="yehey123", default_branch="main", linters=entries)


def _write_clean_env(tmp_path: Path, name: str = "py-lint") -> tuple[Path, Path, Path, Registry]:
    home_dir = tmp_path / "home"
    projects_dir = home_dir / "projects"
    homebox_dir = home_dir / "homebox"
    repo_dir = projects_dir / name

    (repo_dir / ".github" / "workflows").mkdir(parents=True)
    (repo_dir / ".github" / "workflows" / "python-gate.yml").write_text(
        "name: gate\n", encoding="utf-8"
    )
    (repo_dir / ".pre-commit-hooks.yaml").write_text("- id: py-lint\n", encoding="utf-8")
    (repo_dir / "hooks" / "agy").mkdir(parents=True)
    (repo_dir / "hooks" / "agy" / "hooks.json").write_text(
        '{"cmd": "$HOME/projects/py-lint"}\n', encoding="utf-8"
    )
    (repo_dir / "hooks" / "claude").mkdir(parents=True)
    (repo_dir / ".git").mkdir(parents=True)
    (repo_dir / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = git@x\n', encoding="utf-8"
    )

    (home_dir / ".claude").mkdir(parents=True)
    (home_dir / ".claude" / "settings.json").write_text(
        f'{{"hook": "$HOME/projects/{name}"}}\n', encoding="utf-8"
    )
    (home_dir / ".gemini" / "config" / "plugins" / name).mkdir(parents=True)
    (home_dir / ".gemini" / "config" / "plugins" / name / "hooks.json").write_text(
        f'{{"cmd": "$HOME/projects/{name}"}}\n', encoding="utf-8"
    )
    (home_dir / ".pi" / "agent" / "extensions").mkdir(parents=True)
    (home_dir / ".pi" / "agent" / "extensions" / "hooks.ts").write_text(
        f'const gate = "{name}";\n', encoding="utf-8"
    )
    (home_dir / ".git-hooks").mkdir(parents=True)
    (home_dir / ".git-hooks" / "pre-commit").write_text(
        f"$HOME/projects/{name}\n", encoding="utf-8"
    )

    homebox_dir.mkdir(parents=True)
    (homebox_dir / "repos.txt").write_text(f"projects/{name}\n", encoding="utf-8")

    entry = LinterEntry(
        name=name,
        kind="core",
        repo=f"yehey123/{name}",
        languages=("python",),
        surfaces=("gha", "pre-commit", "agy-hook", "claude-hook"),
        summary="Python gate",
        rules=(),
        gha_workflow="python-gate.yml",
    )
    return projects_dir, home_dir, homebox_dir, _make_registry(entry)


def test_doctor_clean_pass_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    findings = run_doctor(
        reg,
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=False,
    )
    assert findings == []
    assert "0 findings" in format_findings(findings, "text")

    reg_path = tmp_path / "registry.toml"
    reg_path.write_text(
        'owner = "yehey123"\n'
        'default_branch = "main"\n'
        "[[linters]]\n"
        'name = "py-lint"\n'
        'kind = "core"\n'
        'repo = "yehey123/py-lint"\n'
        'languages = ["python"]\n'
        'surfaces = ["gha", "pre-commit", "agy-hook", "claude-hook"]\n'
        'gha_workflow = "python-gate.yml"\n',
        encoding="utf-8",
    )
    rc = main(
        [
            "--registry",
            str(reg_path),
            "doctor",
            "--home",
            str(home_dir),
            "--format",
            "json",
            "--no-sibling-gates",
        ]
    )
    assert rc == 0
    assert json.loads(capsys.readouterr().out) == []


def test_doctor_doc001_unregistered_and_missing_repo(tmp_path: Path) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    (projects_dir / "extra-lint").mkdir()
    missing_entry = LinterEntry(
        name="ghost-lint",
        kind="gate",
        repo="yehey123/ghost-lint",
        languages=("go",),
        surfaces=(),
        summary="Ghost",
        rules=(),
    )
    reg2 = _make_registry(*reg.linters, missing_entry)
    findings = run_doctor(
        reg2,
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=False,
    )
    doc001 = [f for f in findings if f.code == "DOC001"]
    assert {f.linter for f in doc001} == {"extra-lint", "ghost-lint"}


def test_doctor_doc002_surfaces_and_plugin_skip(tmp_path: Path) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    repo_dir = projects_dir / "py-lint"
    (repo_dir / ".github" / "workflows" / "python-gate.yml").unlink()
    (repo_dir / ".pre-commit-hooks.yaml").unlink()
    (repo_dir / "hooks" / "agy" / "hooks.json").write_text(
        '{"cmd": "/Users/alice/projects/py-lint"}\n', encoding="utf-8"
    )
    (repo_dir / "hooks" / "claude").rmdir()

    plugin = LinterEntry(
        name="py-lint-acid",
        kind="plugin",
        repo="yehey123/py-lint-acid",
        languages=("python",),
        surfaces=("gha",),
        summary="Plugin",
        rules=(),
    )
    (projects_dir / "py-lint-acid").mkdir()
    reg2 = _make_registry(*reg.linters, plugin)
    findings = run_doctor(
        reg2,
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=False,
    )
    doc002 = [f for f in findings if f.code == "DOC002"]
    assert len(doc002) == 4
    assert all(f.linter == "py-lint" for f in doc002)


def test_doctor_doc003_global_hook_wiring(tmp_path: Path) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    (home_dir / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
    (home_dir / ".gemini" / "config" / "plugins" / "py-lint" / "hooks.json").unlink()
    (home_dir / ".pi" / "agent" / "extensions" / "hooks.ts").write_text(
        "/Users/alice/py-lint", encoding="utf-8"
    )
    (home_dir / ".git-hooks" / "pre-commit").write_text("", encoding="utf-8")

    findings = run_doctor(
        reg,
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=False,
    )
    doc003 = [f for f in findings if f.code == "DOC003"]
    assert len(doc003) == 4


def test_doctor_doc003_allows_claude_automode_home_note_without_trailing_slash(
    tmp_path: Path,
) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    (home_dir / ".claude" / "settings.json").write_text(
        '{"hooks": "$HOME/projects/py-lint", '
        '"autoMode": {"environment": ["No git repository detected at /Users/yehey"]}}\n',
        encoding="utf-8",
    )

    findings = run_doctor(
        reg,
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=False,
    )
    assert [f for f in findings if f.code == "DOC003"] == []


def test_doctor_doc004_homebox_and_git_origin(tmp_path: Path) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    (homebox_dir / "repos.txt").write_text("", encoding="utf-8")
    (projects_dir / "py-lint" / ".git" / "config").write_text("[core]\n", encoding="utf-8")

    findings = run_doctor(
        reg,
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=False,
    )
    doc004 = [f for f in findings if f.code == "DOC004"]
    assert len(doc004) == 2


def test_doctor_doc005_sibling_gates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    (projects_dir / "py-lint" / "src").mkdir()
    (projects_dir / "py-lint" / "README.md").write_text("# py-lint\n", encoding="utf-8")
    for gate in ("comment-lint", "prose-lint", "deploy-lint"):
        (projects_dir / gate / "src").mkdir(parents=True)

    def _fake_run(cmd: list[str], **_kwargs: object) -> SimpleNamespace:
        if "comment_lint.cli" in cmd:
            return SimpleNamespace(returncode=1, stdout="CMT001 inline comment", stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("lint_index.doctor.subprocess.run", _fake_run)
    findings = run_doctor(
        reg,
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=True,
    )
    doc005 = [f for f in findings if f.code == "DOC005" and f.linter == "py-lint"]
    assert len(doc005) == 1
    assert "comment-lint failed" in doc005[0].message


def test_doctor_regression_parsers_and_clean_gate_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    projects_dir, home_dir, homebox_dir, reg = _write_clean_env(tmp_path)
    (projects_dir / "py-lint" / "src").mkdir()
    (projects_dir / "py-lint" / "README.md").write_text("# py-lint\n", encoding="utf-8")
    (homebox_dir / "repos.txt").write_text(
        "# comment\nprojects/py-lint git@github.com:yehey123/py-lint.git clone-only\n",
        encoding="utf-8",
    )
    entry = LinterEntry(
        name="py-lint",
        kind="core",
        repo="yehey123/py-lint",
        languages=("python",),
        surfaces=("gha", "pre-commit", "agy-hook", "claude-hook"),
        summary="Python gate",
        rules=(),
        gha_workflow="yehey123/py-lint/.github/workflows/python-gate.yml@main",
    )

    def _clean_run(_cmd: list[str], **_kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=0, stdout="py-lint: 0 errors, 0 warnings\n", stderr="")

    monkeypatch.setattr("lint_index.doctor.subprocess.run", _clean_run)
    findings = run_doctor(
        _make_registry(entry),
        projects_dir=projects_dir,
        home_dir=home_dir,
        homebox_dir=homebox_dir,
        run_sibling_gates=True,
    )
    assert findings == []
