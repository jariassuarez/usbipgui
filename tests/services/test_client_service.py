from pathlib import Path

import pytest
from tests.support.fakes import FakeRunner, make_sysfs
from tests.support.fixtures import PORT_LIST_STANDARD, REMOTE_LIST_EMPTY, REMOTE_LIST_MULTI

from errors import UsbipError, ValidationError
from services import client_service
from services.executor import CommandResult


async def test_load_module_is_idempotent_when_loaded(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, modules=["vhci_hcd"])
    runner = FakeRunner()

    await client_service.load_module(runner=runner, sysfs_root=sysfs)
    assert runner.calls == []


async def test_load_module_invokes_modprobe_and_surfaces_errors(tmp_path: Path) -> None:
    runner = FakeRunner([CommandResult(0, "", ""), CommandResult(1, "", "modprobe failed")])
    await client_service.load_module(runner=runner, sysfs_root=tmp_path)
    assert runner.calls == [["modprobe", "vhci-hcd"]]

    with pytest.raises(UsbipError, match="modprobe failed"):
        await client_service.load_module(runner=runner, sysfs_root=tmp_path)


async def test_list_remote_returns_devices() -> None:
    runner = FakeRunner([CommandResult(0, REMOTE_LIST_MULTI, "")])
    devices = await client_service.list_remote("10.251.101.16", runner=runner)
    assert [d.busid for d in devices] == ["1-3", "1-2.4.1"]
    assert runner.calls == [["usbip", "list", "--remote=10.251.101.16"]]


async def test_list_remote_returns_empty_list_without_raising() -> None:
    runner = FakeRunner([CommandResult(0, REMOTE_LIST_EMPTY, "")])
    devices = await client_service.list_remote("10.251.101.16", runner=runner)
    assert devices == []


async def test_list_remote_raises_on_unreachable_host() -> None:
    runner = FakeRunner([CommandResult(1, "", "connection refused")])
    with pytest.raises(UsbipError, match="connection refused"):
        await client_service.list_remote("10.251.101.16", runner=runner)


async def test_list_remote_validates_host_before_running() -> None:
    runner = FakeRunner()
    with pytest.raises(ValidationError):
        await client_service.list_remote("--help", runner=runner)
    assert runner.calls == []


async def test_attach_and_detach_succeed_and_surface_empty_stderr_errors() -> None:
    runner = FakeRunner(
        [
            CommandResult(0, "", ""),
            CommandResult(0, "", ""),
            CommandResult(1, "", ""),
        ]
    )
    await client_service.attach("10.0.0.1", "1-3", runner=runner)
    await client_service.detach(0, runner=runner)
    assert runner.calls == [
        ["usbip", "attach", "--remote=10.0.0.1", "--busid=1-3"],
        ["usbip", "detach", "--port=0"],
    ]

    with pytest.raises(UsbipError, match="exit code 1"):
        await client_service.detach(0, runner=runner)


async def test_attach_validates_host_and_busid() -> None:
    runner = FakeRunner()
    with pytest.raises(ValidationError):
        await client_service.attach("-r", "1-3", runner=runner)
    with pytest.raises(ValidationError):
        await client_service.attach("10.0.0.1", "bad;id", runner=runner)
    assert runner.calls == []


async def test_detach_validates_port() -> None:
    runner = FakeRunner()
    with pytest.raises(ValidationError):
        await client_service.detach(-1, runner=runner)
    assert runner.calls == []


async def test_list_attached_returns_empty_when_vhci_not_loaded(tmp_path: Path) -> None:
    runner = FakeRunner()
    ports = await client_service.list_attached(runner=runner, sysfs_root=tmp_path)
    assert ports == []
    assert runner.calls == []


async def test_list_attached_parses_ports_and_surfaces_errors(tmp_path: Path) -> None:
    sysfs = make_sysfs(tmp_path, modules=["vhci_hcd"])
    runner = FakeRunner(
        [
            CommandResult(0, PORT_LIST_STANDARD, ""),
            CommandResult(1, "", "vhci not loaded"),
        ]
    )
    ports = await client_service.list_attached(runner=runner, sysfs_root=sysfs)
    assert len(ports) == 2
    assert ports[0].remote_host == "192.168.1.10"

    with pytest.raises(UsbipError, match="vhci not loaded"):
        await client_service.list_attached(runner=runner, sysfs_root=sysfs)
