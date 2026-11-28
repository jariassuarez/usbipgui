# Development Guide

USBIP GUI is a Python 3.10+ Linux web application (FastAPI, Jinja2, HTMX,
Pydantic) for managing USB/IP server and client operations. Source lives in
`src/`, tests in `tests/`, requirements in [docs/requirements.md](docs/requirements.md),
and phased specifications in [docs/specs/](docs/specs/README.md).

This guide is the working agreement for humans and AI agents. It applies to
every change, including refactors, template updates, and deployment script
edits.

## Engineering principles

These principles are normative for every change, including refactors. A pull
request that departs from one must justify the exception in its description.

| Principle | Why it matters for AI coding | What it means in this repository |
|---|---|---|
| **KISS — Keep It Simple** | Prevents unnecessarily complicated implementations. | Choose the smallest design and implementation that satisfies the stated requirement. Keep server-rendered HTML + HTMX simple; prefer plain functions and `Path` parameters over ceremony classes. |
| **DRY — Don't Repeat Yourself** | Prevents duplicated code and inconsistent behavior. | Keep one authoritative implementation of each rule, regex, validator, default port, and template setup; reuse existing models, parsers, services, and test fakes. |
| **SOLID** | Keeps modules and responsibilities maintainable. | Keep parsers, services, routers, and system adapters behind narrow contracts; inject command execution (`CommandRunner`) and `sysfs_root: Path` instead of hardcoding OS calls inside business logic. |
| **Separation of concerns** | Prevents UI/HTTP, business logic, parsing, and OS/subprocess I/O from becoming entangled. | Keep HTTP/HTMX routing and templates, domain models, CLI output parsers, service orchestration, and subprocess/sysfs I/O in their own layers. |
| **YAGNI — You Aren't Gonna Need It** | Prevents AI from building features you haven't requested. | Build only what the specification requests; record deferred ideas (for example multi-user auth, WebSockets, Windows clients) as explicit non-goals. |

Apply the principles through the six-stage workflow and the rules below: KISS and
YAGNI in design, DRY in reuse and refactoring, SOLID and separation of concerns
in module boundaries, and all five in review and completion.

## Non-negotiables

1. **Specification first.** Do not guess requirements. Restate the request,
   acceptance criteria, edge cases, and constraints before writing code. Ask
   when a requirement is ambiguous.
2. **Test-driven development.** Write a failing test before implementation.
   Verify it fails for the expected reason, then make the smallest change that
   passes. Refactor only with tests green.
3. **Small, incremental changes.** Implement one feature at a time. One concern
   per change. Do not mix behavior changes, refactors, template restyling,
   formatting, and dependency updates, and avoid unrelated changes.
4. **Preserve behavior unless explicitly asked to change it.** Never overwrite
   working functionality unnecessarily; refactors must be behavior-preserving
   and covered by tests before and after.
5. **Never weaken tests to get green.** Do not delete assertions, loosen regex
   or status-code checks, add skips, or over-mock to make a test pass. Fix the
   cause.
6. **Never claim a check passed without running it.** Report the exact command,
   exit status, and any relevant failure output.
7. **Report unverified assumptions.** If something could not be executed
   locally (real `usbip` / `usbipd` binaries, Linux kernel modules
   `usbip_host` / `vhci_hcd`, `sudo -n`, systemd installation), say so
   explicitly.
8. **Review the complete diff before declaring completion.** Include
   architecture tradeoffs and known limitations in the final report.
9. **Apply the engineering principles.** KISS, DRY, SOLID, separation of
   concerns, and YAGNI are mandatory. Do not duplicate business logic, entangle
   layers, or add capabilities the specification does not request.

## Branch and pull-request policy

- `main` is the primary branch (or `develop` once an integration branch is
  introduced). Never force-push or commit unreviewed feature work directly to
  `main`.
- Use short-lived branches:
  `feat/<topic>`, `fix/<topic>`, `refactor/<topic>`, `test/<topic>`,
  `docs/<topic>`, `chore/<topic>`.
- A pull request description states: the specification or requirement IDs, the
  engineering-principles check, the RED evidence (failing test and command), the
  implementation summary, validation commands and results, documentation
  updates, architectural tradeoffs, and unverified assumptions.
- All configured CI checks (`ruff check`, `ruff format --check`, `mypy`,
  `pytest`, and `bash -n`) must pass before merge.

## Six-stage workflow

1. **Understand:** Restate the requirement and acceptance criteria (referencing
   `FR-*`, `NFR-*`, `SR-*`, or `docs/specs/000X-*.md`). Read touched code paths,
   templates, tests, and scripts. List edge cases, error paths, and non-goals.
2. **Design:** Plan responsibilities, interfaces, and dependency direction
   before coding. Favor the simplest design that deletes complexity (KISS,
   YAGNI) rather than adding wrapper layers.
3. **Test (RED):** Write the smallest failing unit/API test expressing the
   required behavior or reproducing the bug. Confirm it fails for the expected
   reason.
4. **Implement (GREEN):** Write the smallest production change that makes tests
   pass. Reuse existing validators, parsers, template setup, and test fakes.
5. **Refactor:** With tests green, remove duplication and simplify without
   changing behavior.
6. **Validate:** Run targeted tests, full suite, `ruff`, `mypy`, and `bash -n`
   (when scripts change). Inspect the complete `git diff` and report results
   plus unverified hardware/kernel assumptions.

## Architecture rules

Follow a layered, modular architecture with dependencies pointing inward toward
domain models and pure parsers.

### Boundaries

- `src/models/` — Pydantic domain models (`LocalDevice`, `DaemonStatus`,
  `RemoteDevice`, `AttachedPort`). No FastAPI, Jinja2, HTML-formatting helpers,
  subprocess, or filesystem concerns.
- `src/validators.py` — single source of truth for boundary input validation
  (`busid`, `host`, `port`, `usbip_port`) per `SR-002`.
- `src/parsers/` — pure, deterministic functions transforming `usbip` command
  stdout into domain models (`local_list.py`, `remote_list.py`, `port_list.py`).
  No subprocess calls, no sysfs reads, no FastAPI imports.
- `src/services/` — orchestration of server and client USB/IP operations
  (`server_service.py`, `client_service.py`) and command execution
  (`executor.py`). Accepts injectable `runner: CommandRunner` and
  `sysfs_root: Path` defaults so OS boundaries stay thin and testable. No
  FastAPI `Request` / `Response` or template rendering.
- `src/routers/` — HTTP and HTMX adapter layer (`pages.py`, `server.py`,
  `client.py`). Validates HTTP inputs, delegates to services, and renders
  Jinja2 templates via `src/templating.py`. No `subprocess`, `/sys` checks, or
  `usbip` CLI argument construction.
- `src/templates/` and `src/static/` — presentation layer (Jinja2 HTML
  fragments and HTMX attributes). Keep presentation logic (such as HTML ID
  formatting) here, not in domain models.
- `src/config.py` — single source of truth for `USBIPGUI_*` settings via
  `pydantic-settings`.
- `run.sh`, `install.sh`, `uninstall.sh` — deployment and systemd/sudoers
  provisioning scripts. Keep defaults (port `8080`) and allowed sudoers
  commands synchronized with `src/config.py` and `src/services/executor.py`.

Dependencies point inward:

```text
routers / templates  ──▶  services  ──▶  parsers / validators  ──▶  models
                             │
                             ▼
                  executor.run / sysfs_root (OS boundary)
```

Do not introduce import cycles, and never import `routers` from `services`,
`parsers`, `validators`, or `models`.

## Testing rules

- Tests mirror `src/` under `tests/`:
  - `tests/parsers/test_local_list.py`, `test_remote_list.py`, `test_port_list.py`
  - `tests/services/test_executor.py`, `test_server_service.py`, `test_client_service.py`
  - `tests/routers/test_pages.py`, `test_server.py`, `test_client.py`
  - `tests/test_validators.py`
  - `tests/support/` for shared fake `CommandRunner` and captured `usbip`
    stdout fixtures.
- Fake only at the OS boundary (`CommandRunner` and `sysfs_root=tmp_path`),
  never internal parsers or models.
- Never require live `usbip`, `usbipd`, `sudo`, or Linux kernel modules in the
  default test suite. Mark hardware tests `@pytest.mark.integration`.
- Every parser or router bug fix includes a regression test with the exact
  failing fixture.

## Quality and security rules

Follow [docs/requirements.md](docs/requirements.md#4-security-requirements)
(`SR-001`–`SR-006`):

- Never invoke a shell (`create_subprocess_shell` / `shell=True`).
- Validate untrusted boundary inputs through `src/validators.py` before
  constructing CLI flags (`SR-002`).
- Keep `/etc/sudoers.d/90-usbipgui` synchronized with `src/services/executor.py`
  (`SR-003`).
- Handle errors explicitly; never swallow exceptions with
  `except Exception: pass`. Propagate `UsbipError` / `ValidationError` and
  render actionable messages.
- Rely on Jinja2 autoescaping; never use `| safe` on command output or
  user-supplied inputs (`SR-004`).
- Annotate public functions, models, and protocols with Python 3.10+ typing;
  `mypy` is blocking.

## Required commands

```bash
uv sync --frozen --extra dev                                  # install locked env
uv run --frozen --extra dev ruff check src tests              # lint
uv run --frozen --extra dev ruff format --check src tests     # format
uv run --frozen --extra dev mypy src                          # type check
uv run --frozen --extra dev pytest -q                         # full test suite
uv run --frozen --extra dev pytest tests/parsers/ -q          # targeted tests
uv run --frozen --extra dev pytest -q --cov=src --cov-report=term-missing
bash -n run.sh install.sh uninstall.sh                        # shell syntax check
uv lock --check                                               # when deps change
```

Note: Live `usbip` / `usbipd` / `modprobe` / `systemd` execution cannot be
verified without Linux USB/IP kernel modules and root privileges; always report
that explicitly.

## Definition of done

- [ ] Specification and acceptance criteria are stated.
- [ ] RED test was added and observed failing for the expected reason.
- [ ] Implementation is the smallest change that satisfies the tests.
- [ ] Targeted tests, full `pytest` suite, `ruff`, `mypy`, and `bash -n` pass.
- [ ] Documentation is updated for route, config, sudoers, or behavior changes.
- [ ] Complete `git diff` was reviewed; unrelated changes removed.
- [ ] Engineering-principles check (KISS/YAGNI/DRY/SOLID/SoC) and security
      hygiene (`SR-001`–`SR-006`) verified.
- [ ] Completion report states changes, commands run with exit statuses,
      tradeoffs, and unverified hardware/kernel assumptions.
