# Spec 0005: Service Operations, Defaults & Health Endpoint

- **Status:** Implemented
- **Traces to:** `NFR-005`, `SR-003`, `SR-006`, `OR-001`, `OR-002`, `OR-003`,
  `OR-004`

## Problem statement

Several operational inconsistencies exist today:
- `run.sh` defaults `USBIPGUI_PORT` to `8000`, while `src/config.py`,
  `install.sh`, and `README.md` default to `8080`.
- There is no `/health` endpoint for systemd/reverse-proxy liveness checks.
- `install.sh` creates `/var/log/usbipgui` and prints a log file path even
  though systemd logs directly to `journald`.

## Requirements & acceptance criteria

1. **Unify default port to `8080` (`NFR-005`):**
   - Update `run.sh` default from `8000` to `8080` to match `src/config.py`,
     `install.sh`, and `README.md`.
2. **Add `GET /health` endpoint (`OR-004`):**
   - Return `200 OK` JSON `{"status": "ok"}` without invoking `sudo`,
     `usbip`, or `modprobe`.
3. **Align `install.sh` and `uninstall.sh` (`OR-001`, `OR-002`, `SR-003`):**
   - Remove the misleading log-file path in `install.sh` summary (direct
     operators to `journalctl -u usbipgui`).
   - Keep `/etc/sudoers.d/90-usbipgui` synchronized with `src/services/executor.py`.
   - Validate `run.sh`, `install.sh`, and `uninstall.sh` with `bash -n`.

## Explicit non-goals

- Building `.deb` / `.rpm` packages or Docker images (USB/IP requires host
  kernel modules).
- Vendoring Tailwind CSS build toolchains (defer to a future spec if offline
  LAN bundling is requested).
- Automating TLS certificates or reverse-proxy installation.
