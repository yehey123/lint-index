"""Tests for lint-index registry, search, detect, sync-project, skill-sync, and scaffolding."""

from __future__ import annotations

from pathlib import Path

from lint_index.detect import detect_project_gates, sync_project_files
from lint_index.generators import (
    generate_gha_workflow,
    generate_pre_commit_config,
    render_readme,
    scaffold_linter_repo,
)
from lint_index.registry import load_registry
from lint_index.skill_sync import sync_skills

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "registry.toml"


def test_registry_loads_all_eight_linters() -> None:
    reg = load_registry(REGISTRY_PATH)
    names = {item.name for item in reg.linters}
    assert names == {
        "py-lint",
        "py-lint-acid",
        "py-lint-pydantic",
        "deploy-lint",
        "ts-lint",
        "go-lint",
        "flutter-lint",
        "comment-lint",
        "prompt-lint",
        "diff-guard",
        "prose-lint",
        "lessons-lint",
    }
    assert len(reg.search("secret")) >= 3


def test_generate_ci_wires_plugins_and_pre_commit() -> None:
    reg = load_registry(REGISTRY_PATH)
    gates = ["py-lint", "py-lint-acid", "py-lint-pydantic", "deploy-lint", "comment-lint"]
    gha = generate_gha_workflow(reg, gates, mode="diff")
    assert "yehey123/py-lint/.github/workflows/python-gate.yml@main" in gha
    assert "py-lint-acid.git@main" in gha
    assert "py-lint-pydantic.git@main" in gha
    assert "yehey123/comment-lint/.github/workflows/comment-gate.yml@main" in gha

    pc = generate_pre_commit_config(reg, gates)
    assert "https://github.com/yehey123/comment-lint" in pc
    assert "- id: py-lint" in pc


def test_detect_and_sync_project_adds_and_removes_languages(tmp_path: Path) -> None:
    reg = load_registry(REGISTRY_PATH)
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text(
        "fastapi==0.115.0\npydantic==2.9.0\n",
        encoding="utf-8",
    )
    (tmp_path / "Dockerfile").write_text("FROM python:3.12\n", encoding="utf-8")

    gates, changed = sync_project_files(tmp_path, reg, include_comments=True, write_files=True)
    assert gates == ["py-lint", "py-lint-acid", "py-lint-pydantic", "deploy-lint", "comment-lint"]
    assert changed is True

    # Second run is idempotent
    _, changed2 = sync_project_files(tmp_path, reg, include_comments=True, write_files=False)
    assert changed2 is False

    # Adding Go triggers drift detection and adds go-lint
    (tmp_path / "main.go").write_text("package main\n", encoding="utf-8")
    gates3, changed3 = sync_project_files(tmp_path, reg, include_comments=True, write_files=True)
    assert "go-lint" in gates3
    assert changed3 is True

    # Removing Dockerfile drops deploy-lint
    (tmp_path / "Dockerfile").unlink()
    (tmp_path / ".github/workflows/quality-gates.yml").unlink()
    assert "deploy-lint" not in detect_project_gates(tmp_path, reg)


def test_skill_sync_validates_frontmatter_and_links(tmp_path: Path) -> None:
    src_root = tmp_path / "skills_src"
    target_root = tmp_path / "agents_skills"
    target_root.mkdir()

    good = src_root / "good-skill"
    good.mkdir(parents=True)
    (good / "SKILL.md").write_text(
        "---\nname: good-skill\ndescription: works\n---\n# Hi\n",
        encoding="utf-8",
    )

    bad = src_root / "bad-skill"
    bad.mkdir(parents=True)
    (bad / "SKILL.md").write_text("# No frontmatter\n", encoding="utf-8")

    issues, _ = sync_skills([src_root], [target_root], write_links=False)
    assert any(i.skill_name == "bad-skill" for i in issues)
    assert any(i.skill_name == "good-skill" and "not linked" in i.message for i in issues)

    _, actions = sync_skills([src_root], [target_root], write_links=True)
    assert any("good-skill" in a for a in actions)
    assert (target_root / "good-skill").is_symlink()


def test_render_readme_and_scaffold(tmp_path: Path) -> None:
    reg = load_registry(REGISTRY_PATH)
    md = render_readme(reg)
    assert "comment-lint" in md
    assert "`ACID009`" in md

    created = scaffold_linter_repo(tmp_path, "rust-lint", ["rust"], owner="yehey123")
    assert (created / "pyproject.toml").is_file()
    assert (created / ".github/workflows/rust-gate.yml").is_file()
    assert (created / "hooks/agy/hooks.json").is_file()
