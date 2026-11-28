import re

from validators import BUSID_PATTERN

HEX4 = r"[0-9a-fA-F]{4}"
BUSID = BUSID_PATTERN

_TRAILING_ID_RE = re.compile(rf"\s+\({HEX4}:{HEX4}\)\s*$")


def split_description(description: str) -> tuple[str, str]:
    """Split a usbip 'Vendor : Product (vid:pid)' description into (vendor, product)."""
    cleaned = _TRAILING_ID_RE.sub("", description.strip())
    vendor_name, _, product_name = cleaned.partition(" : ")
    return vendor_name.strip() or "Unknown", product_name.strip() or "Unknown"
