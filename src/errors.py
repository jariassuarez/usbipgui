class UsbipError(Exception):
    """Domain error raised when a USB/IP operation or input validation fails."""


class ValidationError(UsbipError):
    """Raised when an untrusted boundary input fails validation."""


class CommandTimeoutError(UsbipError):
    """Raised when an external USB/IP command exceeds its execution timeout."""
