# Spec 0001: Tooling, Packaging & Testing Harness

- **Status:** Implemented
- **Traces to:** `NFR-002`, `NFR-003`

## Problem statement

USBIP GUI currently tracks dependencies only in `requirements.txt` and has no
`pyproject.toml`, lockfile, test suite, linter, formatter, type checker, or CI
workflow. As a result, regressions in parsers, routers, and services cannot be
caught automatically.

## Requirements & acceptance criteria

1. **Project metadata (`pyproject.toml`):**
   - Declare Python `>=3.10`, runtime dependencies matching `requirements.txt`,
     and a `dev` optional dependency group (`pytest`, `pytest-asyncio`,
     `pytest-cov`, `httpx`, `ruff`, `mypy`).
   - Generate and commit `uv.lock` (keep `requirements.txt` synchronized or
     generated so `install.sh` continues to work without breaking existing
     deployments).
2. **Static analysis configuration:**
   - Configure `ruff` (lint + format) targeting Python 3.10+ over `src` and
     `tests`.
   - Configure `mypy` over `src` with explicit typing rules.
3. **Test suite scaffolding (`tests/`):**
   - Mirror `src/` layout: `tests/parsers/`, `tests/services/`,
     `tests/routers/`, and `tests/support/`.
   - Provide shared fakes/builders in `tests/support/` (fake command runner,
     captured `usbip` CLI output fixtures).
   - Register `integration` marker for optional tests requiring real Linux
     USB/IP kernel modules; exclude them by default.
4. **CI workflow (`.github/workflows/ci.yml`):**
   - Run `ruff check`, `ruff format --check`, `mypy`, `pytest`, and `bash -n`
     on pull requests and pushes to `main`.

## Edge cases & constraints

- `install.sh` installs dependencies using `pip install -r requirements.txt`;
  do not remove `requirements.txt` until `install.sh` is updated in Spec 0005.
- Default `pytest` runs must pass in unprivileged Linux containers with no
  `usbip` binary or `sudo` installed.

## Explicit non-goals

- Publishing to PyPI.
- Rewriting `src/` architecture (handled in Spec 0002 and Spec 0003).
