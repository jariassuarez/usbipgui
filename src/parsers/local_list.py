import re

from models.server import LocalDevice
from parsers._common import BUSID, HEX4, split_description

# Matches the two-line block per device in `usbip list --local` output:
#  - busid 1-3 (0461:4e22)
#    Primax Electronics, Ltd : Dell Mouse (0461:4e22)
_PATTERN = re.compile(
    rf"^\s*-\s+busid\s+({BUSID})\s+\(({HEX4}):({HEX4})\)\s*\n\s+(.+)$",
    re.MULTILINE,
)


def parse(output: str) -> list[LocalDevice]:
    devices: list[LocalDevice] = []
    for match in _PATTERN.finditer(output):
        busid, vendor_id, product_id, description = match.groups()
        vendor_name, product_name = split_description(description)
        devices.append(
            LocalDevice(
                busid=busid,
                vendor_id=vendor_id,
                product_id=product_id,
                vendor_name=vendor_name,
                product_name=product_name,
            )
        )
    return devices
