![Dimplex Modbus – Community Integration](custom_components/dimplex_modbus/brand/logo@2x.png)

# Dimplex Modbus

[![Open in Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=bradlrein&repository=dimplex-modbus&category=integration)

Independent local Home Assistant integration for Dimplex heat pumps with a Modbus interface. Version 1.1.0. [Deutsch](README.de.md).

## Compatibility

Development and practical testing have focused on the LA 12S-TU, WPM L23.2, LWPM-410 Modbus RTU interface and an RS485-to-Modbus TCP gateway. Other models and firmware versions are not yet validated. The current config flow accepts L23.2 only. Home Assistant Core 2026.12.0 is the development baseline.

The gateway must translate Modbus TCP to Modbus RTU (not a raw serial tunnel). Configure its serial parameters to match the LWPM-410 and the controller. Register addresses in the library are zero-based.

## Features

- Local polling of temperatures, setpoints, operating hours, thermal energy and operating/error states.
- Digital inputs and outputs, pump and compressor status.
- Domestic hot water settings, heating curve offsets, operating mode and optional Smart Grid control.
- Configurable communication parameters and installation-dependent entities.
- German and English translations, communication statistics and downloadable diagnostics.

Some write operations remain experimental. The supported firmware is checked at setup and again before each write. Smart Grid electric boost is intentionally blocked. The heating circuit 2 offset is writable only while circuit 2 is selected by the controller; the integration does not change the selector automatically. The installation options select which entities are exposed; they do not configure the actual heat pump or suppress all register reads.

## Native time programs (since 1.1.0)

Enable **Native time programs** in the integration options to expose the schedules stored in the WPM. The feature is disabled by default, including for existing installations. The schedules run on the heat pump even when Home Assistant is stopped.

| Program | Available controls |
| --- | --- |
| Heating circuit 1 setback and boost | Two time windows, weekday selection, 0–19 K magnitude |
| Heating circuit 2 setback and boost | Same controls, when circuit 2 is enabled |
| Hot water lock | Two time windows and weekday selection |
| Thermal disinfection | Start time, yes/no per weekday, target 60–85 °C |
| Hot water circulation | Two time windows and weekday selection; requires the hot water circulation option |

Normal schedules provide four weekday choices (No, Yes, Window 1, Window 2). The controller determines whether a window is active, including at midnight. Read-only binary sensors display the active windows reported by the WPM. Disinfection has a single activity sensor. Changes at the WPM are reflected in Home Assistant after the next schedule refresh; changes in HA are written to the WPM and verified by reading back the settings.

The schedule coordinator refreshes every 60 seconds and shares the existing device connection and lock. Schedule reads write the Modbus selector (register 272) but do not edit the schedule settings. Do not enable the feature if another Modbus client accesses the same controller. Reads and writes require firmware L23.2. A stale snapshot or failed verification blocks the edit or further edits until a successful refresh; verify uncertain writes on the controller. No blind write retries or rollback are performed.

**Hot water safety:** The disinfection target range of 60–85 °C follows the documented controller range; it is not a recommended operating range for every installation. Observe the equipment's permitted temperatures and ensure suitable scald protection. A storage temperature setting alone does not establish effective thermal disinfection of the complete system. Enabling this feature does not automatically change or activate existing schedules.

## Important operational limits

- Use only a trusted local network. Modbus TCP in this setup has no authentication or encryption; never forward its port to the internet.
- Before enabling Smart Grid, verify the flex-input configuration on the WPM and ensure no competing client or external input controls these coils. Return Smart Grid to normal before disabling the option or uninstalling the integration. A disconnect or restart does not reset a command already accepted by the controller.
- A write error does not prove a command was not applied. Verify the state on the controller; commands are not automatically retried. Heating curve writes, Smart Grid reduced mode and special operating modes require testing on the actual installation. The controller's own safety limits remain essential.
- Only one Modbus master should control the gateway. Do not run a production and test installation against it at the same time.

## Marketplace installation

After public release, add `https://github.com/bradlrein/dimplex-modbus` as a custom repository in the Home Assistant Marketplace. Inclusion in the public catalog is a separate step. Home Assistant 2026.11 and later use the built-in Marketplace instead of the HACS custom integration.

## Manual installation

1. Back up your Home Assistant configuration. Stop any previous polling of the same heat pump (keep unrelated Modbus hubs intact).
2. In the Home Assistant Terminal & SSH app, create the destination directory if needed:

   ```sh
   mkdir -p /config/custom_components
   ```

3. Copy the complete `custom_components/dimplex_modbus/` directory to `/config/custom_components/`. With an existing SSH setup, from the project root on your computer:

   ```sh
   scp -r custom_components/dimplex_modbus USER@HA_HOST:/config/custom_components/
   ```

4. On Home Assistant OS run `ha core check`, then `ha core restart` if the check succeeds.
5. Open **Settings → Devices & services → Add integration → Dimplex Modbus**. Enter the Modbus TCP gateway address, port (usually 502) and device ID (usually 1).
6. Enable Smart Grid only if the corresponding controller flex inputs are configured for Smart Grid. Configure the installed heating circuits and components through the integration's options.

Defaults: polling interval 10 s, timeout 10 s, message spacing 0 ms. Avoid concurrent Modbus clients accessing the same gateway. Do not delete the global `modbus: !include modbus.yaml` entry if it is used for other devices.

## Updating

Copy the complete updated integration folder, check configuration and restart Home Assistant. Do not remove and re-add the config entry for a normal update. Existing unique IDs are retained. The translated display state of enum sensors is not necessarily the raw state used in automations; inspect Developer Tools → States.

## Troubleshooting and diagnostics

Check the gateway connection and the Home Assistant system log. Use the integration's **Download diagnostics** option and review the file for private information before sharing. Enable optional diagnostic entities to inspect polling duration and failures.

## Development

`src/dimplex_modbus/` is the canonical standalone library. `custom_components/dimplex_modbus/api/` is its bundled copy. Both are kept in the repository so the integration installs without a separate PyPI publication.

```sh
python -m pip install -e .
python tools/sync_api.py          # compare; does not change files
python tools/sync_api.py --apply  # explicit sync after reviewing differences
bash tools/check_all.sh
```

The offline unit tests use Python's standard `unittest` module and simulated reads. They do not execute the local manual device scripts or test the full Home Assistant runtime. Never run manual write tests against a production installation without reviewing them.

## Disclaimer

This is an independent, community-developed integration. It is not affiliated with, endorsed by, or officially supported by Dimplex, Glen Dimplex or Home Assistant. Product names identify compatible equipment. The project uses its own community artwork.

## License

This project is distributed under [GNU GPL version 3 only](LICENSE) (`GPL-3.0-only`). Independently installed dependencies retain their own licenses. The `modbus-connection` 4.12.8 library is Apache-2.0 and `tmodbus` 1.1.0 is BSD-3-Clause.

## Register references

Register and status mappings target WPM L23.2, based on the Dimplex documentation and the L23.2 register list used during development. See the [Dimplex Modbus RTU documentation](https://dimplex.atlassian.net/wiki/spaces/DW/pages/3439984643). Original manufacturer documents are not redistributed here.
