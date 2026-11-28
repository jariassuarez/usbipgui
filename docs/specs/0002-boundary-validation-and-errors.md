# Spec 0002: Boundary Validation, Explicit Errors & HTMX Hygiene

- **Status:** Implemented
- **Traces to:** `FR-102`, `FR-103`, `FR-105`, `FR-106`, `FR-202`, `FR-203`,
  `FR-205`, `NFR-004`, `SR-002`

## Problem statement

Currently:
- Untrusted inputs (`busid`, `host`, `port`) are interpolated directly into
  `usbip` CLI flags without validation (`SR-002`).
- `src/routers/server.py` (`start_daemon`, `stop_daemon`) swallows exceptions
  with `except Exception: pass` and redirects to `/server/status`.
- `src/services/server_service.py` (`start`) launches `usbipd` without `-D`
  (`--daemon`) and silently ignores non-zero exit codes.
- `src/services/client_service.py` (`list_remote`) raises `UsbipError` when a
  reachable host simply has zero exportable devices, causing dead template code
  and an `except Exception` hack in `POST /client/attach`.
- `POST /client/attach` runs `list_remote` and `list_attached` sequentially and
  leaks `error` into the OOB-swapped `#attached-ports` partial (duplicating
  error banners).
- `src/routers/server.py` duplicates the bind/unbind handler body.
- `src/templates/server/page.html` and `src/templates/client/page.html` perform
  SSR data loading AND immediately re-fetch via `hx-trigger="load"`, firing
  duplicate `sudo` subprocesses on every page load.
- Routers use the deprecated Starlette `TemplateResponse("name", {"request": ...})`
  signature.

## Requirements & acceptance criteria

1. **Single validation module (`src/validators.py`):**
   - Implement `validate_busid`, `validate_host`, `validate_port`, and
     `validate_tcp_port` enforcing the exact rules in
     [docs/requirements.md](../requirements.md#4-security-requirements) (`SR-002`).
   - Raise `ValidationError(UsbipError)` with an actionable message on invalid
     input before spawning any subprocess.
2. **Explicit error handling & daemon startup:**
   - `server_service.start()` invokes `["usbipd", "-D", f"--tcp-port={usbip_port}"]`,
     checks `result.ok`, and verifies the daemon PID is present (raising
     `UsbipError` otherwise).
   - `POST /server/daemon/start` and `POST /server/daemon/stop` render
     `server/_daemon_status.html` directly with any `UsbipError` surfaced in
     `error` rather than swallowing exceptions and redirecting.
   - Collapse `bind_device` and `unbind_device` into a single shared helper in
     `src/routers/server.py`.
3. **Clean client empty state, parallel refresh, and OOB error isolation:**
   - `client_service.list_remote(host)` returns `[]` when the command succeeds
     with no exportable devices (no fake exception).
   - `POST /client/attach` refreshes `list_remote` and `list_attached`
     concurrently via `asyncio.gather(..., return_exceptions=True)` and passes
     `ports_error` separately so an attach error is never duplicated into
     `#attached-ports`.
4. **Eliminate double page-load subprocesses & deprecated Starlette API:**
   - Remove redundant `hx-trigger="load"` attributes from SSR-populated
     containers in `server/page.html` and `client/page.html`.
   - Use `templates.TemplateResponse(request=request, name=..., context=...)`
     across all routers.

## Explicit non-goals

- Adding authentication or rate limiting.
- Changing HTMX target IDs or visual design.
