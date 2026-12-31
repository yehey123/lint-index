"""Health checks for local linter repos, registry, global hooks, and sibling gates."""

from __future__ import annotations

import subprocess

from lint_index.doctor.discovery import discover_linters
from lint_index.doctor.models import (
    GLOBAL_PRE_COMMIT_LINTERS,
    HARDCODED_USER_RE,
    POST_TOOL_USE_LINTERS,
    DoctorFinding,
)
from lint_index.doctor.runner import format_findings, run_doctor

__all__ = [
    "DoctorFinding",
    "GLOBAL_PRE_COMMIT_LINTERS",
    "HARDCODED_USER_RE",
    "POST_TOOL_USE_LINTERS",
    "discover_linters",
    "format_findings",
    "run_doctor",
    "subprocess",
]
