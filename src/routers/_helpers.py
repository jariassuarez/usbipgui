from collections.abc import Awaitable
from typing import TypeVar

from errors import UsbipError

T = TypeVar("T")


async def try_usbip(coro: Awaitable[T], default: T) -> tuple[T, str | None]:
    """Await a service call, converting only UsbipError into (default, message)."""
    try:
        return await coro, None
    except UsbipError as exc:
        return default, str(exc)
