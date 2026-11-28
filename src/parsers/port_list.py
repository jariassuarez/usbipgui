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
    rf"Port (?P<port>\d+): <Port in Use> at (?P<speed>.+?)\n"
    rf"\s+.+?\s+\((?P<vendor_id>{HEX4}):(?P<product_id>{HEX4})\)\s*\n"
    r"\s+(?:\S+\s+)?->\s+"
    r"(?:usbip://(?:\[(?P<ipv6>[^\]]+)\]|(?P<host>[^:/]+)):\d+/(?P<busid>\S+)|unknown host[^\n]*)",
    re.MULTILINE,
)


def parse(output: str) -> list[AttachedPort]:
    ports: list[AttachedPort] = []
    for match in _PATTERN.finditer(output):
        resolved_host = match.group("ipv6") or match.group("host") or "unknown"
        resolved_busid = match.group("busid") or "unknown"
        ports.append(
            AttachedPort(
                port=int(match.group("port")),
                speed=match.group("speed").strip(),
                vendor_id=match.group("vendor_id"),
                product_id=match.group("product_id"),
                remote_host=resolved_host.strip(),
                remote_busid=resolved_busid.strip(),
            )
        )
    return ports
