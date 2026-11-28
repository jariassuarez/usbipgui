from pathlib import Path

import parsers.local_list as local_list_parser
from config import settings
from errors import UsbipError
from models.server import DaemonStatus, LocalDevice
from services import sysfs
from services.executor import CommandRunner, run, run_checked
from validators import validate_busid, validate_tcp_port


async def get_status(
    *,
    runner: CommandRunner = run,
    sysfs_root: Path = sysfs.SYSFS_ROOT,
) -> DaemonStatus:
    module_loaded = sysfs.is_module_loaded("usbip_host", sysfs_root=sysfs_root)
    pid = await _find_daemon_pid(runner)
    return DaemonStatus(
        host_module_loaded=module_loaded,
        is_running=pid is not None,
        pid=pid,
    )


async def start(
    usbip_port: int | None = None,
    *,
    runner: CommandRunner = run,
    sysfs_root: Path = sysfs.SYSFS_ROOT,
) -> DaemonStatus:
    port = validate_tcp_port(settings.usbip_port if usbip_port is None else usbip_port)
    if not sysfs.is_module_loaded("usbip_host", sysfs_root=sysfs_root):
        await run_checked(runner, ["modprobe", "usbip_host"], "Failed to load usbip_host module")

    pid = await _find_daemon_pid(runner)
    if pid is None:
        await run_checked(runner, ["usbipd", "-D", f"--tcp-port={port}"], "Failed to start usbipd")
        pid = await _find_daemon_pid(runner)
        if pid is None:
            raise UsbipError("usbipd exited without leaving a running daemon process")

    return DaemonStatus(
        host_module_loaded=sysfs.is_module_loaded("usbip_host", sysfs_root=sysfs_root),
        is_running=True,
        pid=pid,
    )


async def stop(
    *,
    runner: CommandRunner = run,
    sysfs_root: Path = sysfs.SYSFS_ROOT,
) -> DaemonStatus:
    result = await runner(["pkill", "-x", "usbipd"])
    if not result.ok and result.returncode != 1:
        # pkill returns 1 when no process matched, which is idempotent
        raise UsbipError(f"Failed to stop usbipd: {result.detail}")
    return DaemonStatus(
        host_module_loaded=sysfs.is_module_loaded("usbip_host", sysfs_root=sysfs_root),
        is_running=False,
        pid=None,
    )


async def list_devices(
    *,
    runner: CommandRunner = run,
    sysfs_root: Path = sysfs.SYSFS_ROOT,
) -> list[LocalDevice]:
    result = await run_checked(runner, ["usbip", "list", "--local"], "Failed to list USB devices")
    devices = local_list_parser.parse(result.stdout)
    exported = sysfs.exported_busids(sysfs_root=sysfs_root)
    for device in devices:
        device.is_exported = device.busid in exported
    return devices


async def bind(busid: str, *, runner: CommandRunner = run) -> None:
    await _set_export_state("bind", busid, runner)


async def unbind(busid: str, *, runner: CommandRunner = run) -> None:
    await _set_export_state("unbind", busid, runner)


async def _set_export_state(action: str, busid: str, runner: CommandRunner) -> None:
    clean_busid = validate_busid(busid)
    await run_checked(
        runner,
        ["usbip", action, f"--busid={clean_busid}"],
        f"Failed to {action} {clean_busid}",
    )


async def _find_daemon_pid(runner: CommandRunner) -> int | None:
    result = await runner(["pgrep", "-x", "usbipd"])
    if not result.ok or not result.stdout:
        return None
    first_pid = result.stdout.splitlines()[0].strip()
    return int(first_pid) if first_pid.isdigit() else None
