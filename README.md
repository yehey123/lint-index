# lint-index

Central machine-readable index (`registry.toml`), CI/pre-commit generator, and repo scaffolder for reusable multi-language quality gates.

## Indexed Linters

| Repo | Kind | Languages | Rules | Reusable GHA |
|---|---|---|---|---|
| [py-lint](https://github.com/yehey123/py-lint) | `core` | python | 14 | `yehey123/py-lint/.github/workflows/python-gate.yml@main` |
| [py-lint-acid](https://github.com/yehey123/py-lint-acid) | `plugin` | python, sqlalchemy, alembic, fastapi, postgres, sqlite | 11 | plugin for `py-lint` |
| [py-lint-pydantic](https://github.com/yehey123/py-lint-pydantic) | `plugin` | python, pydantic | 6 | plugin for `py-lint` |
| [deploy-lint](https://github.com/yehey123/deploy-lint) | `gate` | dockerfile, compose, nginx, github-actions, shell | 16 | `yehey123/deploy-lint/.github/workflows/deploy-gate.yml@main` |
| [ts-lint](https://github.com/yehey123/ts-lint) | `gate` | typescript, javascript, nextjs, react | 6 | `yehey123/ts-lint/.github/workflows/ts-gate.yml@main` |
| [go-lint](https://github.com/yehey123/go-lint) | `gate` | go, sql | 7 | `yehey123/go-lint/.github/workflows/go-gate.yml@main` |
| [flutter-lint](https://github.com/yehey123/flutter-lint) | `gate` | dart, flutter | 7 | `yehey123/flutter-lint/.github/workflows/flutter-gate.yml@main` |
| [comment-lint](https://github.com/yehey123/comment-lint) | `gate` | python, typescript, javascript, go, dart, shell, dockerfile, yaml, nginx, sql | 3 | `yehey123/comment-lint/.github/workflows/comment-gate.yml@main` |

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
| `SH001` | `error` | Shell script missing set -e / set -eu / set -euo pipefail |
| `SH002` | `warning` | mktemp used without trap ... EXIT cleanup handler |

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

### comment-lint

Language-agnostic lexer-backed comment linter and stripper blocking AI rationalizations and suppressions.

| Rule | Default | Description |
|---|---|---|
| `CMT001` | `error` | Inline comment present (preserves mandatory runtime/compiler directives) |
| `CMT002` | `error` | AI rationalization or deferral comment (intentionally, for now, workaround, TODO) |
| `CMT003` | `error` | Linter or typechecker suppression comment (noqa, type: ignore, eslint-disable, nolint) |

## CLI

```bash
lint-index list
lint-index search secret
lint-index gen-ci --gates py-lint,py-lint-acid,ts-lint,deploy-lint,comment-lint
lint-index scaffold rust-lint --languages rust
lint-index sync
```
