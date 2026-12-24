"""The TURKOV ventilation device over a caller-owned Modbus unit."""

from __future__ import annotations

from typing import TYPE_CHECKING

from modbus_connection.model import ComponentGroup, Device, UpdateReport

from .errors import MissingRegisterError, ProtocolDecodeError
from .layouts import SettingsVariant, StateVariant, VersionProbe
from .profiles import FirmwareProfile, profile_for_version

if TYPE_CHECKING:
    from modbus_connection import ModbusUnit

__all__ = ["TurkovVentilationDevice"]

STATE = ("state",)
SETTINGS = ("settings",)


class TurkovVentilationDevice(Device):
    """Read one TURKOV ventilation unit through separate state and settings calls."""

    def __init__(self, unit: ModbusUnit) -> None:
        """Bind the device to the caller's Modbus unit."""
        super().__init__(unit)
        self._version: int | None = None
        self._profile: FirmwareProfile | None = None
        self.state: StateVariant | None = None
        self.settings: SettingsVariant | None = None

    @property
    def profile(self) -> FirmwareProfile:
        """The firmware profile selected during setup."""
        if self._profile is None:
            msg = "the device has not been set up yet"
            raise RuntimeError(msg)
        return self._profile

    @property
    def version(self) -> int:
        """The VERSION register read during setup."""
        if self._version is None:
            msg = "the device has not been set up yet"
            raise RuntimeError(msg)
        return self._version

    async def _async_setup(self) -> None:
        """Read VERSION and select the State and Settings layout variants."""
        probe = VersionProbe(self.modbus_unit)
        probe_group = ComponentGroup(self.modbus_unit, [probe])
        try:
            await probe_group.async_read_raw()
        except IndexError as err:
            raise ProtocolDecodeError("incomplete VERSION response") from err
        version = probe.version
        if version is None:
            raise MissingRegisterError("input", 0x0100, 1, 0)
        profile = profile_for_version(version)
        self._version = version
        self._profile = profile
        self.state = profile.create_state(self.modbus_unit)
        self.settings = profile.create_settings(self.modbus_unit)

    async def async_update_state(self) -> UpdateReport:
        """Read the current installation state (Input registers)."""
        report = await self.async_poll(STATE)
        _raise_first_failure(report)
        return report

    async def async_update_settings(self) -> UpdateReport:
        """Read the installation settings (Holding registers)."""
        report = await self.async_poll(SETTINGS)
        _raise_first_failure(report)
        return report


def _raise_first_failure(report: UpdateReport) -> None:
    """Turn a ComponentGroup failure report back into its Modbus exception."""
    if report.failed:
        raise next(iter(report.failed.values()))
