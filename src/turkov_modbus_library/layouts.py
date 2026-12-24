"""Declarative typed Component layouts for the supported TURKOV register maps."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from modbus_connection.model import Component, gauge, integer, repeating_group

from .errors import ProtocolDecodeError
from .fields import BitFieldValue, FanModeValue
from .readings import DEVICE_FAMILY_NAMES, decode_fan_mode
from .settings_specs import (
    SETTING_SPECS_28,
    SETTING_SPECS_213,
    SETTING_SPECS_214,
    SETTING_SPECS_2912,
    SettingSpec,
)

if TYPE_CHECKING:
    from .profiles import FirmwareProfile

__all__ = [
    "Settings28",
    "Settings213",
    "Settings214",
    "Settings2912",
    "State28",
    "State213",
    "State214",
    "State2912",
    "VersionProbe",
]


def _temperature(address: int) -> Any:
    """Declare a signed tenths-of-a-degree Celsius register."""
    return gauge(address, 0.1, signed=True, unit="°C")


def _current(address: int) -> Any:
    """Declare an unsigned hundredths-of-an-ampere register."""
    return gauge(address, 0.01, signed=False, unit="A")


def _humidity(address: int) -> Any:
    """Declare an unsigned tenths-of-a-percent humidity register."""
    return gauge(address, 0.1, signed=False, unit="%")


def _percent(address: int) -> Any:
    """Declare an unsigned whole-percent register."""
    return integer(address, signed=False, unit="%")


def _word(address: int) -> Any:
    """Declare an unsigned whole-number register without an invented unit."""
    return integer(address, signed=False)


class VersionProbe(Component):
    """The single input register needed to choose a firmware profile."""

    register_space = "input"
    register_ranges: tuple[tuple[int, int], ...] = ((0x0100, 0x0100),)
    version = integer(0x0100, signed=False)


class State(Component):
    """Typed input registers shared by every documented TURKOV map."""

    register_space = "input"
    _profile: FirmwareProfile | None = None

    version = _word(0x0100)
    d1 = _temperature(0x0101)
    d2 = _temperature(0x0102)
    d3 = _temperature(0x0103)
    d4 = _temperature(0x0104)
    d5 = _temperature(0x0105)
    filter_percent = _percent(0x0106)
    error_code = _word(0x0107)
    name_code = _word(0x0108)
    current_m1 = _current(0x0109)
    current_m2 = _current(0x010A)
    sht_temperature = _temperature(0x010B)
    sht_humidity = _humidity(0x010C)
    mode_activity = _word(0x010E)
    setup_raw = _word(0x010F)
    fan_mode_raw = _word(0x0110)
    events_raw = _word(0x0111)
    m1 = _percent(0x0112)
    m2 = _percent(0x0113)
    pa_1 = _word(0x0114)
    pa_2 = _word(0x0115)

    def _require_profile(self) -> FirmwareProfile:
        if self._profile is None:
            msg = "State component has no firmware profile"
            raise RuntimeError(msg)
        return self._profile

    def bind_profile(self, profile: FirmwareProfile) -> None:
        """Attach the selected firmware profile for derived helpers."""
        self._profile = profile

    @property
    def setup(self) -> BitFieldValue | None:
        """Decode SETUP bits using the selected profile."""
        raw = self.setup_raw
        if raw is None:
            return None
        return BitFieldValue(raw=raw, names=self._require_profile().setup_names)

    @property
    def events(self) -> BitFieldValue | None:
        """Decode EVENTS bits using the selected profile."""
        raw = self.events_raw
        if raw is None:
            return None
        return BitFieldValue(raw=raw, names=self._require_profile().event_names)

    @property
    def fan_mode(self) -> FanModeValue | None:
        """Decode FAN_MODE using the selected profile."""
        raw = self.fan_mode_raw
        if raw is None:
            return None
        return decode_fan_mode(self._require_profile(), raw)

    @property
    def warnings(self) -> BitFieldValue | None:
        """Decode WARNINGS bits when this profile has them."""
        raw = getattr(self, "warnings_raw", None)
        if raw is None:
            return None
        return BitFieldValue(raw=raw, names=self._require_profile().warning_names)

    @property
    def serial_number(self) -> str:
        """Join the nine serial-digit instances into one identifier."""
        serial_digits = getattr(self, "serial_digits", None)
        if not isinstance(serial_digits, list) or len(serial_digits) != 9:
            msg = "serial digit repeating group does not contain nine instances"
            raise ProtocolDecodeError(msg)
        digits: list[str] = []
        for index, digit in enumerate(serial_digits, start=1):
            word = digit.value
            if word is None:
                msg = f"serial digit {index} was not decoded"
                raise ProtocolDecodeError(msg)
            if not 0 <= word <= 9:
                msg = f"serial digit {index} is not decimal: {word}"
                raise ProtocolDecodeError(msg)
            digits.append(str(word))
        return "".join(digits)

    @property
    def error_name(self) -> str | None:
        """Look up the documented error label for the current code."""
        code = self.error_code
        if code is None or code == 0:
            return None
        return self._require_profile().error_names.get(code)

    @property
    def device_family(self) -> str | None:
        """Map the NAME code to a known family."""
        code = self.name_code
        if code is None:
            return None
        return DEVICE_FAMILY_NAMES.get(code)


class SerialDigit28(Component):
    """One of the nine serial digits in the 2.8 window starting at 0x0116."""

    register_space = "input"
    value = _word(0x0116)


class SerialDigit2912(Component):
    """One of the nine serial digits in the 2.9+ window starting at 0x0117."""

    register_space = "input"
    value = _word(0x0117)


class State28(State):
    """2.8 input map: the nine serial digits start at 0x0116."""

    register_ranges: tuple[tuple[int, int], ...] = ((0x0100, 0x011E),)
    serial_digits = repeating_group(9, SerialDigit28, stride=1)


class State2912(State):
    """2.9–2.12 input map: WH at 0x0116, serial digits 0x0117–0x011F."""

    register_ranges: tuple[tuple[int, int], ...] = ((0x0100, 0x011F),)
    wh = _word(0x0116)
    serial_digits = repeating_group(9, SerialDigit2912, stride=1)


class State213(State2912):
    """2.13 adds WARNINGS and DR beyond the undocumented 0x0120–0x0129 gap."""

    register_ranges: tuple[tuple[int, int], ...] = (
        (0x0100, 0x011F),
        (0x012A, 0x012B),
    )
    warnings_raw = _word(0x012A)
    dr = _temperature(0x012B)


class State214(State2912):
    """2.14 adds fan steps in the reserved slot and the airflow/valve block."""

    register_ranges: tuple[tuple[int, int], ...] = (
        (0x0100, 0x011F),
        (0x012A, 0x012E),
    )
    fan_steps = _word(0x010D)
    warnings_raw = _word(0x012A)
    dr = _temperature(0x012B)
    airflow_intake = integer(0x012C, signed=False, unit="m³/h")
    airflow_exhaust = integer(0x012D, signed=False, unit="m³/h")
    airvalves = _word(0x012E)


class Settings(Component):
    """Typed holding registers shared by every documented TURKOV map."""

    setting_specs: ClassVar[tuple[SettingSpec, ...]] = ()

    on_off = _word(0x0001)
    temp_setpoint = integer(0x0002, signed=False, unit="°C")
    fan_speed = _word(0x0003)
    sezon = _word(0x0004)
    m1_speed = _word(0x0005)
    m2_speed = _word(0x0006)
    vav = integer(0x0007, signed=False, unit="Pa")
    vav2 = integer(0x0008, signed=False, unit="Pa")
    modbus_speed = _word(0x0009)


class Settings28(Settings):
    """2.8 link settings live at 0x0010–0x0012."""

    setting_specs = SETTING_SPECS_28
    register_ranges: tuple[tuple[int, int], ...] = (
        (0x0001, 0x0009),
        (0x0010, 0x0012),
    )
    modbus_address = _word(0x0010)
    parity_and_stopbits = _word(0x0011)
    kamin_mode = _word(0x0012)


class Settings2912(Settings):
    """2.9–2.12 adds link settings, humidity limits and six EC speeds."""

    setting_specs = SETTING_SPECS_2912
    register_ranges: tuple[tuple[int, int], ...] = ((0x0001, 0x0015),)
    modbus_address = _word(0x000A)
    parity_and_stopbits = _word(0x000B)
    kamin_mode = _word(0x000C)
    humibox_mode = _word(0x000D)
    hum_min = integer(0x000E, signed=False, unit="%")
    hum_max = integer(0x000F, signed=False, unit="%")
    ec_m1_1 = _percent(0x0010)
    ec_m1_2 = _percent(0x0011)
    ec_m1_3 = _percent(0x0012)
    ec_m2_1 = _percent(0x0013)
    ec_m2_2 = _percent(0x0014)
    ec_m2_3 = _percent(0x0015)


class Settings213(Settings2912):
    """2.13 adds the two disbalance fan stages."""

    setting_specs = SETTING_SPECS_213
    register_ranges: tuple[tuple[int, int], ...] = ((0x0001, 0x0017),)
    disbalance_m1 = _word(0x0016)
    disbalance_m2 = _word(0x0017)


class Settings214(Settings):
    """2.14 omits the EC block and retains link, humidity and disbalance registers."""

    setting_specs = SETTING_SPECS_214
    register_ranges: tuple[tuple[int, int], ...] = (
        (0x0001, 0x000F),
        (0x0016, 0x0017),
    )
    modbus_address = _word(0x000A)
    parity_and_stopbits = _word(0x000B)
    kamin_mode = _word(0x000C)
    humibox_mode = _word(0x000D)
    hum_min = integer(0x000E, signed=False, unit="%")
    hum_max = integer(0x000F, signed=False, unit="%")
    disbalance_m1 = _word(0x0016)
    disbalance_m2 = _word(0x0017)


type StateVariant = State28 | State2912 | State213 | State214
type SettingsVariant = Settings28 | Settings2912 | Settings213 | Settings214
