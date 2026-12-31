from __future__ import annotations

from pathlib import Path

import pytest

from lint_index.cli import main
from lint_index.registry import _default_registry_path

REPO_REGISTRY = Path(__file__).resolve().parents[1] / "registry.toml"


def test_default_registry_path_from_foreign_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    path = _default_registry_path()
    assert path == REPO_REGISTRY
    assert path.is_file()


def test_cli_list_from_foreign_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["list"]) == 0
    assert "Total:" in capsys.readouterr().out
