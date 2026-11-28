# Spec 0004: Parser Contracts & USB/IP Output Compatibility

- **Status:** Implemented
- **Traces to:** `FR-104`, `FR-202`, `FR-204`, `FR-301`, `FR-302`

## Problem statement

USB/IP CLI output varies across Linux kernel versions, distributions (Ubuntu,
Debian, Raspberry Pi OS, Fedora), and runtime states (such as missing
`libusbip` record files producing degraded `usbip port` output). Additionally,
`busid_safe` is duplicated across `LocalDevice` and `RemoteDevice` (where it is
unused) and leaks HTML ID formatting into domain models.

## Requirements & acceptance criteria

1. **Authoritative parser contract:**
   - `local_list.parse(output: str) -> list[LocalDevice]`
   - `remote_list.parse(output: str) -> list[RemoteDevice]`
   - `port_list.parse(output: str) -> list[AttachedPort]`
   - Pure, deterministic, side-effect-free functions that return `[]` on empty
     or unrecognized output.
2. **Delete `busid_safe` from domain models and parsers:**
   - Remove `busid_safe` from `LocalDevice`, `RemoteDevice`, `local_list.py`,
     and `remote_list.py`.
   - Format the HTML row ID in `src/templates/server/_device_list.html` using
     Jinja2 (`{{ device.busid | replace('.', '-') }}`).
3. **IPv6 host support in `port_list.parse`:**
   - Parse both bracketed IPv6 (`usbip://[fe80::1]:3240/1-3`) and IPv4/hostname
     (`usbip://192.168.1.1:3240/1-3`) URLs without truncating at the first `:`.
4. **Captured fixture corpus (`tests/support/fixtures.py`):**
   - Cover standard output, multi-hub bus IDs (`1-2.4.1`), missing vendor/product
     separator, descriptions with extra colons, degraded `unknown host` output,
     IPv6 hosts, and empty outputs.

## Explicit non-goals

- Parsing `lsusb` or raw `/sys/bus/usb/devices` attributes beyond what `usbip`
  exposes.
