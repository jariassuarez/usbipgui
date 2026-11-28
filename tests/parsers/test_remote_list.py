from tests.support.fixtures import REMOTE_LIST_EMPTY, REMOTE_LIST_MULTI

from parsers import remote_list


def test_parse_remote_list_multiple() -> None:
    devices = remote_list.parse(REMOTE_LIST_MULTI)
    assert len(devices) == 2

    assert devices[0].busid == "1-3"
    assert devices[0].vendor_id == "0458"
    assert devices[0].product_id == "706e"
    assert devices[0].vendor_name == "KYE Systems Corp. (Mouse Systems)"
    assert devices[0].product_name == "unknown product"

    assert devices[1].busid == "1-2.4.1"
    assert devices[1].vendor_name == "Logitech, Inc."
    assert devices[1].product_name == "Unifying Receiver"

    # Domain model must not carry unused presentation-only busid_safe
    assert not hasattr(devices[0], "busid_safe")


def test_parse_remote_list_empty() -> None:
    assert remote_list.parse("") == []
    assert remote_list.parse(REMOTE_LIST_EMPTY) == []
