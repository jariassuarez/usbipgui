from pathlib import Path

import pytest
from tests.support.fakes import FakeRunner, make_sysfs
from tests.support.fixtures import LOCAL_LIST_MULTI

from errors import UsbipError
from services import server_service
from services.executor import CommandResult
from validators import ValidationError


async def test_get_status_running(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, modules=["usbip_host"])
    runner = FakeRunner([CommandResult(0, "4321", "")])

    status = await server_service.get_status(runner=runner, sysfs_root=sysfs)
    assert status.host_module_loaded is True
    assert status.is_running is True
    assert status.pid == 4321


async def test_get_status_handles_multiline_pgrep_output(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, modules=["usbip_host"])
    runner = FakeRunner([CommandResult(0, "4321\n4322", "")])

    status = await server_service.get_status(runner=runner, sysfs_root=sysfs)
    assert status.is_running is True
    assert status.pid == 4321


async def test_start_loads_module_and_launches_usbipd_daemon(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, modules=[])
    calls: list[list[str]] = []

    def handler(cmd: list[str]) -> CommandResult:
        calls.append(cmd)
        if cmd == ["modprobe", "usbip_host"]:
            (sysfs / "module" / "usbip_host").mkdir(parents=True, exist_ok=True)
            return CommandResult(0, "", "")
        if cmd == ["pgrep", "-x", "usbipd"]:
            # First check: not running; second check after start: running
            return CommandResult(0, "9001", "") if len(calls) > 2 else CommandResult(1, "", "")
        if cmd == ["usbipd", "-D", "--tcp-port=3240"]:
            return CommandResult(0, "", "")
        raise AssertionError(f"Unexpected cmd: {cmd}")

    runner = FakeRunner(handler=handler)
    status = await server_service.start(usbip_port=3240, runner=runner, sysfs_root=sysfs)

    assert status.host_module_loaded is True
    assert status.is_running is True
    assert status.pid == 9001
    assert ["usbipd", "-D", "--tcp-port=3240"] in calls


async def test_start_raises_when_usbipd_fails(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, modules=["usbip_host"])
    runner = FakeRunner(
        [
            CommandResult(1, "", ""),  # pgrep: not running
            CommandResult(1, "", "Address already in use"),  # usbipd -D fails
        ]
    )

    with pytest.raises(UsbipError, match="Address already in use"):
        await server_service.start(usbip_port=3240, runner=runner, sysfs_root=sysfs)


async def test_start_rejects_invalid_tcp_port(tmp_path: Path) -> None:
    runner = FakeRunner()
    with pytest.raises(ValidationError):
        await server_service.start(usbip_port=70000, runner=runner, sysfs_root=tmp_path)
    assert runner.calls == []


async def test_stop_treats_not_running_as_idempotent(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, modules=["usbip_host"])
    runner = FakeRunner([CommandResult(1, "", "")])

    status = await server_service.stop(runner=runner, sysfs_root=sysfs)
    assert status.is_running is False
    assert status.pid is None


async def test_stop_raises_on_pkill_error(tmp_path: Path) -> None:
    runner = FakeRunner([CommandResult(2, "", "permission denied")])
    with pytest.raises(UsbipError, match="permission denied"):
        await server_service.stop(runner=runner, sysfs_root=tmp_path)


async def test_list_devices_marks_exported_from_sysfs(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, exported=["1-2.4.1", "1-10:1.0", "bind", "unbind"])
    runner = FakeRunner([CommandResult(0, LOCAL_LIST_MULTI, "")])

    devices = await server_service.list_devices(runner=runner, sysfs_root=sysfs)
    by_id = {d.busid: d for d in devices}
    assert by_id["1-2.4.1"].is_exported is True
    assert by_id["1-10"].is_exported is False


async def test_list_devices_falls_back_to_exit_code_on_empty_stderr(tmp_path: Path) -> None:
    runner = FakeRunner([CommandResult(1, "", "")])
    with pytest.raises(UsbipError, match="exit code 1"):
        await server_service.list_devices(runner=runner, sysfs_root=tmp_path)


async def test_bind_and_unbind_succeed_and_fail_cleanly() -> None:
    runner = FakeRunner(
        [
            CommandResult(0, "", ""),
            CommandResult(0, "", ""),
            CommandResult(1, "usbip: error: already bound", ""),
        ]
    )
    await server_service.bind("1-2.4", runner=runner)
    await server_service.unbind("1-2.4", runner=runner)
    assert runner.calls == [
        ["usbip", "bind", "--busid=1-2.4"],
        ["usbip", "unbind", "--busid=1-2.4"],
    ]

    with pytest.raises(UsbipError, match="usbip: error: already bound"):
        await server_service.bind("1-2.4", runner=runner)


async def test_bind_and_unbind_validate_busid_before_running() -> None:
    runner = FakeRunner()
    with pytest.raises(ValidationError):
        await server_service.bind("--help", runner=runner)
    with pytest.raises(ValidationError):
        await server_service.unbind("../1-2", runner=runner)
    assert runner.calls == []
