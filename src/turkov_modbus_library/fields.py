"""Bitfield and fan-mode values that complement the typed Component fields."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BitFieldValue:
    """A bit word with its profile-documented names and unknown bits preserved."""

    raw: int
    names: tuple[tuple[int, str], ...]

    @property
    def flags(self) -> dict[str, bool]:
        """Return every documented name mapped to its current state."""
        return {name: bool(self.raw & (1 << bit)) for bit, name in self.names}

    @property
    def active_names(self) -> tuple[str, ...]:
        """Return only the documented names whose bits are set."""
        return tuple(name for bit, name in self.names if self.raw & (1 << bit))

    @property
    def unknown_bits(self) -> int:
        """Return the bits that the selected profile does not document."""
        known = 0
        for bit, _name in self.names:
            known |= 1 << bit
        return self.raw & ~known & 0xFFFF

    def is_set(self, name: str) -> bool | None:
        """Return one named bit, or ``None`` when the name is not documented."""
        for bit, candidate in self.names:
            if candidate == name:
                return bool(self.raw & (1 << bit))
        return None


@dataclass(frozen=True, slots=True)
class FanModeValue:
    """FAN_MODE decoded as an enumeration before 2.14 and as bits in 2.14."""

    raw: int
    name: str | None
    active_flags: tuple[str, ...] = ()
    unknown_bits: int = 0
