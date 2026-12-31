"""Generate README catalog, GitHub Actions workflow, pre-commit config, and new linter scaffolds."""

from __future__ import annotations

from pathlib import Path

from lint_index.registry import LinterEntry, Registry


def render_readme(reg: Registry) -> str:
    """Render README.md catalog from *reg*."""
    lines = [
        "# lint-index",
        "",
        "Central machine-readable index (`registry.toml`), CI/pre-commit generator, and repo "
        "scaffolder for reusable multi-language quality gates.",
        "",
        "## Indexed Linters",
        "",
        "| Repo | Kind | Languages | Rules | Reusable GHA |",
        "|---|---|---|---|---|",
    ]
    for item in reg.linters:
        langs = ", ".join(item.languages)
        gha = f"`{item.gha_workflow}`" if item.gha_workflow else f"plugin for `{item.host}`"
        lines.append(
            f"| [{item.name}]({item.repo}) | `{item.kind}` | {langs} | {len(item.rules)} | {gha} |"
        )

    lines.extend(["", "## Rule Catalog", ""])
    for item in reg.linters:
        lines.extend(
            [
                f"### {item.name}",
                "",
                item.summary,
                "",
                "| Rule | Default | Description |",
                "|---|---|---|",
            ]
        )
        lines.extend(f"| `{rule.id}` | `{rule.severity}` | {rule.summary} |" for rule in item.rules)
        lines.append("")

    lines.extend(
        [
            "## CLI",
            "",
            "```bash",
            "lint-index list",
            "lint-index search secret",
            "lint-index gen-ci --gates py-lint,py-lint-acid,ts-lint,deploy-lint,comment-lint",
            "lint-index scaffold rust-lint --languages rust",
            "lint-index sync",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def generate_gha_workflow(reg: Registry, gate_names: list[str], *, mode: str = "diff") -> str:
    """Generate a .github/workflows/quality-gates.yml calling selected reusable gates."""
    lookup = reg.by_name()
    unknown = [g for g in gate_names if g not in lookup]
    if unknown:
        raise ValueError(f"Unknown linter(s) in registry: {', '.join(unknown)}")

    selected = [lookup[g] for g in gate_names]
    plugins_by_host: dict[str, list[str]] = {}
    for entry in selected:
        if entry.kind == "plugin" and entry.host and entry.pip_spec:
            plugins_by_host.setdefault(entry.host, []).append(entry.pip_spec)

    lines = [
        "name: Quality Gates",
        "",
        "on:",
        "  pull_request:",
        "  push:",
        "    branches: [main]",
        "",
        "permissions:",
        "  contents: read",
        "",
        "jobs:",
    ]
    for entry in selected:
        if entry.gha_workflow is None:
            continue
        job_id = entry.name.replace("-", "_")
        lines.append(f"  {job_id}:")
        lines.append(f"    uses: {entry.gha_workflow}")
        lines.append("    with:")
        lines.append(f'      mode: "{mode}"')
        if entry.name in plugins_by_host:
            specs = " ".join(plugins_by_host[entry.name])
            lines.append(f'      plugins: "{specs}"')
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def generate_pre_commit_config(reg: Registry, gate_names: list[str]) -> str:
    """Generate a .pre-commit-config.yaml referencing selected indexed repos."""
    lookup = reg.by_name()
    unknown = [g for g in gate_names if g not in lookup]
    if unknown:
        raise ValueError(f"Unknown linter(s) in registry: {', '.join(unknown)}")

    lines = ["repos:"]
    for name in gate_names:
        entry: LinterEntry = lookup[name]
        if not entry.pre_commit_hooks:
            continue
        lines.append(f"  - repo: {entry.repo}")
        lines.append(f"    rev: {reg.default_branch}")
        lines.append("    hooks:")
        lines.extend(f"      - id: {hook_id}" for hook_id in entry.pre_commit_hooks)
    return "\n".join(lines) + "\n"


def _scaffold_files(
    repo_dir: Path,
    name: str,
    pkg: str,
    gate_name: str,
    langs_str: str,
    owner: str,
) -> dict[Path, str]:
    return {
        repo_dir / "pyproject.toml": (
            '[build-system]\nrequires = ["setuptools>=68"]\n'
            'build-backend = "setuptools.build_meta"\n\n'
            f'[project]\nname = "{name}"\nversion = "0.1.0"\n'
            f'description = "Reusable quality gate for {langs_str}"\n'
            'requires-python = ">=3.11"\ndependencies = []\n\n'
            f'[project.scripts]\n{name} = "{pkg}.cli:main"\n\n'
            '[tool.setuptools.packages.find]\nwhere = ["src"]\n'
        ),
        repo_dir / f"src/{pkg}/__init__.py": (
            f'"""Quality gate for {langs_str}."""\n\n__version__ = "0.1.0"\n'
        ),
        repo_dir / f"src/{pkg}/cli.py": (
            '"""CLI stub for new quality gate."""\n\n'
            "from __future__ import annotations\n\n"
            "import argparse\n\n"
            "def main(argv: list[str] | None = None) -> int:\n"
            f'    parser = argparse.ArgumentParser(prog="{name}")\n'
            '    sub = parser.add_subparsers(dest="cmd", required=True)\n'
            '    sub.add_parser("check")\n'
            '    sub.add_parser("hook")\n'
            "    parser.parse_args(argv)\n"
            "    return 0\n"
        ),
        repo_dir / ".pre-commit-hooks.yaml": (
            f"- id: {name}\n  name: {name} quality gate\n"
            f"  entry: {name} check\n  language: python\n"
        ),
        repo_dir / f".github/workflows/{gate_name}.yml": (
            f"name: Reusable {name} Quality Gate\n\non:\n  workflow_call:\n    inputs:\n"
            '      mode:\n        type: string\n        default: "diff"\n\n'
            "permissions:\n  contents: read\n\njobs:\n  gate:\n"
            "    runs-on: ubuntu-latest\n    steps:\n"
            "      - uses: actions/checkout@v4\n      - uses: actions/setup-python@v5\n"
            '        with:\n          python-version: "3.12"\n'
            f'      - run: pip install "git+https://github.com/{owner}/{name}.git@main"\n'
            f"      - run: {name} check\n"
        ),
        repo_dir / "hooks/agy/plugin.json": (
            f'{{\n  "name": "{name}",\n  "description": "PostToolUse hook for {name}."\n}}\n'
        ),
        repo_dir / "hooks/agy/hooks.json": (
            f'{{\n  "{name}": {{\n    "enabled": true,\n    "PostToolUse": [\n'
            '      {\n        "matcher": "write_file|edit_file",\n        "hooks": [\n'
            f'          {{"type": "command", "command": "{name} hook --target agy", '
            '"timeout": 20}\n'
            "        ]\n      }\n    ]\n  }}\n}\n"
        ),
        repo_dir / "README.md": f"# {name}\n\nQuality gate for {langs_str}.\n",
    }


def scaffold_linter_repo(
    dest_dir: Path,
    name: str,
    languages: list[str],
    *,
    owner: str,
) -> Path:
    """Create a 4-surface standalone linter skeleton for a new language."""
    repo_dir = dest_dir / name
    pkg = name.replace("-", "_")
    gate_name = name.removesuffix("-lint") + "-gate"
    files = _scaffold_files(repo_dir, name, pkg, gate_name, ", ".join(languages), owner)
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return repo_dir
