"""Typed value decoding and profile-dependent optional fields."""

from __future__ import annotations

import pytest

from .helpers import make_device


async def test_temperature_current_and_numeric_scales() -> None:
    """Signed tenths, hundredths and integer percentages use the documented scales."""
    device = make_device(
        213,
        {
            0x0101: 235,
            0x0102: 0xFFE7,
            0x0103: 0xFFFF,
            0x0106: 4,
            0x0109: 123,
            0x010A: 16,
            0x010B: 159,
            0x010C: 612,
            0x010E: 1,
            0x0112: 25,
            0x0113: 23,
            0x0114: 150,
            0x0115: 151,
            0x0116: 100,
        },
        {0x0002: 17},
    )
    snap = await device.read_both()
    assert snap.input.d1 == 23.5
    assert snap.input.d2 == -2.5
    assert snap.input.d3 == -0.1
    assert snap.input.filter_percent == 4
    assert snap.input.current_m1 == 1.23
    assert snap.input.current_m2 == 0.16
    assert snap.input.sht_temperature == 15.9
    assert snap.input.sht_humidity == 61.2
    assert snap.input.mode_activity == 1
    assert snap.input.m1 == 25
    assert snap.input.m2 == 23
    assert snap.input.pa_1 == 150
    assert snap.input.pa_2 == 151
    assert snap.input.wh == 100
    assert snap.holding.temp_setpoint == 17
    assert snap.raw[("input", 0x0101)] == 235


@pytest.mark.parametrize(("word", "percent"), [(612, 61.2), (622, 62.2)])
async def test_humidity_uses_tenths_of_a_percent(word: int, percent: float) -> None:
    """SHT_HUM is returned in percent with a factor of 0.1."""
    snap = await make_device(213, {0x010C: word}).read_both()
    assert snap.input.sht_humidity == percent


async def test_device_family_and_serial_number() -> None:
    """NAME maps to a documented family and serial digits concatenate in order."""
    snap = await make_device(
        213,
        {
            0x0108: 3,
            0x0117: 2,
            0x0118: 6,
            0x0119: 0,
            0x011A: 3,
            0x011B: 0,
            0x011C: 0,
            0x011D: 0,
            0x011E: 9,
            0x011F: 4,
        },
    ).read_both()
    assert snap.input.name_code == 3
    assert snap.input.device_family == "Zenit"
    assert snap.input.serial_number == "260300094"


def _filled_serial(prefix: int, digits: str) -> dict[int, int]:
    return {prefix + offset: int(digit) for offset, digit in enumerate(digits)}


@pytest.mark.parametrize(
    ("version", "prefix"),
    [(208, 0x0116), (209, 0x0117), (213, 0x0117), (214, 0x0117)],
)
async def test_serial_number_respects_profile_shift(version: int, prefix: int) -> None:
    """The first serial digit is at 0x0116 in 2.8 and at 0x0117 later."""
    snap = await make_device(version, _filled_serial(prefix, "123456789")).read_both()
    assert snap.input.serial_number == "123456789"


@pytest.mark.parametrize(
    ("version", "code", "expected"),
    [
        (208, 2, "FTR"),
        (208, 81, "H485"),
        (209, 2, "FTR"),
        (209, 81, None),
        (213, 2, "FTR"),
        (213, 70, "ARN"),
        (213, 71, None),
        (214, 71, "ROR"),
        (214, 250, None),
    ],
)
async def test_error_codes_are_versioned_and_unknown_codes_are_preserved(
    version: int, code: int, expected: str | None
) -> None:
    """Known codes carry their profile label; unknown nonzero codes stay present."""
    snap = await make_device(version, {0x0107: code}).read_both()
    assert snap.input.error_code == code
    assert snap.input.error_name == expected


async def test_zero_error_has_no_label() -> None:
    """An error code of zero is retained as a number without inventing a label."""
    snap = await make_device(213, {0x0107: 0}).read_both()
    assert snap.input.error_code == 0
    assert snap.input.error_name is None


async def test_bitfields_keep_unknown_bits_separate() -> None:
    """SETUP exposes documented flags and retains unknown bits in the raw value."""
    snap = await make_device(213, {0x010F: 0x8001}).read_both()
    setup = snap.input.setup
    assert setup is not None
    assert setup.flags["electric_heater"] is True
    assert setup.flags["water_heater"] is False
    assert setup.unknown_bits == 0x8000
    assert setup.active_names == ("electric_heater",)
    assert snap.raw[("input", 0x010F)] == 0x8001


async def test_warning_bits_depend_on_profile() -> None:
    """2.13 documents bits 0–8, 2.14 documents bits 0–11."""
    raw = (1 << 8) | (1 << 9) | (1 << 15)
    old = await make_device(213, {0x012A: raw}).read_both()
    new = await make_device(214, {0x012A: raw}).read_both()
    assert old.input.warnings is not None
    assert new.input.warnings is not None
    assert old.input.warnings.active_names == ("disbalance_low_outdoor_temperature",)
    assert new.input.warnings.active_names == (
        "disbalance_low_outdoor_temperature",
        "kitchen_low_outdoor_temperature",
    )
    assert old.input.warnings.unknown_bits == (1 << 9) | (1 << 15)
    assert new.input.warnings.unknown_bits == 1 << 15


async def test_events_add_cooler_bit_in_214() -> None:
    """A bit known only in 2.14 stays unknown in 2.13."""
    old = await make_device(213, {0x0111: 1 << 6}).read_both()
    new = await make_device(214, {0x0111: 1 << 6}).read_both()
    assert old.input.events is not None
    assert new.input.events is not None
    assert old.input.events.active_names == ()
    assert old.input.events.unknown_bits == 1 << 6
    assert new.input.events.active_names == ("air_conditioner_running",)


async def test_fan_mode_is_enum_before_214_and_mask_in_214() -> None:
    """The same FAN_MODE word has profile-specific semantics."""
    old = await make_device(213, {0x0110: 1}).read_both()
    new = await make_device(214, {0x0110: (1 << 3) | (1 << 7)}).read_both()
    assert old.input.fan_mode is not None
    assert old.input.fan_mode.name == "manual"
    assert new.input.fan_mode is not None
    assert new.input.fan_mode.name is None
    assert new.input.fan_mode.active_flags == ("turbo",)
    assert new.input.fan_mode.unknown_bits == 1 << 7


async def test_optional_fields_are_none_and_absent_from_raw() -> None:
    """A profile without WARNINGS, airflow or 2.14 features does not fabricate them."""
    old = await make_device(212).read_both()
    mid = await make_device(213).read_both()
    new = await make_device(214).read_both()
    assert old.input.warnings is None
    assert getattr(old.input, "dr", None) is None
    assert getattr(old.input, "fan_steps", None) is None
    assert getattr(old.input, "airflow_intake", None) is None
    assert getattr(old.input, "airvalves", None) is None
    assert ("input", 0x012A) not in old.raw
    assert mid.input.warnings is not None
    assert getattr(mid.input, "fan_steps", None) is None
    assert getattr(mid.input, "airflow_intake", None) is None
    assert new.input.warnings is not None
    assert new.input.fan_steps == 0
    assert new.input.airflow_intake == 0
    assert new.input.airvalves == 0
    assert ("input", 0x012C) in new.raw


async def test_214_holding_does_not_expose_ec_profiles_as_active_fields() -> None:
    """Reserved 0x0010–0x0015 are not decoded as EC values in 2.14."""
    snap = await make_device(214).read_both()
    assert getattr(snap.holding, "ec_m1_1", None) is None
    assert getattr(snap.holding, "ec_m2_3", None) is None
    assert snap.holding.disbalance_m1 == 0
    assert ("holding", 0x0010) not in snap.raw


async def test_28_and_29_link_values_decode_from_their_own_addresses() -> None:
    """0x0010 means address in 2.8 and EC speed in 2.9+."""
    old = await make_device(208, holding_values={0x0010: 7, 0x0011: 1, 0x0012: 1}).read_both()
    new = await make_device(
        209, holding_values={0x000A: 7, 0x000B: 1, 0x000C: 1, 0x0010: 42}
    ).read_both()
    assert old.holding.modbus_address == 7
    assert old.holding.parity_and_stopbits == 1
    assert old.holding.kamin_mode == 1
    assert getattr(old.holding, "ec_m1_1", None) is None
    assert new.holding.modbus_address == 7
    assert new.holding.ec_m1_1 == 42
