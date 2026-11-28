from tests.support.fixtures import (
    PORT_LIST_DEGRADED,
    PORT_LIST_EMPTY,
    PORT_LIST_IPV6,
    PORT_LIST_STANDARD,
)

from parsers import port_list


def test_parse_port_list_standard_with_and_without_prefix() -> None:
    ports = port_list.parse(PORT_LIST_STANDARD)
    assert len(ports) == 2

    assert ports[0].port == 0
    assert ports[0].speed == "Full Speed(12Mbps)"
    assert ports[0].vendor_id == "0461"
    assert ports[0].product_id == "4e22"
    assert ports[0].remote_host == "192.168.1.10"
    assert ports[0].remote_busid == "1-3"

    assert ports[1].port == 1
    assert ports[1].remote_host == "my-host.local"
    assert ports[1].remote_busid == "1-2.4.1"


def test_parse_port_list_degraded_unknown_host() -> None:
    ports = port_list.parse(PORT_LIST_DEGRADED)
    assert len(ports) == 2
    assert ports[0].port == 0
    assert ports[0].remote_host == "unknown"
    assert ports[0].remote_busid == "unknown"
    assert ports[1].port == 1
    assert ports[1].remote_host == "unknown"
    assert ports[1].remote_busid == "unknown"


def test_parse_port_list_ipv6_host() -> None:
    ports = port_list.parse(PORT_LIST_IPV6)
    assert len(ports) == 1
    assert ports[0].port == 2
    assert ports[0].remote_host == "fe80::1"
    assert ports[0].remote_busid == "2-1.3"


def test_parse_port_list_empty() -> None:
    assert port_list.parse("") == []
    assert port_list.parse(PORT_LIST_EMPTY) == []
