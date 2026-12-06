
import logging

import probatio

from modbus_connection import ModbusError

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    ConfigEntry,
    OptionsFlowWithReload,
)

from homeassistant.core import callback

from homeassistant.const import CONF_HOST, CONF_PORT

from .api import DimplexDevice
from .const import (
    DOMAIN,
    DEFAULT_PORT,
    DEFAULT_DEVICE_ID,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TIMEOUT,
    DEFAULT_MESSAGE_SPACING,
    CONF_DEVICE_ID,
    CONF_SMART_GRID,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_MESSAGE_SPACING,
    MIN_SCAN_INTERVAL,
    MAX_SCAN_INTERVAL,
    MIN_TIMEOUT,
    MAX_TIMEOUT,
    MIN_MESSAGE_SPACING,
    MAX_MESSAGE_SPACING,
    INSTALLATION_OPTIONS,
)

_LOGGER = logging.getLogger(__name__)


class DimplexConfigFlow(ConfigFlow, domain=DOMAIN):

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ):
        return DimplexOptionsFlow()

    async def async_step_user(
        self,
        user_input=None,
    ) -> ConfigFlowResult:

        errors = {}

        if user_input is not None:

            user_input[CONF_HOST] = (
                user_input[CONF_HOST].strip().lower()
            )

            host = user_input[CONF_HOST]
            port = user_input[CONF_PORT]
            device_id = user_input[CONF_DEVICE_ID]

            if (
                not host
                or not 1 <= port <= 65535
                or not 1 <= device_id <= 247
            ):
                errors["base"] = "invalid_config"

            else:
                self._async_abort_entries_match({
                    CONF_HOST: host,
                    CONF_PORT: port,
                    CONF_DEVICE_ID: device_id,
                })

                device = DimplexDevice(
                    host=host,
                    port=port,
                    device_id=device_id,
                    smart_grid_enabled=user_input[
                        CONF_SMART_GRID
                    ],
                )

                try:
                    await device.async_initialize()

                    if device.firmware_version != "L23.2":
                        errors["base"] = "unsupported_firmware"
                    else:
                        await device.async_update()

                except (ModbusError, OSError):
                    errors["base"] = "cannot_connect"

                except Exception:
                    _LOGGER.exception("Unexpected setup error")
                    errors["base"] = "unknown"

                finally:
                    await device.async_close()

                if not errors:
                    return self.async_create_entry(
                        title=f"Dimplex ({host})",
                        data=user_input,
                    )

        schema = probatio.Schema({
            probatio.Required(CONF_HOST): str,

            probatio.Required(
                CONF_PORT,
                default=DEFAULT_PORT,
            ): int,

            probatio.Required(
                CONF_DEVICE_ID,
                default=DEFAULT_DEVICE_ID,
            ): int,

            probatio.Required(
                CONF_SMART_GRID,
                default=False,
            ): bool,
        })

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )


class DimplexOptionsFlow(OptionsFlowWithReload):
    """Configure Dimplex integration options."""

    async def async_step_init(
        self,
        user_input=None,
    ) -> ConfigFlowResult:

        errors = {}

        defaults = {
            CONF_SMART_GRID: self.config_entry.data.get(
                CONF_SMART_GRID, False
            ),
            CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
            CONF_TIMEOUT: DEFAULT_TIMEOUT,
            CONF_MESSAGE_SPACING: DEFAULT_MESSAGE_SPACING,

            **INSTALLATION_OPTIONS,
        }

        values = {
            **defaults,
            **self.config_entry.options,
        }

        if user_input is not None:

            values.update(user_input)

            if not (
                MIN_SCAN_INTERVAL
                <= values[CONF_SCAN_INTERVAL]
                <= MAX_SCAN_INTERVAL
            ):
                errors[CONF_SCAN_INTERVAL] = (
                    "invalid_scan_interval"
                )

            if not (
                MIN_TIMEOUT
                <= values[CONF_TIMEOUT]
                <= MAX_TIMEOUT
            ):
                errors[CONF_TIMEOUT] = "invalid_timeout"

            if not (
                MIN_MESSAGE_SPACING
                <= values[CONF_MESSAGE_SPACING]
                <= MAX_MESSAGE_SPACING
            ):
                errors[CONF_MESSAGE_SPACING] = (
                    "invalid_message_spacing"
                )

            if not errors:
                return self.async_create_entry(
                    title="",
                    data=values,
                )

        schema = probatio.Schema({

            probatio.Required(
                CONF_SCAN_INTERVAL,
                default=values[CONF_SCAN_INTERVAL],
            ): int,

            probatio.Required(
                CONF_TIMEOUT,
                default=values[CONF_TIMEOUT],
            ): int,

            probatio.Required(
                CONF_MESSAGE_SPACING,
                default=values[CONF_MESSAGE_SPACING],
            ): int,

            **{
                probatio.Required(
                    key,
                    default=values[key],
                ): bool
                for key in INSTALLATION_OPTIONS
            },

            probatio.Required(
                CONF_SMART_GRID,
                default=values[CONF_SMART_GRID],
            ): bool,
        })

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
        )
