from pathlib import Path

from validators import is_valid_busid

SYSFS_ROOT = Path("/sys")


def is_module_loaded(module: str, *, sysfs_root: Path = SYSFS_ROOT) -> bool:
    return (sysfs_root / "module" / module).is_dir()


def exported_busids(*, sysfs_root: Path = SYSFS_ROOT) -> set[str]:
    """Read exported busids from sysfs without spawning a subprocess."""
    driver_path = sysfs_root / "bus" / "usb" / "drivers" / "usbip-host"
    if not driver_path.is_dir():
        return set()
    return {entry.name for entry in driver_path.iterdir() if is_valid_busid(entry.name)}
