class UsbipError(Exception):
    """Domain error raised when a USB/IP operation or input validation fails."""


class CommandTimeoutError(UsbipError):
    """Raised when an external USB/IP command exceeds its execution timeout."""
