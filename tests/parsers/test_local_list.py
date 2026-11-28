from tests.support.fixtures import LOCAL_LIST_MULTI

from parsers import local_list


def test_parse_local_list_multiple_and_edge_cases() -> None:
    devices = local_list.parse(LOCAL_LIST_MULTI)
    assert len(devices) == 3

    assert devices[0].busid == "1-10"
    assert devices[0].vendor_id == "04f2"
    assert devices[0].product_id == "b446"
    assert devices[0].vendor_name == "Chicony Electronics Co., Ltd"
    assert devices[0].product_name == "unknown product"
    assert devices[0].is_exported is False

    # Extra colons in product name preserved; nested hub busid supported
    assert devices[1].busid == "1-2.4.1"
    assert devices[1].vendor_name == "Logitech, Inc."
    assert devices[1].product_name == "Unifying Receiver : Rev 2"

    # Missing " : " separator falls back cleanly
    assert devices[2].busid == "1-3"
    assert devices[2].vendor_name == "Standalone Description Only"
    assert devices[2].product_name == "Unknown"

    # Domain model must not carry presentation-only busid_safe
    assert not hasattr(devices[0], "busid_safe")


def test_parse_local_list_empty() -> None:
    assert local_list.parse("") == []
    assert local_list.parse("no devices") == []
