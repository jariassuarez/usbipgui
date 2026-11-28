# USBIP GUI Requirements

This document defines the functional, non-functional, security, and operational
requirements for **USBIP GUI**, a Linux web interface for managing USB/IP
server and client operations.

Requirements are numbered for traceability in pull requests, tests, and
[phased specifications](specs/README.md):

- `FR-*` — Functional Requirements
- `NFR-*` — Non-Functional Requirements
- `SR-*` — Security Requirements
- `OR-*` — Operational & Deployment Requirements

---

## 1. Scope & Context

USBIP GUI provides a lightweight, browser-accessible control plane over the
Linux `usbip` / `usbipd` utilities and `/sys` kernel interfaces so operators can
export local USB devices (Server mode) and attach remote USB devices (Client
mode) without manually running CLI commands.

### Target environment

- **OS:** Linux with kernel USB/IP support (`usbip_core`, `usbip_host`,
  `vhci_hcd`) and `linux-tools` (`usbip`, `usbipd`).
- **Runtime:** Python 3.10+, FastAPI, Uvicorn, Jinja2, HTMX 2.x.
- **Privileges:** Root or dedicated service user (`usbipgui`) with scoped
  passwordless `sudo -n` rules.

---

## 2. Functional Requirements

### 2.1 Navigation & Dashboard

- **FR-001 (Dashboard):** `GET /` shall render a landing page allowing the
  operator to navigate to Server Mode (`/server`) and Client Mode (`/client`).
- **FR-002 (Server Page):** `GET /server` shall render the Server Mode page
  displaying daemon/kernel-module status and local USB devices, handling errors
  gracefully without returning HTTP 500 on expected `usbip` failures.
- **FR-003 (Client Page):** `GET /client` shall render the Client Mode page
  displaying VHCI module status, a remote host lookup form, and currently
  attached virtual ports.

### 2.2 Server Mode (`/server`)

- **FR-101 (Daemon & Module Status):** `GET /server/status` shall report
  whether `usbip_host` is loaded (`/sys/module/usbip_host`), whether `usbipd`
  is running, and its PID when running.
- **FR-102 (Start Daemon):** `POST /server/daemon/start` shall load
  `usbip_host` if not loaded, start `usbipd` on the configured
  `USBIPGUI_USBIP_PORT` (default `3240`) if not already running, and return
  updated status (or a clear error message if startup fails).
- **FR-103 (Stop Daemon):** `POST /server/daemon/stop` shall terminate `usbipd`
  cleanly, treating "not running" (`pkill` exit code `1`) as idempotent success,
  and report any actual failure clearly.
- **FR-104 (List Local Devices):** `GET /server/devices` shall run
  `usbip list --local`, parse bus ID, vendor/product IDs, and vendor/product
  names, and mark each device's `is_exported` state from
  `/sys/bus/usb/drivers/usbip-host`.
- **FR-105 (Bind Device):** `POST /server/devices/{busid}/bind` shall bind the
  specified local USB device (`usbip bind --busid=<busid>`) and return the
  refreshed device list fragment, displaying any error inline.
- **FR-106 (Unbind Device):** `POST /server/devices/{busid}/unbind` shall
  unbind the specified local USB device (`usbip unbind --busid=<busid>`) and
  return the refreshed device list fragment, displaying any error inline.

### 2.3 Client Mode (`/client`)

- **FR-201 (VHCI Status & Load):** Client mode shall detect whether `vhci_hcd`
  is loaded (`/sys/module/vhci_hcd`), and `POST /client/module/load` shall load
  `vhci-hcd` via `modprobe` idempotently.
- **FR-202 (List Remote Devices):** `GET /client/list?host=<host>` shall run
  `usbip list --remote=<host>`, parse exportable devices, and render either the
  device list or an informative empty/error state.
- **FR-203 (Attach Remote Device):** `POST /client/attach` (form fields `host`,
  `busid`) shall attach the remote device (`usbip attach --remote=<host>
  --busid=<busid>`), refresh the remote device list without failing if no
  exportable devices remain, and trigger an HTMX out-of-band (OOB) refresh of
  attached ports.
- **FR-204 (List Attached Ports):** `GET /client/ports` shall run `usbip port`
  and parse all in-use ports, supporting both standard output (with
  `usbip://<host>:<port>/<busid>`) and degraded output (when `libusbip` record
  files are missing and `unknown host` is reported).
- **FR-205 (Detach Attached Port):** `POST /client/detach` (form field `port`)
  shall detach the specified virtual port (`usbip detach --port=<port>`) and
  return the refreshed attached-ports fragment, displaying any error inline.

### 2.4 Parser Robustness

- **FR-301 (Multi-level Bus IDs):** Parsers shall support standard and nested
  USB hub bus IDs (for example `1-3`, `1-2.4`, `3-1.2.1`) and provide an
  HTML-safe identifier (`busid_safe`).
- **FR-302 (Distro & Kernel Variations):** Parsers shall tolerate whitespace
  and formatting differences across Debian/Ubuntu, Raspberry Pi OS, and Fedora
  `linux-tools` builds without crashing on unrecognized lines.

---

## 3. Non-Functional Requirements

- **NFR-001 (Responsiveness & Timeouts):** All external commands shall run
  asynchronously (`asyncio.create_subprocess_exec`) with a bounded timeout
  (default 30 seconds) so a hung `usbip` call cannot block the event loop.
- **NFR-002 (Deterministic Testability):** All parsers, models, services, and
  HTTP routes shall be testable offline without root privileges, `sudo`, or
  loaded USB/IP kernel modules by injecting OS boundaries.
- **NFR-003 (Code Quality Gates):** The codebase shall maintain automated
  linting (`ruff`), formatting (`ruff format`), static type checking (`mypy`),
  and unit/API tests (`pytest`) with Python 3.10+ compatibility.
- **NFR-004 (Graceful Degradation):** Missing binaries (`FileNotFoundError`),
  timeouts (`asyncio.TimeoutError`), or non-zero command exit codes shall raise
  typed `UsbipError` exceptions and render human-readable error banners rather
  than unhandled stack traces.
- **NFR-005 (Configuration Consistency):** All runtime defaults (bind host
  `0.0.0.0`, web port `8080`, USB/IP port `3240`, `use_sudo=True`,
  `log_level="info"`) shall be consistent across `src/config.py`, `run.sh`,
  `install.sh`, and `README.md`.
- **NFR-006 (Working-Directory Independence):** Importing and running the
  application shall not break when invoked outside `src/` (for example from the
  repository root or via `pytest`).

---

## 4. Security Requirements

- **SR-001 (No Shell Execution):** Subprocess execution shall never use
  `shell=True` or `create_subprocess_shell`. All arguments shall be passed as an
  explicit `list[str]`.
- **SR-002 (Strict Input Validation):** All untrusted inputs reaching `usbip`
  or `usbipd` commands shall be validated at the HTTP/service boundary:
  - `busid`: must match strict USB bus ID syntax (`^\d+-\d+(?:\.\d+)*$`).
  - `host`: must be a valid IPv4 address, IPv6 address, or hostname; must never
    start with `-` or contain whitespace/control characters.
  - `port`: must be a non-negative integer (`0 <= port <= 255`).
  - `usbip_port`: must be a valid TCP port (`1 <= usbip_port <= 65535`).
- **SR-003 (Least-Privilege Sudoers):** When `USBIPGUI_USE_SUDO=true`, commands
  shall run with `sudo -n` (non-interactive) and only invoke the minimal
  allowlist of binaries configured in `/etc/sudoers.d/90-usbipgui`. Read-only
  commands that do not require elevation (`pgrep`, `lsmod`, `cat`, `ls`) shall
  not use `sudo`.
- **SR-004 (XSS Protection):** All dynamic values (device vendor/product names,
  hostnames, error messages, bus IDs) rendered in Jinja2 templates shall remain
  HTML-escaped; `| safe` is prohibited on untrusted or command-derived data.
- **SR-005 (No Hardcoded Secrets):** No credentials, tokens, or passwords shall
  be stored in source code, scripts, or templates.
- **SR-006 (Network Exposure Awareness):** Documentation and service
  configuration shall clearly note that USBIP GUI has no built-in
  authentication and should be bound to `127.0.0.1`, a trusted management VLAN,
  or placed behind an authenticating reverse proxy.

---

## 5. Operational & Deployment Requirements

- **OR-001 (Systemd Service Installer):** `install.sh` shall idempotently
  provision a dedicated unprivileged `usbipgui` user, virtual environment under
  `/opt/usbipgui`, validated `/etc/sudoers.d/90-usbipgui` (`visudo -c`), and
  `usbipgui.service` logging to `journald`.
- **OR-002 (Clean Uninstaller):** `uninstall.sh` shall stop/disable the service
  and remove the unit file, sudoers file, `/opt/usbipgui`, service user, and
  log directory cleanly.
- **OR-003 (Environment Configuration):** All runtime settings shall be
  configurable via `USBIPGUI_*` environment variables (`USBIPGUI_HOST`,
  `USBIPGUI_PORT`, `USBIPGUI_USBIP_PORT`, `USBIPGUI_USE_SUDO`,
  `USBIPGUI_LOG_LEVEL`).
- **OR-004 (Health Check):** A lightweight health endpoint (`GET /health`)
  shall be provided for service supervision and reverse-proxy probes without
  spawning privileged subprocesses (see [Spec 0005](specs/0005-service-packaging-and-operations.md)).

---

## 6. Explicit Non-Goals (YAGNI)

The following are intentionally out of scope unless a new specification is
approved:

- Windows or macOS USB/IP server/client support.
- Built-in user accounts, RBAC, or OAuth/OIDC login (delegated to reverse proxy
  or network boundary).
- Client-side SPA framework (React/Vue/Svelte) or WebSocket push streaming.
- Persistent database or multi-host fleet orchestration.
- Automatic firewall (`ufw`/`iptables`) mutation during install.
