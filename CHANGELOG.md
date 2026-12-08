# Changelog

## 1.1.0
- Added optional native WPM time programs for heating circuit 1 and 2 setback/boost, hot water lock, thermal disinfection and circulation.
- Added native time, weekday select and number controls, including the documented 60–85 °C disinfection target range.
- Added read-only active-window binary sensors based on WPM coils 125 and 126.
- Added a separate 60-second schedule coordinator sharing the existing device lock.
- Added firmware, selector, stale snapshot and readback checks for schedule access; no automatic write retries.
- Added English and German translations and installation options; schedules are opt-in.
- Expanded offline regression tests to 50.
- Existing operating entities and register mappings retained.

## 1.0.1
- Added direct Marketplace installation link.
- Prepared release for public catalog inclusion.
- No functional changes.

## 1.0.0
- Added release metadata, German documentation and CI workflows.
- Verify firmware at setup and immediately before write operations.
- Reject invalid hot water limits, unknown Smart Grid inputs and writes to an unselected heating circuit.
- Treat invalid heating curve offsets as unknown without losing other measurements.
- Added offline regression tests for write guards.

## 0.9.0
- Added community branding and installation documentation.
- Added offline regression tests and a non-destructive API consistency check.
- Prepared repository metadata; retained existing Modbus settings and entity identifiers.

## 0.8.0
- Added polling statistics, reconnect handling and downloadable diagnostics.

## 0.7.0
- Added German and English translations and stable enum states.

## 0.6.0
- Added installation options for heating circuits and equipment.

## 0.5.0
- Added communication options.

## 0.4.0
- Added Smart Grid options flow.

## 0.3.0
- Added number and select controls.

## 0.2.0
- Extended sensors and binary sensors.

## 0.1.0
- Initial local Home Assistant integration.
