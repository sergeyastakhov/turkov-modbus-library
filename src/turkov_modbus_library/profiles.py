"""Immutable register profiles for the documented TURKOV firmware families."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final

from .errors import UnsupportedFirmwareError
from .layouts import (
    Settings28,
    Settings213,
    Settings214,
    Settings2912,
    SettingsVariant,
    State28,
    State213,
    State214,
    State2912,
    StateVariant,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from modbus_connection import ModbusUnit


@dataclass(frozen=True, slots=True)
class FirmwareProfile:
    """All addresses and decoding tables belonging to one VERSION family."""

    key: str
    versions: tuple[int, ...]
    state_layout: type[StateVariant]
    settings_layout: type[SettingsVariant]
    serial_addresses: tuple[int, ...] = ()
    setup_names: tuple[tuple[int, str], ...] = ()
    event_names: tuple[tuple[int, str], ...] = ()
    warning_names: tuple[tuple[int, str], ...] = ()
    fan_mode_names: tuple[tuple[int, str], ...] = ()
    fan_mode_flags: tuple[tuple[int, str], ...] = ()
    error_names: Mapping[int, str] = field(default_factory=dict)

    def create_state(self, unit: ModbusUnit) -> StateVariant:
        """Build the State Component variant selected by this profile."""
        state = self.state_layout(unit)
        state.bind_profile(self)
        return state

    def create_settings(self, unit: ModbusUnit) -> SettingsVariant:
        """Build the Settings Component variant selected by this profile."""
        return self.settings_layout(unit)


_SETUP_NAMES_OLD: Final = (
    (0, "electric_heater"),
    (1, "water_heater"),
    (2, "air_conditioner"),
    (3, "dehumidifier_humidifier"),
)
_SETUP_NAMES_214: Final = (
    (0, "electric_heater"),
    (1, "water_heater"),
    (2, "air_conditioner"),
    (3, "humidifier"),
    (4, "water_preheater"),
    (5, "electric_preheater"),
    (6, "staged_heater"),
    (7, "plate_recuperator"),
    (8, "rotor_recuperator"),
    (9, "vav_pa"),
    (10, "vav_stereo"),
    (11, "vav_co2"),
    (12, "vav_hum"),
    (13, "cav"),
    (14, "geothermal"),
)
_EVENT_NAMES_OLD: Final = (
    (0, "recuperator_drying"),
    (1, "dampers_opening"),
    (2, "humidifier_drying"),
    (3, "electric_heater_purge"),
    (4, "cooler_defrost"),
    (5, "humidifier_running"),
)
_EVENT_NAMES_214: Final = (*_EVENT_NAMES_OLD, (6, "air_conditioner_running"))
_WARNING_NAMES_213: Final = (
    (0, "external_signal"),
    (1, "low_fan_speed_for_cooler"),
    (2, "low_fan_speed_for_humidifier"),
    (3, "forced_fan_speed_reduction"),
    (4, "rotor_temperature_sensor_unavailable"),
    (5, "rotor_temperature_sensor_short"),
    (6, "rotor_controller_unavailable"),
    (7, "vav_pressure_not_reached"),
    (8, "disbalance_low_outdoor_temperature"),
)
_WARNING_NAMES_214: Final = (
    *_WARNING_NAMES_213,
    (9, "kitchen_low_outdoor_temperature"),
    (10, "cooling_low_outdoor_temperature"),
    (11, "heater_paused_without_supply_fan"),
)
_FAN_MODE_NAMES_OLD: Final = (
    (0, "modbus"),
    (1, "manual"),
    (2, "automatic"),
    (3, "manual_automatic"),
)
_FAN_MODE_FLAGS_214: Final = (
    (0, "modbus"),
    (1, "vav"),
    (2, "cav"),
    (3, "turbo"),
)

_ERROR_NAMES_214: Final[dict[int, str]] = {
    1: "D08",
    2: "FTR",
    4: "D04",
    6: "D3N",
    7: "D4N",
    8: "485",
    9: "D09",
    10: "D1N",
    11: "D2N",
    12: "D1K",
    13: "D2K",
    14: "D3K",
    15: "D4K",
    16: "D5N",
    17: "D5K",
    18: "D7N",
    19: "M1N",
    20: "M2N",
    21: "M1M",
    22: "M2M",
    24: "RTC",
    25: "M1A",
    26: "M2A",
    27: "M1Z",
    28: "M2Z",
    29: "M1L",
    30: "M2L",
    31: "M1D",
    32: "M2D",
    33: "M1H",
    34: "M2H",
    35: "M1P",
    36: "M2P",
    37: "M1F",
    38: "M2F",
    39: "D06",
    41: "D1M",
    42: "D2M",
    43: "RSG",
    44: "D12N",
    45: "D12K",
    46: "D11N",
    47: "D11K",
    48: "RSB",
    49: "D12",
    50: "D13",
    52: "M1'A",
    53: "M2'A",
    54: "M1'Z",
    55: "M2'Z",
    56: "M1'L",
    57: "M2'L",
    58: "M1'D",
    59: "M2'D",
    60: "M1'H",
    61: "M2'H",
    62: "M1'P",
    63: "M2'P",
    64: "M1'F",
    65: "M2'F",
    66: "RNR",
    67: "RLR",
    68: "RF",
    69: "RHR",
    70: "ARN",
    71: "ROR",
    72: "D7K",
    73: "D7C",
    74: "PNR",
    75: "ZVD",
    76: "DIA",
}
_ERROR_NAMES_28: Final[dict[int, str]] = {
    **{code: name for code, name in _ERROR_NAMES_214.items() if code <= 65},
    81: "H485",
    82: "HD1N",
    83: "HD2N",
    84: "HD3N",
    85: "HD1K",
    86: "HD2K",
    87: "HD3K",
    88: "HD2",
    89: "HD6N",
}
_ERROR_NAMES_2912: Final = {code: name for code, name in _ERROR_NAMES_214.items() if code <= 65}
_ERROR_NAMES_213: Final = {code: name for code, name in _ERROR_NAMES_214.items() if code <= 70}

_PROFILE_28 = FirmwareProfile(
    key="2.8",
    versions=(208,),
    state_layout=State28,
    settings_layout=Settings28,
    serial_addresses=tuple(range(0x0116, 0x011F)),
    setup_names=_SETUP_NAMES_OLD,
    event_names=_EVENT_NAMES_OLD,
    fan_mode_names=_FAN_MODE_NAMES_OLD,
    error_names=_ERROR_NAMES_28,
)
_PROFILE_2912 = FirmwareProfile(
    key="2.9-2.12",
    versions=(209, 210, 211, 212),
    state_layout=State2912,
    settings_layout=Settings2912,
    serial_addresses=tuple(range(0x0117, 0x0120)),
    setup_names=_SETUP_NAMES_OLD,
    event_names=_EVENT_NAMES_OLD,
    fan_mode_names=_FAN_MODE_NAMES_OLD,
    error_names=_ERROR_NAMES_2912,
)
_PROFILE_213 = FirmwareProfile(
    key="2.13",
    versions=(213,),
    state_layout=State213,
    settings_layout=Settings213,
    serial_addresses=tuple(range(0x0117, 0x0120)),
    setup_names=_SETUP_NAMES_OLD,
    event_names=_EVENT_NAMES_OLD,
    warning_names=_WARNING_NAMES_213,
    fan_mode_names=_FAN_MODE_NAMES_OLD,
    error_names=_ERROR_NAMES_213,
)
_PROFILE_214 = FirmwareProfile(
    key="2.14",
    versions=(214,),
    state_layout=State214,
    settings_layout=Settings214,
    serial_addresses=tuple(range(0x0117, 0x0120)),
    setup_names=_SETUP_NAMES_214,
    event_names=_EVENT_NAMES_214,
    warning_names=_WARNING_NAMES_214,
    fan_mode_flags=_FAN_MODE_FLAGS_214,
    error_names=_ERROR_NAMES_214,
)

PROFILES: Final[tuple[FirmwareProfile, ...]] = (
    _PROFILE_28,
    _PROFILE_2912,
    _PROFILE_213,
    _PROFILE_214,
)
PROFILES_BY_VERSION: Final[dict[int, FirmwareProfile]] = {
    version: profile for profile in PROFILES for version in profile.versions
}


def profile_for_version(version: int) -> FirmwareProfile:
    """Return the profile for a VERSION register value."""
    if isinstance(version, bool) or not isinstance(version, int):
        raise UnsupportedFirmwareError(version)
    try:
        return PROFILES_BY_VERSION[version]
    except KeyError as err:
        raise UnsupportedFirmwareError(version) from err
