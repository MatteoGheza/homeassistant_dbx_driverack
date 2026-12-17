# Changelog

## [0.2.1] - 2026-12-17

### Fixed

- The password field in the setup, reauthentication and reconfiguration forms
  is now masked.

## [0.2.0] - 2026-12-05

Requires Home Assistant 2026.3 or newer and pydbxdriverack 0.2.0.
Existing entities keep their IDs.

### Added

- Works with a PA2 that is switched off most of the time. Setup waits in the
  background, and while running the reconnect interval backs off to 2 minutes.
  The outage and the recovery are logged once each.
- Preset, mutes, AFS and crossover layout are pushed by the device instead of
  being polled every second. Changes made on the device show up immediately.
- AFS mode select (Live/Fixed).
- Reauthentication and reconfiguration flows.
- Diagnostics download, with the password redacted.
- Translations (English, Italian), entity icons, square brand icon.
- Tests with full coverage, ruff and pytest in CI.

### Changed

- The config flow checks the connection before creating the entry. The unused
  username field was removed.
- Entities belong to a device and are named after it.
- Input level sensors are disabled by default (they update every second).
- Preset names used by more than one slot get the slot number, so selecting
  them recalls the right preset.

### Fixed

- The preset select showed no value because the active preset was never read.

## [0.1.0]

First release.
