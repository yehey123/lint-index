"""CLI entry point for lint-index."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lint_index.generators import (
    generate_gha_workflow,
    generate_pre_commit_config,
    render_readme,
    scaffold_linter_repo,
)
from lint_index.registry import load_registry


def _default_registry_path() -> Path:
    cwd_reg = Path.cwd() / "registry.toml"
    if cwd_reg.is_file():
        return cwd_reg
    return Path(__file__).resolve().parents[2] / "registry.toml"


def _cmd_list(reg_path: Path) -> int:
    reg = load_registry(reg_path)
    for item in reg.linters:
        langs = ",".join(item.languages)
        print(f"{item.name:18s} [{item.kind:6s}] rules={len(item.rules):2d}  langs={langs}")
    print(f"Total: {len(reg.linters)} linters, {sum(len(i.rules) for i in reg.linters)} rules")
    return 0


def _cmd_search(reg_path: Path, query: str) -> int:
    reg = load_registry(reg_path)
    hits = reg.search(query)
    if not hits:
        print(f"No matches for {query!r}")
        return 1
    for linter, rule in hits:
        if rule is None:
            print(f"{linter.name:18s} [{linter.kind}] {linter.summary}")
        else:
            print(f"{linter.name:18s} {rule.id:10s} [{rule.severity:7s}] {rule.summary}")
    return 0


def _cmd_gen_ci(reg_path: Path, gates_csv: str, mode: str, out_dir: Path | None) -> int:
    reg = load_registry(reg_path)
    gates = [g.strip() for g in gates_csv.split(",") if g.strip()]
    try:
        gha = generate_gha_workflow(reg, gates, mode=mode)
        pc = generate_pre_commit_config(reg, gates)
    except ValueError as exc:
        print(f"lint-index error: {exc}", file=sys.stderr)
        return 2
    if out_dir is not None:
        gha_path = out_dir / ".github/workflows/quality-gates.yml"
        pc_path = out_dir / ".pre-commit-config.yaml"
        gha_path.parent.mkdir(parents=True, exist_ok=True)
        gha_path.write_text(gha, encoding="utf-8")
        pc_path.write_text(pc, encoding="utf-8")
        print(f"Wrote {gha_path} and {pc_path}")
    else:
        print("# --- .github/workflows/quality-gates.yml ---")
        print(gha)
        print("# --- .pre-commit-config.yaml ---")
        print(pc)
    return 0


def _cmd_sync(reg_path: Path, projects_dir: Path | None) -> int:
    reg = load_registry(reg_path)
    readme_path = reg_path.parent / "README.md"
    readme_path.write_text(render_readme(reg), encoding="utf-8")
    print(f"Synced {readme_path} ({len(reg.linters)} linters)")
    if projects_dir is not None:
        missing = [item.name for item in reg.linters if not (projects_dir / item.name).is_dir()]
        if missing:
            print(f"Missing local sibling repos: {', '.join(missing)}", file=sys.stderr)
            return 1
    return 0


def _cmd_scaffold(reg_path: Path, name: str, languages_csv: str, dest: Path) -> int:
    reg = load_registry(reg_path)
    langs = [x.strip() for x in languages_csv.split(",") if x.strip()]
    created = scaffold_linter_repo(dest, name, langs, owner=reg.owner)
    print(f"Scaffolded new linter repo at {created}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI main."""
    parser = argparse.ArgumentParser(prog="lint-index")
    parser.add_argument("--registry", type=Path, default=_default_registry_path())
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List all indexed linters.")
    s_p = sub.add_parser("search", help="Search linters and rules.")
    s_p.add_argument("query")

    g_p = sub.add_parser("gen-ci", help="Generate GHA workflow and pre-commit config.")
    g_p.add_argument("--gates", required=True, help="Comma-separated linter names.")
    g_p.add_argument("--mode", choices=("diff", "all"), default="diff")
    g_p.add_argument("--out-dir", type=Path, default=None)

    sy_p = sub.add_parser("sync", help="Regenerate README.md from registry.toml.")
    sy_p.add_argument("--projects-dir", type=Path, default=None)

    sc_p = sub.add_parser("scaffold", help="Scaffold a new 4-surface linter repo.")
    sc_p.add_argument("name")
    sc_p.add_argument("--languages", required=True)
    sc_p.add_argument("--dest", type=Path, default=Path.cwd().parent)

    args = parser.parse_args(argv)
    if args.cmd == "list":
        return _cmd_list(args.registry)
    if args.cmd == "search":
        return _cmd_search(args.registry, args.query)
    if args.cmd == "gen-ci":
        return _cmd_gen_ci(args.registry, args.gates, args.mode, args.out_dir)
    if args.cmd == "sync":
        return _cmd_sync(args.registry, args.projects_dir)
    return _cmd_scaffold(args.registry, args.name, args.languages, args.dest)


if __name__ == "__main__":
    raise SystemExit(main())
