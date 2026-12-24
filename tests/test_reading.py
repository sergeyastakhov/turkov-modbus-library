"""Separate State/Settings polling, profile setup and transport error propagation."""

from __future__ import annotations

import pytest
from modbus_connection import ModbusProtocolError, ModbusTimeoutError
from modbus_connection.mock import MockModbusConnection

from turkov_modbus_library import (
    ProtocolDecodeError,
    State,
    TurkovVentilationDevice,
    UnsupportedFirmwareError,
    profile_for_version,
)

from .helpers import make_unit


def _events(unit, start: int = 0) -> list[tuple[str, int, int]]:
    return [(event.register_type, event.address, event.count) for event in unit.read_events[start:]]


@pytest.mark.parametrize("version", [208, 209, 213, 214])
async def test_setup_selects_profile_by_reading_only_version(version: int) -> None:
    """Setup reads VERSION once and chooses the profile without a full poll."""
    unit = make_unit(version)
    device = TurkovVentilationDevice(unit)
    await device.async_ensure_setup()
    assert device.version == version
    assert device.profile is profile_for_version(version)
    assert device.state is not None
    assert device.settings is not None
    assert _events(unit) == [("input", 0x0100, 1)]
    await device.async_ensure_setup()
    assert _events(unit) == [("input", 0x0100, 1)]


@pytest.mark.parametrize("version", [208, 209, 213, 214])
async def test_state_and_settings_reads_are_independent(version: int) -> None:
    """State polling touches Input only and Settings polling touches Holding only."""
    unit = make_unit(version)
    device = TurkovVentilationDevice(unit)
    await device.async_update_state()
    assert _events(unit)[0] == ("input", 0x0100, 1)
    assert all(space == "input" for space, _address, _count in _events(unit)[1:])

    start = len(unit.read_events)
    await device.async_update_settings()
    new_events = _events(unit, start)
    assert new_events
    assert all(space == "holding" for space, _address, _count in new_events)
    assert device.settings is not None
    assert device.state is not None
    assert device.state.d1 is not None
    assert device.settings is not None
    assert device.settings.temp_setpoint is not None


async def test_first_settings_update_also_runs_setup_implicitly() -> None:
    """A Settings update as the first call selects the profile and reads Holding."""
    unit = make_unit(213)
    device = TurkovVentilationDevice(unit)
    await device.async_update_settings()
    assert device.profile.key == "2.13"
    assert device.state is not None
    assert device.settings is not None
    assert device.settings.temp_setpoint is not None
    assert _events(unit)[0] == ("input", 0x0100, 1)
    assert all(space == "holding" for space, _address, _count in _events(unit)[1:])


@pytest.mark.parametrize("version", [208, 209, 213, 214])
async def test_reading_never_sends_a_write(version: int) -> None:
    """Both updates are read-only."""
    unit = make_unit(version)
    writes: list[object] = []
    unit.on_write(writes.append)
    device = TurkovVentilationDevice(unit)
    await device.async_update_state()
    await device.async_update_settings()
    assert writes == []


async def test_213_does_not_cross_undocumented_gaps() -> None:
    """No request for 2.13 crosses 0x0120–0x0129 or reads 0x012C–0x012E."""
    unit = make_unit(213)
    device = TurkovVentilationDevice(unit)
    await device.async_update_state()
    await device.async_update_settings()
    events = _events(unit)
    for register_type, address, count in events:
        end = address + count - 1
        assert not (address <= 0x0129 and end >= 0x0120)
        if register_type == "input":
            assert not (address <= 0x012E and end >= 0x012C)
    assert ("input", 0x012A, 2) in events


async def test_214_reads_airflow_and_skips_reserved_holding() -> None:
    """2.14 reads its documented tail and does not request reserved 0x10–0x15."""
    unit = make_unit(214)
    device = TurkovVentilationDevice(unit)
    await device.async_update_state()
    await device.async_update_settings()
    events = _events(unit)
    assert ("input", 0x012A, 5) in events
    for register_type, address, count in events:
        if register_type == "holding":
            end = address + count - 1
            assert not (address <= 0x0015 and end >= 0x0010)


async def test_profile_is_fixed_after_setup() -> None:
    """A later State poll does not silently switch the profile on changed VERSION."""
    unit = make_unit(213)
    device = TurkovVentilationDevice(unit)
    await device.async_ensure_setup()
    unit.input[0x0100] = 214
    await device.async_update_state()
    assert device.profile.key == "2.13"


async def test_version_read_failure_is_not_masked() -> None:
    """A timeout while detecting the profile propagates unchanged."""
    unit = make_unit(213)
    unit.fail_read(0x0100, ModbusTimeoutError("timeout"), register_type="input")
    with pytest.raises(ModbusTimeoutError, match="timeout"):
        await TurkovVentilationDevice(unit).async_ensure_setup()


async def test_state_read_failure_is_not_masked() -> None:
    """A State block error propagates instead of returning a partial state view."""
    unit = make_unit(213)
    device = TurkovVentilationDevice(unit)
    await device.async_ensure_setup()
    unit.fail_read(0x0100, ModbusProtocolError("bad crc"), register_type="input")
    with pytest.raises(ModbusProtocolError, match="bad crc"):
        await device.async_update_state()


async def test_settings_read_failure_is_not_masked() -> None:
    """A Holding block error propagates unchanged from the Settings poll."""
    unit = make_unit(213)
    device = TurkovVentilationDevice(unit)
    await device.async_ensure_setup()
    unit.fail_read(0x0001, ModbusProtocolError("bad crc"))
    with pytest.raises(ModbusProtocolError, match="bad crc"):
        await device.async_update_settings()


async def test_unsupported_version_stops_before_map_reads() -> None:
    """An unsupported VERSION gives the typed error and no further reads."""
    unit = MockModbusConnection().for_unit(1)
    unit.input[0x0100] = 207
    with pytest.raises(UnsupportedFirmwareError):
        await TurkovVentilationDevice(unit).async_ensure_setup()
    assert _events(unit) == [("input", 0x0100, 1)]


async def test_components_exist_before_first_poll() -> None:
    """State and Settings are directly usable Components after setup."""
    unit = make_unit(213)
    device = TurkovVentilationDevice(unit)
    await device.async_ensure_setup()
    assert device.state is not None
    assert device.settings is not None
    assert device.state.d1 is None
    assert device.settings.temp_setpoint is None
    assert device.state.setup is None
    assert device.state.events is None
    assert device.state.fan_mode is None
    assert device.state.warnings is None
    assert device.state.error_name is None
    assert device.state.device_family is None
    with pytest.raises(ProtocolDecodeError, match="not decoded"):
        _ = device.state.serial_number


async def test_upstream_state_helpers_require_profile_and_serial_group() -> None:
    """An unbound common State does not invent profile data or a serial array."""
    state = State(make_unit(213))
    await state.async_read_raw()
    with pytest.raises(RuntimeError, match="firmware profile"):
        _ = state.setup
    with pytest.raises(ProtocolDecodeError, match="nine instances"):
        _ = state.serial_number
