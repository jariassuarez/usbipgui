import re

from models.client import AttachedPort
from parsers._common import HEX4

# Matches each in-use port block in `usbip port` output.
#
# Normal format (IPv4/hostname or bracketed IPv6, with optional local busid prefix):
#   Port 00: <Port in Use> at Full Speed(12Mbps)
#          Vendor Name : Product Name (vid:pid)
#          8-1 -> usbip://192.168.1.1:3240/1-3
#              -> remote bus/dev 001/004
#
# Degraded format (libusbip: error: fopen / read_record — record files missing):
#   Port 00: <Port in Use> at Full Speed(12Mbps)
#          Vendor Name : Product Name (vid:pid)
#          8-1 -> unknown host, remote port and remote busid
#              -> remote bus/dev 001/004
_PATTERN = re.compile(
    rf"Port (\d+): <Port in Use> at (.+?)\n"
    rf"\s+(.+?)\s+\(({HEX4}):({HEX4})\)\s*\n"
    r"(?:"
    r"\s+(?:\S+\s+)?->\s+usbip://(?:\[([^\]]+)\]|([^:/]+)):\d+/(\S+)"
    r"|"
    r"\s+\S+\s+->\s+unknown host[^\n]*"
    r")",
    re.MULTILINE,
)


def parse(output: str) -> list[AttachedPort]:
    ports: list[AttachedPort] = []
    for match in _PATTERN.finditer(output):
        port, speed, _description, vendor_id, product_id, ipv6_host, host, busid = match.groups()
        resolved_host = ipv6_host or host or "unknown"
        ports.append(
            AttachedPort(
                port=int(port),
                speed=speed.strip(),
                vendor_id=vendor_id,
                product_id=product_id,
                remote_host=resolved_host.strip(),
                remote_busid=(busid or "unknown").strip(),
            )
        )
    return ports
