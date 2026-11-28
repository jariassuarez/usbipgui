# Spec 0003: Thin Injectable OS Boundaries & Clean Imports

- **Status:** Implemented
- **Traces to:** `NFR-002`, `NFR-006`

## Problem statement

Currently:
- `src/services/server_service.py` and `src/services/client_service.py` hardcode
  `/sys/...` paths and `services.executor.run` directly, forcing tests to
  monkeypatch module globals.
- `Jinja2Templates(directory="templates")` is duplicated in `pages.py`,
  `server.py`, and `client.py`, and breaks when the process `cwd` is not `src/`.

## Requirements & acceptance criteria

1. **Thin injectable OS boundaries (KISS — no ceremony classes):**
   - Define a single `CommandRunner` callable type in `src/services/executor.py`:
     `Callable[[list[str], float], Awaitable[CommandResult]]` (with a protocol
     or default-timeout signature so `executor.run` satisfies it directly).
   - Service functions accept optional `runner: CommandRunner = run` and
     `sysfs_root: Path = Path("/sys")` keyword parameters.
   - Unit tests inject a fake `CommandRunner` and `sysfs_root=tmp_path` — no
     `SysfsReader` protocol, no `LinuxSysfsReader` class, and no class-based
     service wrappers.
2. **Single template instance (`src/templating.py`):**
   - Resolve `TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"`
     once and import `templates` in all routers.
3. **Working-directory independence:**
   - Configure `pyproject.toml` (`pythonpath = ["src"]` for pytest) and ensure
     `src/main.py` resolves static/template directories via `Path(__file__)`,
     so `pytest` and `uvicorn` work from the repository root.

## Explicit non-goals

- Introducing class-based service wrappers, DI containers, or `ports.py` adapter
  hierarchies for a two-path sysfs boundary.
- Supporting non-Linux sysfs layouts.
