"""Command line entry point for lint-index."""

from __future__ import annotations

from pathlib import Path

from lint_index.cli.app import (
    _build_parser,
    _cmd_detect,
    _cmd_doctor,
    _cmd_gen_ci,
    _cmd_list,
    _cmd_scaffold,
    _cmd_search,
    _cmd_sync,
    _cmd_sync_project,
    _cmd_sync_skills,
)


def main(argv: list[str] | None = None) -> int:
    """CLI main."""
    args = _build_parser().parse_args(argv)
    if args.cmd == "list":
        return _cmd_list(args.registry)
    if args.cmd == "search":
        return _cmd_search(args.registry, args.query)
    if args.cmd == "gen-ci":
        return _cmd_gen_ci(args.registry, args.gates, args.mode, args.out_dir)
    if args.cmd == "detect":
        return _cmd_detect(args.registry, args.project, args.with_comments)
    if args.cmd == "sync-project":
        return _cmd_sync_project(
            args.registry,
            args.project,
            mode=args.mode,
            include_comments=args.with_comments,
            write_files=args.write,
        )
    if args.cmd == "sync-skills":
        sources = args.source or [Path.home() / "Documents/skills"]
        targets = args.target or [Path.home() / ".agents/skills"]
        return _cmd_sync_skills(sources, targets, write_links=args.write)
    if args.cmd == "sync":
        return _cmd_sync(args.registry, args.projects_dir)
    if args.cmd == "doctor":
        return _cmd_doctor(
            args.registry,
            projects_dir=args.projects_dir,
            home_dir=args.home,
            homebox_dir=args.homebox,
            fmt=args.format,
            run_sibling_gates=not args.no_sibling_gates,
        )
    return _cmd_scaffold(args.registry, args.name, args.languages, args.dest)


__all__ = ["main"]
