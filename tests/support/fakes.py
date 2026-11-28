from collections.abc import Callable
from pathlib import Path

from services.executor import CommandResult

Handler = Callable[[list[str]], CommandResult]


class FakeRunner:
    """Deterministic fake for CommandRunner used in unit tests."""

    def __init__(
        self,
        responses: list[CommandResult] | None = None,
        handler: Handler | None = None,
    ) -> None:
        self._responses = list(responses or [])
        self._handler = handler
        self.calls: list[list[str]] = []

    async def __call__(self, cmd: list[str], timeout: float = 30.0) -> CommandResult:
        self.calls.append(list(cmd))
        if self._handler is not None:
            return self._handler(cmd)
        if not self._responses:
            raise AssertionError(f"Unexpected command call: {cmd}")
        return self._responses.pop(0)


def make_sysfs(
    tmp_path: Path,
    *,
    modules: list[str] | None = None,
    exported: list[str] | None = None,
) -> Path:
    """Create a minimal fake /sys tree under tmp_path."""
    for mod in modules or []:
        (tmp_path / "module" / mod).mkdir(parents=True, exist_ok=True)
    if exported is not None:
        driver_dir = tmp_path / "bus" / "usb" / "drivers" / "usbip-host"
        driver_dir.mkdir(parents=True, exist_ok=True)
        for busid in exported:
            (driver_dir / busid).mkdir(exist_ok=True)
    return tmp_path
