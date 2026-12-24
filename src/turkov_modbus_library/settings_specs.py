"""Declarative metadata for the Holding settings of each TURKOV profile."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SettingSpec:
    """One named setting: its address, display range and value type."""

    name: str
    address: int
    minimum: float
    maximum: float
    step: float
    unit: str | None
    raw_minimum: int
    raw_maximum: int
    integer: bool = True


def _spec(
    name: str,
    address: int,
    minimum: float,
    maximum: float,
    *,
    unit: str | None = None,
) -> SettingSpec:
    """Build an integer setting specification with matching raw bounds."""
    return SettingSpec(
        name=name,
        address=address,
        minimum=minimum,
        maximum=maximum,
        step=1,
        unit=unit,
        raw_minimum=int(minimum),
        raw_maximum=int(maximum),
    )


_COMMON: tuple[SettingSpec, ...] = (
    _spec("on_off", 0x0001, 0, 1),
    _spec("temp_setpoint", 0x0002, 0, 50, unit="°C"),
    _spec("sezon", 0x0004, 0, 2),
    _spec("m1_speed", 0x0005, 30, 100),
    _spec("m2_speed", 0x0006, 30, 100),
    _spec("vav", 0x0007, 0, 4000, unit="Pa"),
    _spec("vav2", 0x0008, 0, 4000, unit="Pa"),
    _spec("modbus_speed", 0x0009, 0, 4),
)
_LINK_2912: tuple[SettingSpec, ...] = (
    _spec("modbus_address", 0x000A, 1, 247),
    _spec("parity_and_stopbits", 0x000B, 0, 4),
    _spec("kamin_mode", 0x000C, 0, 1),
    _spec("humibox_mode", 0x000D, 0, 1),
    _spec("hum_min", 0x000E, 0, 100, unit="%"),
    _spec("hum_max", 0x000F, 0, 100, unit="%"),
)
_EC: tuple[SettingSpec, ...] = (
    _spec("ec_m1_1", 0x0010, 0, 100, unit="%"),
    _spec("ec_m1_2", 0x0011, 0, 100, unit="%"),
    _spec("ec_m1_3", 0x0012, 0, 100, unit="%"),
    _spec("ec_m2_1", 0x0013, 0, 100, unit="%"),
    _spec("ec_m2_2", 0x0014, 0, 100, unit="%"),
    _spec("ec_m2_3", 0x0015, 0, 100, unit="%"),
)
_DISBALANCE: tuple[SettingSpec, ...] = (
    _spec("disbalance_m1", 0x0016, 0, 3),
    _spec("disbalance_m2", 0x0017, 0, 3),
)


def _with_fan_speed(specs: tuple[SettingSpec, ...], maximum: int) -> tuple[SettingSpec, ...]:
    """Insert the profile-specific FAN_SPEED bounds in address order."""
    fan_speed = _spec("fan_speed", 0x0003, 0, maximum)
    ordered = [*specs[:2], fan_speed, *specs[2:]]
    return tuple(sorted(ordered, key=lambda spec: spec.address))


SETTING_SPECS_28: tuple[SettingSpec, ...] = (
    *_with_fan_speed(_COMMON, 4),
    _spec("modbus_address", 0x0010, 1, 247),
    _spec("parity_and_stopbits", 0x0011, 0, 4),
    _spec("kamin_mode", 0x0012, 0, 1),
)
SETTING_SPECS_2912: tuple[SettingSpec, ...] = (
    *_with_fan_speed(_COMMON, 4),
    *_LINK_2912,
    *_EC,
)
SETTING_SPECS_213: tuple[SettingSpec, ...] = (
    *_with_fan_speed(_COMMON, 4),
    *_LINK_2912,
    *_EC,
    *_DISBALANCE,
)
SETTING_SPECS_214: tuple[SettingSpec, ...] = (
    *_with_fan_speed(_COMMON, 12),
    *_LINK_2912,
    *_DISBALANCE,
)
