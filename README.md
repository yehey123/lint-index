# lint-index

Central machine-readable index (`registry.toml`), CI/pre-commit generator, and repo scaffolder for reusable multi-language quality gates.

## Indexed Linters

| Repo | Kind | Languages | Rules | Reusable GHA |
|---|---|---|---|---|
| [py-lint](https://github.com/yehey123/py-lint) | `core` | python | 14 | `yehey123/py-lint/.github/workflows/python-gate.yml@main` |
| [py-lint-acid](https://github.com/yehey123/py-lint-acid) | `plugin` | python, sqlalchemy, alembic, fastapi, postgres, sqlite | 11 | plugin for `py-lint` |
| [py-lint-pydantic](https://github.com/yehey123/py-lint-pydantic) | `plugin` | python, pydantic | 6 | plugin for `py-lint` |
| [deploy-lint](https://github.com/yehey123/deploy-lint) | `gate` | dockerfile, compose, nginx, github-actions, shell | 19 | `yehey123/deploy-lint/.github/workflows/deploy-gate.yml@main` |
| [ts-lint](https://github.com/yehey123/ts-lint) | `gate` | typescript, javascript, nextjs, react | 7 | `yehey123/ts-lint/.github/workflows/ts-gate.yml@main` |
| [go-lint](https://github.com/yehey123/go-lint) | `gate` | go, sql | 8 | `yehey123/go-lint/.github/workflows/go-gate.yml@main` |
| [flutter-lint](https://github.com/yehey123/flutter-lint) | `gate` | dart, flutter | 8 | `yehey123/flutter-lint/.github/workflows/flutter-gate.yml@main` |
| [comment-lint](https://github.com/yehey123/comment-lint) | `gate` | python, typescript, javascript, go, dart, shell, dockerfile, yaml, nginx, sql | 3 | `yehey123/comment-lint/.github/workflows/comment-gate.yml@main` |
| [prompt-lint](https://github.com/yehey123/prompt-lint) | `gate` | markdown, prompt | 18 | `yehey123/prompt-lint/.github/workflows/prompt-gate.yml@main` |
| [diff-guard](https://github.com/yehey123/diff-guard) | `gate` | python, typescript, javascript, go, rust | 9 | `yehey123/diff-guard/.github/workflows/diff-guard.yml@main` |
| [prose-lint](https://github.com/yehey123/prose-lint) | `gate` | markdown, rst, asciidoc, text | 4 | `yehey123/prose-lint/.github/workflows/prose-gate.yml@main` |
| [lessons-lint](https://github.com/yehey123/lessons-lint) | `gate` | markdown | 5 | `yehey123/lessons-lint/.github/workflows/lessons-gate.yml@main` |
| [web-lint](https://github.com/yehey123/web-lint) | `core` | html, css, astro | 75 | `yehey123/web-lint/.github/workflows/web-gate.yml@main` |
| [spec-lint](https://github.com/yehey123/spec-lint) | `gate` | markdown | 9 | `yehey123/spec-lint/.github/workflows/spec-gate.yml@main` |
| [evidence-lint](https://github.com/yehey123/evidence-lint) | `gate` | markdown | 5 | `yehey123/evidence-lint/.github/workflows/evidence-gate.yml@main` |

## Rule Catalog

### py-lint

Framework-agnostic Python quality gate with RulePlugin entry-point discovery and ruff orchestration.

| Rule | Default | Description |
|---|---|---|
| `HYG001` | `error` | Leftover git merge or AI edit markers |
| `SUPP001` | `error` | Malformed inline suppression missing [RULE] or -- reason |
| `TYPE001` | `error` | Bare # type: ignore without explanatory reason |
| `TEST001` | `error` | Avoid .call_args[...] subscripting in pytest tests |
| `READ001` | `warning` | Function exceeds cognitive complexity, LOC, nesting, arg, or local variable budget |
| `READ002` | `error` | Broad/bare except swallowing exceptions without re-raise or logger.exception |
| `ASYNC001` | `error` | Unassigned asyncio.create_task() vulnerable to mid-flight GC |
| `ASYNC002` | `error` | Blocking sync I/O, sleep, or subprocess call directly inside async def |
| `ASYNC003` | `error` | Deprecated asyncio.get_event_loop() inside async def |
| `TIME001` | `error` | Naive datetime.now(), datetime.utcnow(), or local date.today() |
| `SOLID001` | `error` | Configured architectural layer forbidden import violation |
| `SOLID004` | `error` | Dynamic builtin __import__() call |
| `SOLID005` | `warning` | Fragile runtime type(x).__name__ == branching |
| `SOLID006` | `warning` | Duplicated module-level ALL_CAPS constant across modules |

### py-lint-acid

SQLAlchemy, Alembic, Postgres, SQLite ACID safety and FastAPI web-DB boundary plugin for py-lint.

| Rule | Default | Description |
|---|---|---|
| `ACID001` | `error` | Multiple .commit() calls inside one function (split transaction) |
| `ACID002` | `error` | Full .rollback() inside a service sharing a caller session (use begin_nested) |
| `ACID003` | `error` | External HTTP/SMTP/subprocess I/O mixed with DB session mutation |
| `ACID004` | `warning` | Read-check-modify on state/counter without with_for_update() or atomic UPDATE |
| `ACID005` | `error` | DB round-trip inside a loop (N+1 query) |
| `ACID006` | `warning` | Alembic migration missing downgrade() or leaving tenant user_id nullable |
| `ACID007` | `warning` | Multi-tenant SQLAlchemy model missing user_id column |
| `ACID008` | `error` | SQLite connect missing WAL/busy_timeout or multiple connections in one function |
| `ACID009` | `error` | Postgres session-level set_config(..., false) leaking GUC across pooled connections |
| `SOLID002` | `warning` | Fat route file performing excessive direct DB operations |
| `SOLID003` | `warning` | ORM model coupled to global config/settings or wall-clock datetime.now() |

### py-lint-pydantic

Pydantic v2 hygiene, secret masking, and boundary discipline plugin for py-lint.

| Rule | Default | Description |
|---|---|---|
| `PYD001` | `error` | Deprecated Pydantic v1 APIs (class Config, @validator, .parse_obj, .from_orm) |
| `PYD002` | `warning` | Secret/API-key/token field typed as plain str instead of SecretStr |
| `PYD003` | `error` | Mutable literal default ([], {}) on BaseModel field |
| `PYD004` | `warning` | Pydantic BaseModel defined inside domain/service layer instead of dataclass |
| `PYD005` | `warning` | Unvalidated Any field in Pydantic schema |
| `PYD006` | `warning` | Custom __init__ override on BaseModel subclass (use @model_validator) |

### deploy-lint

Deployment & infra gate orchestrating shellcheck, actionlint, and Docker/Compose/Nginx/GHA/Shell policies.

| Rule | Default | Description |
|---|---|---|
| `DKR001` | `error` | Final Docker stage missing USER directive (runs as root) |
| `DKR002` | `error` | Database migration embedded in container CMD/ENTRYPOINT |
| `DKR003` | `error` | Deprecated npm ci --only=production or CMD [npm, start] swallowing SIGTERM |
| `DKR004` | `warning` | Floating base image tag or apt-get install without --no-install-recommends |
| `DKR005` | `warning` | Final Docker stage missing HEALTHCHECK |
| `CMP001` | `error` | Plaintext fallback default secret/password in Docker Compose env |
| `CMP002` | `warning` | Unpinned Docker Compose service image tag |
| `NGX001` | `error` | Nginx config missing server_tokens off; |
| `NGX002` | `warning` | Nginx config missing client_max_body_size (1 MB default) |
| `NGX003` | `warning` | Nginx config missing X-Content-Type-Options: nosniff |
| `NGX004` | `warning` | Nginx proxy_pass missing X-Forwarded-Proto header |
| `GHA001` | `error` | GitHub Actions workflow missing top-level permissions: declaration |
| `GHA002` | `error` | Untrusted github.event.* interpolation risking script injection |
| `GHA003` | `warning` | Third-party GitHub Action not pinned to a 40-char commit SHA |
| `GHA006` | `error` | Reusable workflow job guards on github.event_name == 'workflow_call' instead of github.repository |
| `GHA007` | `error` | Scalar "$ARGS" passed to CLI in workflow run step instead of Bash array "${ARGS[@]}" |
| `SH001` | `error` | Shell script missing set -e / set -eu / set -euo pipefail |
| `SH002` | `warning` | mktemp used without trap ... EXIT cleanup handler |
| `SUPP001` | `error` | Malformed inline suppression missing [RULE] or -- reason |

### ts-lint

TypeScript / Next.js gate combining tsc, eslint, optional knip, and static XSS/secret/any checks.

| Rule | Default | Description |
|---|---|---|
| `TS001` | `error` | dangerouslySetInnerHTML or .innerHTML assignment (XSS hazard) |
| `TS002` | `error` | Bare @ts-ignore/@ts-nocheck or eslint-disable without -- reason |
| `TS003` | `error` | NEXT_PUBLIC_* secret/password/API-key exposed to client JS bundle |
| `TS004` | `warning` | Explicit any type escape in production code |
| `TS005` | `warning` | console.log() left in production code |
| `TS006` | `error` | Leftover merge or AI edit marker |
| `SUPP001` | `error` | Malformed inline suppression missing [RULE] or -- reason |

### go-lint

Go quality gate enforcing go.md standards alongside go vet, golangci-lint, and govulncheck.

| Rule | Default | Description |
|---|---|---|
| `GO001` | `error` | fmt.Errorf wrapping error with %v instead of %w |
| `GO002` | `error` | Direct sentinel error == comparison instead of errors.Is |
| `GO003` | `error` | SQL .up.sql migration missing a non-empty .down.sql pair |
| `GO004` | `error` | Business/DB logic inside cmd/*/main.go entry point |
| `GO005` | `warning` | Mixing sqlc queries and hand-written raw SQL in the same file |
| `GO006` | `warning` | Goroutine using context.Background() instead of lifetime-scoped ctx |
| `GO007` | `warning` | Scattered http.Error() calls instead of centralized httpx.Error() |
| `SUPP001` | `error` | Malformed inline suppression missing [RULE] or -- reason |

### flutter-lint

Flutter & Dart quality gate enforcing flutter.md standards alongside dart format and flutter analyze.

| Rule | Default | Description |
|---|---|---|
| `FLT001` | `error` | Unpinned production dependency (^, any, >=) in pubspec.yaml |
| `FLT002` | `error` | setState() called inside initState() |
| `FLT003` | `error` | Network call (http/Dio) inside Widget build() |
| `FLT004` | `error` | Controller/FocusNode allocated without matching .dispose() |
| `FLT005` | `warning` | Private Widget _build*() helper instead of StatelessWidget class |
| `FLT006` | `warning` | print() call in production Dart code |
| `FLT007` | `warning` | Bare // ignore: directive without -- reason |
| `SUPP001` | `error` | Malformed inline suppression missing [RULE] or -- reason |

### comment-lint

Language-agnostic lexer-backed comment linter and stripper blocking AI rationalizations and suppressions.

| Rule | Default | Description |
|---|---|---|
| `CMT001` | `error` | Inline comment present (preserves mandatory runtime/compiler directives) |
| `CMT002` | `error` | AI rationalization or deferral comment (intentionally, for now, workaround, TODO) |
| `CMT003` | `error` | Linter or typechecker suppression comment (noqa, type: ignore, eslint-disable, nolint) |

### prompt-lint

Deterministic prompt, subagent delegation, and SKILL.md quality gate.

| Rule | Default | Description |
|---|---|---|
| `PRM001` | `warning` | Unstructured multi-intent user ramble triggering read-back gate |
| `PRM002` | `warning` | Mutation request missing concrete file/symbol/URL anchor |
| `PRM003` | `warning` | Dangling deictic reference on fresh or post-compaction turn |
| `PRM004` | `warning` | Mutation request missing verification or done oracle |
| `PRM005` | `warning` | Vague quality or performance verb without metric or anchor |
| `PRM006` | `warning` | Major refactor/migration request missing constraints or non-goals |
| `PRM007` | `warning` | Bug-fix request missing repro or actual-vs-expected behavior |
| `PRM008` | `warning` | Destructive or irreversible action missing safety/target boundary |
| `SUB001` | `error` | Subagent prompt too short or missing concrete anchor |
| `SUB002` | `error` | Read/research subagent prompt missing explicit return contract |
| `SUB003` | `error` | Write/implementer subagent prompt missing verification command |
| `SUB004` | `error` | Subagent prompt exceeds 6KB raw context dump limit |
| `SUB005` | `error` | Subagent commit prompt missing email-free attribution rule or containing email in trailer |
| `SKL001` | `error` | SKILL.md missing YAML frontmatter or required name/description |
| `SKL002` | `error` | SKILL.md frontmatter description exceeds 160-char catalog budget |
| `SKL003` | `warning` | SKILL.md exceeds 4KB without references/ split |
| `SKL004` | `error` | Broken @import path or dangling symlink in skill directory |
| `SKL005` | `error` | Agent markdown frontmatter uses allowedTools instead of tools |

### diff-guard

Git diff gate blocking debug leftovers, skipped/deleted tests, and silent error swallowing.

| Rule | Default | Description |
|---|---|---|
| `SLP003` | `error` | Leftover debug breakpoint statement or stray print/console.log added in diff |
| `SLP004` | `error` | Test skipped or assertion deleted without replacement in diff |
| `SLP005` | `error` | Silent error-swallowing except/catch block added in diff |
| `SHG001` | `error` | brew install without HOMEBREW_NO_INSTALL_CLEANUP=1 and HOMEBREW_NO_AUTO_UPDATE=1 |
| `SHG002` | `error` | BSD sed -i missing empty backup extension on macOS |
| `SHG003` | `error` | Shell loop redirecting 2>&1 directly into a data file |
| `SHG004` | `error` | git commit in worktree outside $HOME without PYENV_VERSION |
| `SHG006` | `error` | Running subfolder Python script importing src.* by file path instead of python3 -m |
| `SHG007` | `error` | Do not bypass git hooks with --no-verify or -n |

### prose-lint

Technical prose gate blocking chatbot artifacts, smart quotes, heading emojis, and echo bullets.

| Rule | Default | Description |
|---|---|---|
| `PRS001` | `error` | Chatbot artifact phrase in technical documentation |
| `PRS002` | `error` | Curly or smart quotes outside code spans |
| `PRS003` | `error` | Decorative emoji in Markdown heading |
| `PRS004` | `error` | Bold-label echo bullet repeating its own heading word |

### lessons-lint

Deterministic linter, atomic ID allocator, and enforcement coverage tracker for cross-agent lessons.md.

| Rule | Default | Description |
|---|---|---|
| `LSN001` | `error` | Malformed lesson entry not matching - L-NNN [tag] ... |
| `LSN002` | `error` | Duplicate L-NNN lesson ID |
| `LSN003` | `error` | Broken lineage/merge pointer or merge cycle |
| `LSN004` | `error` | enforced:<id> does not match any known lint-index rule or hook |
| `LSN005` | `warning` | Active lesson missing enforced:<id> or manual:<reason> tag |

### web-lint

Web design, colour, typography, accessibility, SEO, and dist asset budget gate for HTML, CSS, and Astro.

| Rule | Default | Description |
|---|---|---|
| `CLR001` | `error` | Theme mode uses more than 3 chromatic hue clusters |
| `CLR002` | `error` | Theme mode defines more than 6 chromatic tokens |
| `CLR003` | `error` | Colour token chroma exceeds 0.28 |
| `CLR004` | `error` | Tinted neutrals span more than 90 degrees of hue |
| `CLR005` | `error` | Foreground/background contrast ratio below 4.50 in theme base |
| `CLR006` | `error` | Dark mode --bg lightness exceeds 0.22 |
| `CLR007` | `error` | --cta-bg lacks >= 25deg hue or >= 0.15 lightness distinction |
| `CLR008` | `error` | Raw chromatic literal used instead of semantic CSS token |
| `CLR009` | `error` | Colour token declared in one theme base but missing in the other |
| `CLR010` | `error` | Neutral token chroma exceeds 0.015 in theme base |
| `CLR011` | `error` | Theme base missing matching color-scheme declaration |
| `CLR012` | `error` | CSS gradient() function disallowed |
| `CLR013` | `error` | Status row/badge styled with chromatic background fill (text-only status color allowed) |
| `CTA001` | `error` | --cta-bg lightness differs from --surface by less than 0.350 |
| `CTA002` | `error` | var(--cta-bg) used outside primary CTA selector |
| `CTA003` | `error` | Multiple data-cta="primary" elements in one document |
| `SPC001` | `error` | Spacing/sizing literal violates rhythm grid |
| `SPC002` | `error` | --space-default must be at least 2 x --space-tight |
| `SPC003` | `error` | Excessive distinct spacing values in layout |
| `SPC004` | `error` | Paragraph margin-bottom below minimum ratio to font-size |
| `SPC005` | `error` | Disallowed spacing unit or magic pixel value |
| `LAY001` | `error` | [data-scroll-region='primary'] missing overflow-y: auto/scroll |
| `LAY002` | `error` | Nested [data-scroll-region] inside another [data-scroll-region] |
| `LAY003` | `error` | Element height exceeds 125vh/dvh |
| `LAY004` | `error` | Mobile 390px overflow or unwrapped single-row rail flex |
| `LAY005` | `error` | Primary scroll-region document lacks bounded max-width (<= 1680px / 105rem) |
| `ICO001` | `error` | UI <svg> must use viewBox="0 0 24 24" |
| `ICO002` | `error` | Stroke <svg> must use stroke-width="1.75" |
| `ICO003` | `error` | Stroke <svg> must use stroke="currentColor" |
| `ICO004` | `error` | Icon-only interactive element missing accessible label |
| `ICO005` | `error` | Rail nav item missing data-tooltip, title, or aria-label |
| `ICO006` | `error` | Unicode emoji disallowed inside UI element |
| `NAV001` | `error` | Rail toggle requires a brand mark |
| `NAV002` | `error` | Rail toggle must declare aria-expanded="true|false" |
| `NAV003` | `error` | Primary <nav> missing aria-current="page" or aria-selected="true" |
| `NAV004` | `error` | Primary CTA hit target dimension below 40px |
| `NAV005` | `error` | Redundant view-label echo inside <main> duplicating active <nav> label |
| `TYP001` | `error` | Prose max-width must be within 45ch..75ch |
| `TYP002` | `error` | Font-size below minimum readable threshold |
| `TYP003` | `error` | Heading hierarchy ratio violation (h2 vs body/h1) |
| `TYP004` | `error` | Heading/UI label text must not end with a period |
| `TYP005` | `error` | Dark-mode font-weight must be >= 400 |
| `TYP006` | `error` | External Google Fonts disallowed in dist/.astro |
| `FLW001` | `error` | Document with <main> and <nav> requires [data-cta="primary"] |
| `FLW002` | `error` | Panel/view needs shell CTA or local action control |
| `FLW003` | `error` | data-flow-next target id not found |
| `FLW004` | `error` | Primary mailto CTA must include subject= |
| `FLW005` | `error` | Giscus script must use async or lazy loading |
| `FLW006` | `error` | Nav item data-priority is out of order |
| `SEO001` | `error` | Full document must have a non-empty <title> |
| `SEO002` | `error` | Dist HTML must include <meta name="description"> |
| `SEO003` | `error` | Dist HTML must include <link rel="canonical"> |
| `SEO004` | `error` | Dist HTML must include og:title and og:description |
| `SEO005` | `error` | Dist root must contain robots.txt and sitemap |
| `SEO006` | `error` | Invalid JSON-LD in <script type='application/ld+json'> |
| `A11Y001` | `error` | <html lang="..."> is required |
| `A11Y002` | `error` | <h1> is required and heading levels must not skip |
| `A11Y003` | `error` | <img> must have an alt attribute |
| `A11Y004` | `error` | <main> landmark is required |
| `A11Y005` | `error` | Interactive element must have accessible text or label |
| `SEC001` | `error` | Forbidden CV or personal disclosure phrase |
| `SEC002` | `error` | tel: links are disallowed |
| `SEC003` | `error` | <a target="_blank"> must include rel="noopener" |
| `SLP101` | `error` | Disallowed AI-slop cliche phrase |
| `SLP102` | `error` | Skill-bar or <progress> meter disallowed |
| `SLP103` | `error` | Unicode emoji disallowed in content element |
| `SLP104` | `error` | Lorem ipsum, TODO:, or TBD disallowed |
| `SLP105` | `error` | Placeholder social proof name disallowed |
| `PRF001` | `error` | Project card must contain <a> or data-demo |
| `LNK001` | `error` | In-page link target id not found |
| `LNK002` | `error` | Bare unlinked URL in visible text or URL link overriding color to neutral --ink/white |
| `AST001` | `error` | JS asset exceeds byte budget |
| `AST002` | `error` | CSS asset exceeds byte budget |
| `AST003` | `error` | Image asset exceeds byte budget |
| `SUPP001` | `error` | Malformed ignore directive missing [RULE] or -- reason |

### spec-lint

Requirements specification gate enforcing testable, unambiguous, and complete REQUIREMENTS.md.

| Rule | Default | Description |
|---|---|---|
| `SPEC001` | `error` | Missing required top-level section in REQUIREMENTS.md |
| `SPEC002` | `error` | No stable requirement IDs found |
| `SPEC003` | `error` | Ambiguous or untestable requirement statement |
| `SPEC004` | `error` | Requirement missing acceptance criteria |
| `SPEC005` | `error` | Unresolved placeholder (TODO/TBD/FIXME) |
| `SPEC006` | `error` | Unresolved decision log entry |
| `SPEC007` | `error` | Vague quantifier or subjective term without measurable bound |
| `SPEC008` | `error` | Missing REQUIREMENTS.md or empty specification |
| `SUPP001` | `error` | Malformed inline suppression missing [RULE] or -- reason |

### evidence-lint

Evidence-based reporting gate enforcing verifiable claims, tool outputs, and no unverified assertions.

| Rule | Default | Description |
|---|---|---|
| `EVID001` | `error` | Unverified completion or test claim without observed command output |
| `EVID002` | `error` | Fabricated or extrapolated metric, count, or timing |
| `EVID003` | `error` | Uncited file path or symbol name not observed in session |
| `EVID004` | `error` | Missing or incomplete Gate Receipt on gated task completion |
| `SUPP001` | `error` | Malformed inline suppression missing [RULE] or -- reason |

## CLI

```bash
lint-index list
lint-index search secret
lint-index gen-ci --gates py-lint,py-lint-acid,ts-lint,deploy-lint,comment-lint
lint-index scaffold rust-lint --languages rust
lint-index sync
```
