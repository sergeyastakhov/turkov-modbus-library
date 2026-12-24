"""Read-only TURKOV Modbus protocol support for the documented 2.8–2.14 maps."""

from .device import TurkovVentilationDevice
from .errors import (
    MissingRegisterError,
    ProtocolDecodeError,
    TurkovError,
    UnsupportedFirmwareError,
)
from .fields import BitFieldValue, FanModeValue
from .layouts import (
    Settings,
    Settings28,
    Settings213,
    Settings214,
    Settings2912,
    State,
    State28,
    State213,
    State214,
    State2912,
    VersionProbe,
)
from .profiles import (
    PROFILES,
    PROFILES_BY_VERSION,
    FirmwareProfile,
    profile_for_version,
)
from .readings import DEVICE_FAMILY_NAMES
from .settings_specs import SettingSpec

__version__ = "0.1.0"

__all__ = [
    "DEVICE_FAMILY_NAMES",
    "PROFILES",
    "PROFILES_BY_VERSION",
    "BitFieldValue",
    "FanModeValue",
    "FirmwareProfile",
    "MissingRegisterError",
    "ProtocolDecodeError",
    "SettingSpec",
    "Settings",
    "Settings28",
    "Settings213",
    "Settings214",
    "Settings2912",
    "State",
    "State28",
    "State213",
    "State214",
    "State2912",
    "TurkovError",
    "TurkovVentilationDevice",
    "UnsupportedFirmwareError",
    "VersionProbe",
    "profile_for_version",
]
