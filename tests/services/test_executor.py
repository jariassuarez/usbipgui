import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from tests.support.fakes import FakeRunner

from errors import CommandTimeoutError, UsbipError
from services import executor
from services.executor import CommandResult, run_checked


async def test_run_prefixes_sudo_when_enabled() -> None:
    proc = MagicMock()
    proc.returncode = 0
    proc.communicate = AsyncMock(return_value=(b"ok\n", b""))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)) as mock_exec:
        result = await executor.run(["usbip", "port"], use_sudo=True)

    assert result.ok is True
    assert result.stdout == "ok"
    mock_exec.assert_awaited_once_with(
        "sudo",
        "-n",
        "usbip",
        "port",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )


async def test_run_skips_sudo_for_no_sudo_commands() -> None:
    proc = MagicMock()
    proc.returncode = 0
    proc.communicate = AsyncMock(return_value=(b"1234\n", b""))

    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)) as mock_exec:
        result = await executor.run(["pgrep", "-x", "usbipd"], use_sudo=True)

    assert result.stdout == "1234"
    mock_exec.assert_awaited_once_with(
        "pgrep",
        "-x",
        "usbipd",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )


async def test_run_raises_timeout_error_and_survives_kill_permission_error() -> None:
    proc = MagicMock()
    proc.kill = MagicMock(side_effect=PermissionError("cannot kill root sudo"))
    proc.wait = AsyncMock(return_value=-9)
    proc.communicate = AsyncMock(side_effect=asyncio.TimeoutError)

    with (
        patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)),
        pytest.raises(CommandTimeoutError, match="timed out"),
    ):
        await executor.run(["usbip", "port"], timeout=0.01, use_sudo=False)


async def test_run_raises_usbip_error_on_missing_binary() -> None:
    with (
        patch("asyncio.create_subprocess_exec", AsyncMock(side_effect=FileNotFoundError("usbip"))),
        pytest.raises(UsbipError, match="Executable not found"),
    ):
        await executor.run(["usbip", "port"], use_sudo=False)


async def test_run_checked_formats_stderr_stdout_or_exit_code() -> None:
    ok_runner = FakeRunner([CommandResult(0, "data", "")])
    res = await run_checked(ok_runner, ["usbip", "port"], "Failed")
    assert res.stdout == "data"

    stderr_runner = FakeRunner([CommandResult(1, "ignored", "boom")])
    with pytest.raises(UsbipError, match="Failed: boom"):
        await run_checked(stderr_runner, ["usbip", "port"], "Failed")

    stdout_runner = FakeRunner([CommandResult(1, "usbip: error: busy", "")])
    with pytest.raises(UsbipError, match="Failed: usbip: error: busy"):
        await run_checked(stdout_runner, ["usbip", "port"], "Failed")

    silent_runner = FakeRunner([CommandResult(2, "", "")])
    with pytest.raises(UsbipError, match="Failed: exit code 2"):
        await run_checked(silent_runner, ["usbip", "port"], "Failed")
