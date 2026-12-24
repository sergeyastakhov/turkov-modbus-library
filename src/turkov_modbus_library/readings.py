"""Derived value helpers exposed on the typed State Component."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .fields import FanModeValue

if TYPE_CHECKING:
    from .profiles import FirmwareProfile

DEVICE_FAMILY_NAMES: dict[int, str] = {
    0: "Capsule",
    1: "iVent",
    2: "Block",
    3: "Zenit",
    4: "ecoTherm",
}


def decode_fan_mode(profile: FirmwareProfile, word: int) -> FanModeValue:
    """Decode FAN_MODE as an enumeration or as a 2.14 bit mask."""
    if profile.fan_mode_flags:
        known_mask = 0
        active: list[str] = []
        for bit, name in profile.fan_mode_flags:
            known_mask |= 1 << bit
            if word & (1 << bit):
                active.append(name)
        return FanModeValue(
            raw=word,
            name=None,
            active_flags=tuple(active),
            unknown_bits=word & ~known_mask & 0xFFFF,
        )
    names = dict(profile.fan_mode_names)
    return FanModeValue(raw=word, name=names.get(word))
