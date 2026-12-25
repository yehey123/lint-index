"""Tests for lint-index registry, search, CI generation, sync, and scaffolding."""

from __future__ import annotations

from pathlib import Path

from lint_index.generators import (
    generate_gha_workflow,
    generate_pre_commit_config,
    render_readme,
    scaffold_linter_repo,
)
from lint_index.registry import load_registry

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


def test_render_readme_and_scaffold(tmp_path: Path) -> None:
    reg = load_registry(REGISTRY_PATH)
    md = render_readme(reg)
    assert "comment-lint" in md
    assert "`ACID009`" in md

    created = scaffold_linter_repo(tmp_path, "rust-lint", ["rust"], owner="yehey123")
    assert (created / "pyproject.toml").is_file()
    assert (created / ".github/workflows/rust-gate.yml").is_file()
    assert (created / "hooks/agy/hooks.json").is_file()
