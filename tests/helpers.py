"""Helpers that build mock units from the documented blocks of a profile."""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING

from modbus_connection.mock import MockModbusConnection, MockModbusUnit

from turkov_modbus_library import TurkovVentilationDevice, profile_for_version

if TYPE_CHECKING:
    from collections.abc import Mapping


def make_unit(
    version: int,
    input_values: Mapping[int, int] | None = None,
    holding_values: Mapping[int, int] | None = None,
) -> MockModbusUnit:
    """Return a mock unit preloaded with every address of the selected layouts."""
    profile = profile_for_version(version)
    input_words = {
        address: 0
        for start, end in profile.state_layout.register_ranges
        for address in range(start, end + 1)
    }
    holding_words = {
        address: 0
        for start, end in profile.settings_layout.register_ranges
        for address in range(start, end + 1)
    }
    input_words[0x0100] = version
    if input_values:
        input_words.update(input_values)
    if holding_values:
        holding_words.update(holding_values)
    unit = MockModbusConnection().for_unit(1)
    unit.load_raw({"input": input_words, "holding": holding_words})
    return unit


class _TestDevice(TurkovVentilationDevice):
    """Test convenience for asserting both independently refreshed views."""

    async def read_both(self) -> SimpleNamespace:
        """Read both subsystems independently and return their views for tests."""
        await self.async_update_state()
        await self.async_update_settings()
        nested_raw = await self.async_read_raw(("state", "settings"))
        raw = {
            (space, address): value
            for space, values in nested_raw.items()
            for address, value in values.items()
        }
        assert self.state is not None
        assert self.settings is not None
        return SimpleNamespace(
            version=self.version,
            profile=self.profile,
            input=self.state,
            holding=self.settings,
            raw=raw,
        )


def make_device(
    version: int,
    input_values: Mapping[int, int] | None = None,
    holding_values: Mapping[int, int] | None = None,
) -> _TestDevice:
    """Return a device around a preloaded mock unit."""
    return _TestDevice(make_unit(version, input_values, holding_values))
