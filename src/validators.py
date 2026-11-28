import ipaddress
import re

from errors import UsbipError

BUSID_PATTERN = r"\d+-\d+(?:\.\d+)*"
_BUSID_RE = re.compile(rf"^{BUSID_PATTERN}$")
_HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)*"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$"
)


class ValidationError(UsbipError):
    """Raised when an untrusted boundary input fails validation."""


def is_valid_busid(busid: str) -> bool:
    return _BUSID_RE.fullmatch(busid) is not None


def validate_busid(busid: str) -> str:
    cleaned = busid.strip()
    if not is_valid_busid(cleaned):
        raise ValidationError(f"Invalid USB bus ID: {busid!r}")
    return cleaned


def validate_host(host: str) -> str:
    cleaned = host.strip()
    if not cleaned or cleaned.startswith("-"):
        raise ValidationError(f"Invalid remote host: {host!r}")
    try:
        ipaddress.ip_address(cleaned)
        return cleaned
    except ValueError:
        pass
    if not _HOSTNAME_RE.fullmatch(cleaned):
        raise ValidationError(f"Invalid remote host: {host!r}")
    return cleaned


def validate_port(port: int) -> int:
    if port < 0 or port > 255:
        raise ValidationError(f"Invalid VHCI port number: {port}")
    return port


def validate_tcp_port(port: int) -> int:
    if port < 1 or port > 65535:
        raise ValidationError(f"Invalid TCP port number: {port}")
    return port
