import pytest
from pydantic import ValidationError as PydanticValidationError

from config import Settings
from errors import UsbipError, ValidationError
from validators import (
    validate_busid,
    validate_host,
    validate_port,
    validate_tcp_port,
)


def test_validation_error_is_usbip_error() -> None:
    assert issubclass(ValidationError, UsbipError)


@pytest.mark.parametrize("busid", ["1-3", "1-10", "1-2.4", "3-1.2.1"])
def test_validate_busid_accepts_valid(busid: str) -> None:
    assert validate_busid(busid) == busid


@pytest.mark.parametrize(
    "busid",
    ["", " ", "-b", "--help", "../1-2", "1-2;id", "1-2 3", "a-1", "1-2.", "1--2"],
)
def test_validate_busid_rejects_invalid(busid: str) -> None:
    with pytest.raises(ValidationError):
        validate_busid(busid)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("192.168.1.10", "192.168.1.10"),
        ("  10.0.0.1  ", "10.0.0.1"),
        ("usb-server.local", "usb-server.local"),
        ("localhost", "localhost"),
        ("::1", "::1"),
        ("fe80::1", "fe80::1"),
    ],
)
def test_validate_host_accepts_valid(raw: str, expected: str) -> None:
    assert validate_host(raw) == expected


@pytest.mark.parametrize(
    "host",
    [
        "",
        "   ",
        "-r",
        "--remote=1.2.3.4",
        "host name",
        "host\nname",
        "bad_host!",
        "host;id",
        "fe80::1%eth0",
        "fe80::1%eth0;evil",
        "fe80::1%foo bar",
    ],
)
def test_validate_host_rejects_invalid(host: str) -> None:
    with pytest.raises(ValidationError):
        validate_host(host)


@pytest.mark.parametrize("port", [0, 1, 15, 255])
def test_validate_port_accepts_valid(port: int) -> None:
    assert validate_port(port) == port


@pytest.mark.parametrize("port", [-1, 256, 999])
def test_validate_port_rejects_out_of_range(port: int) -> None:
    with pytest.raises(ValidationError):
        validate_port(port)


@pytest.mark.parametrize("tcp_port", [1, 3240, 8080, 65535])
def test_validate_tcp_port_accepts_valid(tcp_port: int) -> None:
    assert validate_tcp_port(tcp_port) == tcp_port


@pytest.mark.parametrize("tcp_port", [0, -1, 65536])
def test_validate_tcp_port_rejects_out_of_range(tcp_port: int) -> None:
    with pytest.raises(ValidationError):
        validate_tcp_port(tcp_port)


@pytest.mark.parametrize("bad_port", [0, -1, 65536])
def test_settings_rejects_out_of_range_ports(bad_port: int) -> None:
    with pytest.raises(PydanticValidationError):
        Settings(port=bad_port)
    with pytest.raises(PydanticValidationError):
        Settings(usbip_port=bad_port)
