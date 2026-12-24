# Changelog

## 0.1.0

- Added read-only support for TURKOV firmware profiles 2.8, 2.9–2.12, 2.13 and 2.14.
- Added profile detection from `VERSION`, separate State/Settings polling and direct typed Components.
- Added `SettingSpec` metadata for every Holding setting.
- Added raw-word diagnostics, bitfield values, temperature/current/percentage decoders
  and versioned error-code labels.
- Added a `modbus-connection` mock test suite and the 2.13 live-verified value contract.
