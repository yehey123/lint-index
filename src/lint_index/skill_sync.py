"""Audit and sync SKILL.md directories across AI agent skill directories."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---", re.DOTALL)
_NAME_RE = re.compile(r"^name:\s*(.+)$", re.MULTILINE)
_DESC_RE = re.compile(r"^description:\s*(.+)$", re.MULTILINE)


@dataclass(frozen=True)
class SkillAuditIssue:
    """A validation or symlink-sync issue found during skill auditing."""

    skill_name: str
    path: Path
    message: str


def _validate_skill_md(skill_dir: Path) -> list[SkillAuditIssue]:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [SkillAuditIssue(skill_dir.name, skill_md, "Missing SKILL.md")]
    text = skill_md.read_text(encoding="utf-8", errors="ignore")
    fm = _FRONTMATTER_RE.match(text)
    if fm is None:
        return [SkillAuditIssue(skill_dir.name, skill_md, "Missing YAML frontmatter `---`")]
    body = fm.group(1)
    issues: list[SkillAuditIssue] = []
    if not _NAME_RE.search(body):
        issues.append(SkillAuditIssue(skill_dir.name, skill_md, "Frontmatter missing `name:`"))
    if not _DESC_RE.search(body):
        issues.append(
            SkillAuditIssue(skill_dir.name, skill_md, "Frontmatter missing `description:`")
        )
    return issues


def discover_skill_dirs(source_roots: list[Path]) -> dict[str, Path]:
    """Find all skill directories containing `SKILL.md` under *source_roots*."""
    found: dict[str, Path] = {}
    for root in source_roots:
        resolved = root.expanduser().resolve()
        if not resolved.exists():
            continue
        if (resolved / "SKILL.md").is_file():
            found[resolved.name] = resolved
            continue
        if resolved.is_dir():
            for child in sorted(resolved.iterdir()):
                if child.is_dir() and (child / "SKILL.md").is_file():
                    found[child.name] = child.resolve()
    return found


def _sync_target_dir(
    t_root: Path,
    skills: dict[str, Path],
    *,
    write_links: bool,
) -> tuple[list[SkillAuditIssue], list[str]]:
    issues = [
        SkillAuditIssue(entry.name, entry, f"Broken skill symlink -> {entry.readlink()}")
        for entry in sorted(t_root.iterdir())
        if entry.is_symlink() and not entry.exists()
    ]
    actions: list[str] = []
    for name, src_dir in sorted(skills.items()):
        link = t_root / name
        if link.exists() or link.is_symlink():
            if link.is_symlink() and link.resolve() != src_dir:
                issues.append(
                    SkillAuditIssue(
                        name,
                        link,
                        f"Symlink points to {link.resolve()} instead of {src_dir}",
                    )
                )
            continue
        if write_links:
            link.symlink_to(src_dir)
            actions.append(f"linked {link} -> {src_dir}")
        else:
            issues.append(SkillAuditIssue(name, link, f"Skill `{name}` not linked into {t_root}"))
    return issues, actions


def sync_skills(
    source_roots: list[Path],
    target_dirs: list[Path],
    *,
    write_links: bool = False,
) -> tuple[list[SkillAuditIssue], list[str]]:
    """Audit skills for valid frontmatter + broken/missing symlinks; optionally create symlinks."""
    skills = discover_skill_dirs(source_roots)
    issues: list[SkillAuditIssue] = []
    actions: list[str] = []

    for skill_dir in skills.values():
        issues.extend(_validate_skill_md(skill_dir))

    for target_root in target_dirs:
        t_root = target_root.expanduser()
        if not t_root.exists():
            continue
        t_issues, t_actions = _sync_target_dir(t_root, skills, write_links=write_links)
        issues.extend(t_issues)
        actions.extend(t_actions)

    return issues, actions
