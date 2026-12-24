"""Library-specific failures that are not Modbus transport errors."""

from __future__ import annotations


class TurkovError(Exception):
    """Base class for TURKOV protocol errors."""


class UnsupportedFirmwareError(TurkovError):
    """The VERSION register does not map to a supported profile."""

    def __init__(self, version: object) -> None:
        """Remember the unsupported value for diagnostics."""
        super().__init__(f"unsupported TURKOV firmware version: {version!r}")
        self.version = version


class MissingRegisterError(TurkovError):
    """A documented register did not arrive in a block response."""

    def __init__(self, space: str, address: int, expected: int, actual: int) -> None:
        """Describe the short block that broke the read."""
        super().__init__(
            f"{space} read at 0x{address:04X} returned {actual} registers, expected {expected}"
        )
        self.space = space
        self.address = address
        self.expected = expected
        self.actual = actual


class ProtocolDecodeError(TurkovError):
    """A documented value could not be decoded within its stated domain."""
