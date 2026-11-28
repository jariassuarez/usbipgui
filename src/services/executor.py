import asyncio
from dataclasses import dataclass
from typing import Protocol

from config import settings
from errors import CommandTimeoutError, UsbipError

# Commands that do not need sudo even when use_sudo is enabled.
# Note: pgrep is read-only; pkill MUST use sudo to terminate system daemons.
_NO_SUDO = frozenset({"pgrep"})


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    @property
    def detail(self) -> str:
        return self.stderr or self.stdout or f"exit code {self.returncode}"


class CommandRunner(Protocol):
    async def __call__(self, cmd: list[str], timeout: float = 30.0) -> CommandResult: ...


async def run(
    cmd: list[str],
    timeout: float = 30.0,
    *,
    use_sudo: bool | None = None,
) -> CommandResult:
    should_sudo = settings.use_sudo if use_sudo is None else use_sudo
    effective = ["sudo", "-n", *cmd] if should_sudo and cmd[0] not in _NO_SUDO else cmd

    try:
        proc = await asyncio.create_subprocess_exec(
            *effective,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise UsbipError(f"Executable not found: {exc}") from exc

    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError as exc:
        try:
            proc.kill()
        except (ProcessLookupError, PermissionError):
            pass
        else:
            await proc.wait()
        raise CommandTimeoutError(
            f"Command timed out after {timeout}s: {' '.join(effective)}"
        ) from exc

    return CommandResult(
        returncode=proc.returncode if proc.returncode is not None else -1,
        stdout=stdout.decode(errors="replace").strip(),
        stderr=stderr.decode(errors="replace").strip(),
    )


async def run_checked(
    runner: CommandRunner,
    cmd: list[str],
    error_prefix: str,
    *,
    timeout: float = 30.0,
) -> CommandResult:
    """Execute a command and raise UsbipError with consistent detail on non-zero exit."""
    result = await runner(cmd, timeout=timeout)
    if not result.ok:
        raise UsbipError(f"{error_prefix}: {result.detail}")
    return result
