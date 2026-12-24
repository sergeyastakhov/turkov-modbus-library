"""Profile registry and per-profile register data."""

from __future__ import annotations

import pytest
from modbus_connection.mock import MockModbusConnection

from turkov_modbus_library import (
    PROFILES,
    PROFILES_BY_VERSION,
    UnsupportedFirmwareError,
    profile_for_version,
)


@pytest.mark.parametrize(
    ("version", "key"),
    [
        pytest.param(208, "2.8", id="2.8"),
        pytest.param(209, "2.9-2.12", id="2.9"),
        pytest.param(210, "2.9-2.12", id="2.10"),
        pytest.param(211, "2.9-2.12", id="2.11"),
        pytest.param(212, "2.9-2.12", id="2.12"),
        pytest.param(213, "2.13", id="2.13"),
        pytest.param(214, "2.14", id="2.14"),
    ],
)
def test_every_supported_version_selects_its_profile(version: int, key: str) -> None:
    """Every documented VERSION code maps to the matching immutable profile."""
    assert profile_for_version(version).key == key
    assert PROFILES_BY_VERSION[version] is profile_for_version(version)


@pytest.mark.parametrize("version", [None, True, 207, 215, 999, "213"])
def test_unsupported_versions_raise(version: object) -> None:
    """Absent, old, unknown and non-integer versions are refused."""
    with pytest.raises(UnsupportedFirmwareError) as caught:
        profile_for_version(version)  # type: ignore[arg-type]
    assert caught.value.version == version


def test_four_distinct_immutable_profiles() -> None:
    """There are exactly the four documented profile families."""
    assert [profile.key for profile in PROFILES] == ["2.8", "2.9-2.12", "2.13", "2.14"]
    for profile in PROFILES:
        with pytest.raises(AttributeError):
            profile.key = "changed"  # type: ignore[misc]


def test_serial_and_link_addresses_move_between_208_and_209() -> None:
    """The 2.8 serial/link addresses differ from all newer profiles."""
    old = profile_for_version(208)
    new = profile_for_version(209)
    assert old.serial_addresses == tuple(range(0x0116, 0x011F))
    assert new.serial_addresses == tuple(range(0x0117, 0x0120))
    old_fields = {
        name: field.address for name, field in old.settings_layout.declared_fields.items()
    }
    new_fields = {
        name: field.address for name, field in new.settings_layout.declared_fields.items()
    }
    assert old_fields["modbus_address"] == 0x0010
    assert new_fields["modbus_address"] == 0x000A
    assert old_fields["parity_and_stopbits"] == 0x0011
    assert new_fields["parity_and_stopbits"] == 0x000B
    assert old_fields["kamin_mode"] == 0x0012
    assert new_fields["kamin_mode"] == 0x000C
    assert "wh" not in old.state_layout.declared_fields
    assert "wh" in new.state_layout.declared_fields


def test_optional_fields_appear_only_in_their_profiles() -> None:
    """Warnings, DR, fan steps, airflow and air valves are versioned data."""
    names = {profile.key: set(profile.state_layout.declared_fields) for profile in PROFILES}
    for key in ("2.8", "2.9-2.12"):
        assert "warnings_raw" not in names[key]
        assert "dr" not in names[key]
    for key in ("2.8", "2.9-2.12", "2.13"):
        assert "fan_steps" not in names[key]
        assert "airflow_intake" not in names[key]
        assert "airvalves" not in names[key]
    assert {"warnings_raw", "dr"} <= names["2.13"]
    assert {
        "warnings_raw",
        "dr",
        "fan_steps",
        "airflow_intake",
        "airflow_exhaust",
        "airvalves",
    } <= names["2.14"]
    assert set(profile_for_version(214).settings_layout.declared_fields).isdisjoint(
        {"ec_m1_1", "ec_m1_2", "ec_m1_3", "ec_m2_1", "ec_m2_2", "ec_m2_3"}
    )


def test_profiles_are_factories_for_declarative_component_layouts() -> None:
    """Each profile creates its declared input and holding Component variant."""
    unit = MockModbusConnection().for_unit(1)
    for profile in PROFILES:
        state_layout = profile.create_state(unit)
        settings_layout = profile.create_settings(unit)
        assert isinstance(state_layout, profile.state_layout)
        assert isinstance(settings_layout, profile.settings_layout)
        assert state_layout is not profile.create_state(unit)
        assert state_layout.register_ranges is not None
        assert settings_layout.register_ranges is not None
    assert len({profile.state_layout for profile in PROFILES}) == 4
    assert len({profile.settings_layout for profile in PROFILES}) == 4


def test_serial_digits_are_a_nine_instance_repeating_group() -> None:
    """The serial window is an array, not nine separately declared fields."""
    for version, start in ((208, 0x0116), (209, 0x0117), (213, 0x0117), (214, 0x0117)):
        profile = profile_for_version(version)
        group = profile.state_layout.serial_digits
        assert group.count == 9
        assert group.stride == 1
        assert group.component_class.register_space == "input"
        digit_field = group.component_class.declared_fields["value"]
        assert digit_field.address == start


def test_setting_specs_match_their_holding_fields() -> None:
    """Every Settings field has one spec with the same address."""
    for profile in PROFILES:
        layout = profile.settings_layout
        specs = layout.setting_specs
        assert {spec.name for spec in specs} == set(layout.declared_fields)
        assert len(specs) == len(layout.declared_fields)
        for spec in specs:
            assert spec.address == layout.declared_fields[spec.name].address
    assert (
        next(
            spec.maximum
            for spec in profile_for_version(213).settings_layout.setting_specs
            if spec.name == "fan_speed"
        )
        == 4
    )
    assert (
        next(
            spec.maximum
            for spec in profile_for_version(214).settings_layout.setting_specs
            if spec.name == "fan_speed"
        )
        == 12
    )
