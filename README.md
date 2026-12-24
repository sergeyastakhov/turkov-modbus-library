# TURKOV Modbus Library

Async **read-only** Python library for TURKOV ventilation units on Modbus RTU.
It accepts a caller-owned `modbus-connection` unit and does not depend on Home Assistant.

![Вентиляционная установка TURKOV Zenit Heco](https://raw.githubusercontent.com/sergeyastakhov/turkov-modbus-library/main/docs/vent/images/turkov-ventilation-unit.jpg)

*Фото: [TURKOV, материалы для дилеров — раздел «Фото оборудования»](https://turkov.ru/clients/downloads/) (Zenit Heco X 560 E). Права принадлежат ООО «Турков».*

- Distribution: `turkov-modbus-library`
- Import name: `turkov_modbus_library`
- Version: `0.1.0`
- Firmware profiles: **2.8**, **2.9–2.12**, **2.13**, **2.14**
- Python: **3.14+**

## What it does

- Reads `VERSION` (`0x0100`) once during setup and selects the matching profile.
- Reads current installation **State** (Input registers) and **Settings** (Holding registers)
  independently, so callers can poll them at different rates.
- Setup is implicit: the first `async_update_state()` or `async_update_settings()` reads
  `VERSION`; callers do not need to invoke setup separately.
- Declares each profile variant as a standard `Component` layout; profiles are factories
  creating the matching State and Settings layout objects.
- Declares `SettingSpec` metadata for every Settings field: address, limits, step and unit.
- Exposes typed `device.state` and `device.settings` Components directly; raw words remain
  available on request.
- Decodes signed tenths of °C, hundredths of A, tenths of % humidity, percentages and
  whole-degree setpoints.
- Decodes profile-specific bitfields and parse errors as data.
- Contains **no write API** in `0.1.0`.

The main entry point is `TurkovVentilationDevice`:

```python
from turkov_modbus_library import TurkovVentilationDevice

device = TurkovVentilationDevice(unit)

await device.async_update_state()      # FC04, current installation state
state = device.state
print(state.version, device.profile.key)
print(state.d1, state.sht_humidity, state.m1, state.m2)

await device.async_update_settings()   # FC03, installation settings
settings = device.settings
print(settings.temp_setpoint)

raw = await device.async_read_raw(("state", "settings"))
print(raw["input"][0x0100])
```

`unit` is an already configured `ModbusUnit`; the caller owns the connection and its
serial/TCP lifecycle. The library never opens a port and never sends a write frame.

## Verification scope

The 2.13 profile was checked on a real unit through an RDP-forwarded COM port at
9600 8N1, address 1: FC03/FC04, all documented blocks, a live value comparison with
the panel and an actual `TEMP_SETPOINT` 16↔17 change through FC06 were observed. The
published read-only contract remains unchanged: FC16 and the write semantics of
other registers were not verified.

Profiles 2.8–2.12 and 2.14 are based on the producer's published maps; their mock
tests do not replace a live check on those firmware versions. `SHT_HUM` was confirmed
on the 2.13 instance as tenths of a percent. `WH` and the pressure words remain raw
integers until their scales are confirmed.

Details, sources, contradictions and live-check history:

- [Device facts](https://github.com/sergeyastakhov/turkov-modbus-library/blob/main/docs/vent/DEVICE-FACTS.md)
- [Research log](https://github.com/sergeyastakhov/turkov-modbus-library/blob/main/docs/vent/RESEARCH-LOG.md)
- [Bench plan](https://github.com/sergeyastakhov/turkov-modbus-library/blob/main/docs/vent/BENCH-PLAN.md)
- [Producer sources](https://github.com/sergeyastakhov/turkov-modbus-library/blob/main/docs/vent/sources/README.md)
- [Extracted documentation](https://github.com/sergeyastakhov/turkov-modbus-library/blob/main/docs/vent/extracted-text/README.md)

## Installation

```powershell
pip install turkov-modbus-library
```

## Development

```powershell
pip install -e ".[test]"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
python -m pytest -p pytest_asyncio.plugin -q
ruff format --check .
ruff check .
mypy src
```

The package is typed (`py.typed`) and tested on the `modbus-connection` mock backend.

## License

[MIT](https://github.com/sergeyastakhov/turkov-modbus-library/blob/main/LICENSE)
