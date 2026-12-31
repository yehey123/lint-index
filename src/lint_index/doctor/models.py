"""Doctor finding model and shared linter constants."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class DoctorFinding:
    """Single diagnostic finding emitted by lint-index doctor."""

    linter: str
    code: str
    severity: str
    message: str


HARDCODED_USER_RE = re.compile(r"/Users/[A-Za-z0-9._-]+/")


POST_TOOL_USE_LINTERS = frozenset(
    {
        "prose-lint",
        "diff-guard",
        "web-lint",
        "spec-lint",
        "lessons-lint",
        "py-lint",
        "comment-lint",
    }
)


GLOBAL_PRE_COMMIT_LINTERS = frozenset(
    {
        "diff-guard",
        "prose-lint",
        "lessons-lint",
        "prompt-lint",
        "web-lint",
        "spec-lint",
        "py-lint",
        "comment-lint",
    }
)
