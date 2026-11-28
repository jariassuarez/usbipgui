import re

from models.client import RemoteDevice
from parsers._common import BUSID, HEX4, split_description

# Matches device lines in `usbip list --remote=HOST` output:
#    1-3: Primax Electronics, Ltd : Dell Mouse (0461:4e22)
_PATTERN = re.compile(
    rf"^\s+({BUSID}):\s+(.+?)\s+\(({HEX4}):({HEX4})\)\s*$",
    re.MULTILINE,
)


def parse(output: str) -> list[RemoteDevice]:
    devices: list[RemoteDevice] = []
    for match in _PATTERN.finditer(output):
        busid, description, vendor_id, product_id = match.groups()
        vendor_name, product_name = split_description(description)
        devices.append(
            RemoteDevice(
                busid=busid.strip(),
                vendor_id=vendor_id,
                product_id=product_id,
                vendor_name=vendor_name,
                product_name=product_name,
            )
        )
    return devices
