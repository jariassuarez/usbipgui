from pathlib import Path

import parsers.port_list as port_list_parser
import parsers.remote_list as remote_list_parser
from models.client import AttachedPort, RemoteDevice
from services import sysfs
from services.executor import CommandRunner, run, run_checked
from validators import validate_busid, validate_host, validate_port


def is_module_loaded(*, sysfs_root: Path = sysfs.SYSFS_ROOT) -> bool:
    return sysfs.is_module_loaded("vhci_hcd", sysfs_root=sysfs_root)


async def load_module(
    *,
    runner: CommandRunner = run,
    sysfs_root: Path = sysfs.SYSFS_ROOT,
) -> None:
    if is_module_loaded(sysfs_root=sysfs_root):
        return
    await run_checked(runner, ["modprobe", "vhci-hcd"], "Failed to load vhci-hcd module")


async def list_remote(
    host: str,
    *,
    runner: CommandRunner = run,
) -> list[RemoteDevice]:
    clean_host = validate_host(host)
    result = await run_checked(
        runner,
        ["usbip", "list", f"--remote={clean_host}"],
        f"Cannot reach {clean_host}",
    )
    return remote_list_parser.parse(result.stdout)


async def attach(
    host: str,
    busid: str,
    *,
    runner: CommandRunner = run,
) -> None:
    clean_host = validate_host(host)
    clean_busid = validate_busid(busid)
    await run_checked(
        runner,
        ["usbip", "attach", f"--remote={clean_host}", f"--busid={clean_busid}"],
        f"Failed to attach {clean_busid} from {clean_host}",
    )


async def detach(port: int, *, runner: CommandRunner = run) -> None:
    clean_port = validate_port(port)
    await run_checked(
        runner,
        ["usbip", "detach", f"--port={clean_port}"],
        f"Failed to detach port {clean_port}",
    )


async def list_attached(
    *,
    runner: CommandRunner = run,
    sysfs_root: Path = sysfs.SYSFS_ROOT,
) -> list[AttachedPort]:
    if not is_module_loaded(sysfs_root=sysfs_root):
        return []
    result = await run_checked(runner, ["usbip", "port"], "Failed to list attached ports")
    return port_list_parser.parse(result.stdout)
