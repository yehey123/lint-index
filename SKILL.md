---
name: lint-sync
description: Auto-detect a repository's active programming languages/frameworks and sync its reusable quality-gate GitHub Actions and pre-commit hooks from yehey123/lint-index on git init or when languages are added/removed. Also audits and syncs SKILL.md directories across the AI suite.
---

# Skill: lint-sync

Keep any repository's quality gates automatically in sync with the languages actually present in the codebase — adding gates when a new language/framework is introduced and dropping gates when one is removed.

## When to Run
- Immediately after `git init` on a new project.
- Before committing whenever files of a new language/framework are added or removed (e.g., adding Go/Flutter/TypeScript/SQLAlchemy/Pydantic/Dockerfile to a repo).
- Whenever adding or editing a `SKILL.md` in `~/Documents/skills/` or a standalone skill repo.

## Commands

### 1. Detect Active Gates for a Project
```bash
PYTHONPATH=/Users/yehey/projects/lint-index/src python3 -m lint_index detect . --with-comments
```

### 2. Check or Sync Project Quality Gates (Idempotent)
```bash
# Dry-run check (exits 1 if gates drifted from detected languages):
PYTHONPATH=/Users/yehey/projects/lint-index/src python3 -m lint_index sync-project . --with-comments

# Apply updates to .github/workflows/quality-gates.yml and .pre-commit-config.yaml:
PYTHONPATH=/Users/yehey/projects/lint-index/src python3 -m lint_index sync-project . --with-comments --write
```

### 3. Wire as a Pre-Commit Drift Guard
Add to `.pre-commit-config.yaml` (or `.githooks/pre-commit`) so commits alert whenever a language is added or removed without updating gates:
```yaml
  - repo: local
    hooks:
      - id: lint-sync-check
        name: check quality gates match project languages
        entry: python3 -m lint_index sync-project . --with-comments
        language: system
        pass_filenames: false
```

### 4. Audit & Sync Skills Across Your AI Suite
```bash
# Audit SKILL.md frontmatter + detect unlinked/broken skill symlinks:
PYTHONPATH=/Users/yehey/projects/lint-index/src python3 -m lint_index sync-skills \
  --source ~/Documents/skills \
  --source ~/projects/lint-index \
  --target ~/.agents/skills

# Auto-create missing symlinks:
PYTHONPATH=/Users/yehey/projects/lint-index/src python3 -m lint_index sync-skills \
  --source ~/Documents/skills \
  --source ~/projects/lint-index \
  --target ~/.agents/skills \
  --write
```

### 5. Scaffold a New Language Linter
When adopting a language not yet in `registry.toml`:
```bash
PYTHONPATH=/Users/yehey/projects/lint-index/src python3 -m lint_index scaffold <lang>-lint --languages <lang>
```
