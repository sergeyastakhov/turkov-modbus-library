"""Defensive branches and malformed-response handling."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from turkov_modbus_library import (
    BitFieldValue,
    MissingRegisterError,
    ProtocolDecodeError,
    TurkovVentilationDevice,
)

from .helpers import make_unit


def test_missing_register_error_keeps_context() -> None:
    """The error names the space and registers of the short response."""
    err = MissingRegisterError("input", 0x0100, 3, 2)
    assert err.space == "input"
    assert err.address == 0x0100
    assert err.expected == 3
    assert err.actual == 2
    assert "expected 3" in str(err)


def test_bitfield_is_set_and_none_for_unknown_names() -> None:
    """A named bit returns its state and an unknown name returns None."""
    value = BitFieldValue(raw=1, names=((0, "a"), (1, "b")))
    assert value.is_set("a") is True
    assert value.is_set("b") is False
    assert value.is_set("missing") is None


async def test_device_exposes_its_unit() -> None:
    """The caller can retrieve the Modbus unit it passed to the device."""
    unit = make_unit(213)
    assert TurkovVentilationDevice(unit).modbus_unit is unit


async def test_empty_version_response_is_a_protocol_error() -> None:
    """An empty VERSION answer is wrapped in a library protocol error."""
    unit = make_unit(213)
    unit.read_input_registers = AsyncMock(return_value=[])
    with pytest.raises(ProtocolDecodeError, match="VERSION"):
        await TurkovVentilationDevice(unit).async_ensure_setup()


async def test_non_decimal_serial_digit_is_a_decode_error() -> None:
    """A serial word outside 0..9 is not silently turned into a character."""
    unit = make_unit(213, {0x0117: 10})
    device = TurkovVentilationDevice(unit)
    await device.async_update_state()
    state = device.state
    assert state is not None
    with pytest.raises(ProtocolDecodeError, match="not decimal"):
        _ = state.serial_number
