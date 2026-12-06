
import logging
from datetime import timedelta

from modbus_connection import ModbusError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.exceptions import (
    ConfigEntryError,
    HomeAssistantError,
    ServiceValidationError,
)
from .api import DimplexDevice
from .const import (
    DOMAIN,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


from .communication import CommunicationStatistics


class DimplexCoordinator(DataUpdateCoordinator):

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        device: DimplexDevice,
    ):

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(
                    CONF_SCAN_INTERVAL,
                    DEFAULT_SCAN_INTERVAL,
                )
            ),
        )

        self.device = device
        self.communication = CommunicationStatistics()

    async def _async_setup(self):
        """Read static device information."""

        try:
            await self.device.async_initialize()

        except (ModbusError, OSError, TimeoutError) as error:
            raise UpdateFailed(str(error)) from error

        if self.device.firmware_version != "L23.2":
            raise ConfigEntryError(
                f"Unsupported firmware: {self.device.firmware_version}"
            )

    async def _async_update_data(self):
        """Track polling and recycle failed links for the next update."""
        return await self.communication.poll(
            self._async_read_data,
            self.device.async_disconnect,
            (ModbusError, OSError, TimeoutError),
        )

    async def _async_read_data(self):
        """Read all operating data."""

        try:
            await self.device.async_update()

        except ModbusError as error:
            raise UpdateFailed(str(error)) from error

        wp = self.device
        t = wp.temperatures
        h = wp.hours
        s = wp.status
        o = wp.outputs
        i = wp.inputs
        hs = wp.heating

        hc2_available = hs.selected_circuit == 2

        return {
            # Temperatures
            "outdoor": t.outdoor,
            "supply_flow": t.supply_flow,
            "return_flow": t.return_flow,
            "hot_water": t.hot_water,
            "source_inlet": t.source_inlet,
            "source_outlet": t.source_outlet,
            "heating_circuit_2": t.heating_circuit_2,
            "return_target": t.return_target,
            "hc2_target": t.hc2_target,
            "hot_water_target": t.hot_water_target,
            "delta_temperature": wp.delta_temperature,

            # Operating hours
            "hours_compressor": h.compressor_1,
            "hours_fan": h.primary_pump,
            "hours_additional_pump": h.additional_pump,
            "hours_auxiliary_heater": h.auxiliary_heater,
            "hours_hot_water_pump": h.hot_water_pump,
            "hours_flange_heater": h.flange_heater,

            # Heat energy
            "heating_energy": wp.heating_energy,
            "hot_water_energy": wp.hot_water_energy,
            "pool_energy": wp.pool_energy,
            "total_energy": wp.total_energy,

            # Operating status
            "operating_mode": wp.operating_mode,
            "operating_state": wp.operating_state,
            "lock": wp.lock_text,
            "fault": wp.fault_text,
            "sensor_fault": wp.sensor_fault_text,

            # Diagnostic codes
            "status_code": s.status,
            "lock_code": s.lock,
            "fault_code": s.fault,
            "sensor_fault_code": s.sensor_fault,

            # Digital outputs
            "compressor": o.compressor_1,
            "fan": o.fan,
            "auxiliary_heater": o.auxiliary_heater,
            "hot_water_pump": o.hot_water_pump,
            "additional_pump": o.additional_pump,
            "flange_heater": o.flange_heater,
            "heating_pump": o.heating_pump,
            "mixer_open": o.mixer_open,
            "mixer_close": o.mixer_close,
            "collective_fault": o.collective_fault,

            # Digital inputs
            "input_1": i.hot_water_thermostat,
            "input_2": i.pool_thermostat,
            "utility_lock": i.utility_lock,
            "external_lock": i.external_lock,

            # Heating circuit settings
            "hc1_curve_endpoint": hs.hc1_curve_endpoint,
            "hc1_fixed_target": hs.hc1_fixed_target,
            "selected_circuit": hs.selected_circuit,

            "hc2_curve_endpoint": (
                hs.selected_curve_endpoint
                if hc2_available else None
            ),
            "hc2_fixed_target": (
                hs.selected_fixed_target
                if hc2_available else None
            ),
            "hc2_max_temperature": (
                hs.selected_max_temperature
                if hc2_available else None
            ),
            "hc2_mixer_runtime": (
                hs.selected_mixer_runtime
                if hc2_available else None
            ),

            # Hot water limits
            "hot_water_min": wp.settings.hot_water_min,
            "hot_water_max": wp.settings.hot_water_max,

            # Smart Grid
            "smart_grid_mode": (
                str(wp.smart_grid_mode)
                if wp.smart_grid_mode is not None
                else None
            ),

            # Writable settings
            "setting_hot_water_target": wp.settings.hot_water_target,
            "setting_hot_water_hysteresis": wp.settings.hot_water_hysteresis,
            "party_hours": wp.settings.party_hours,
            "vacation_days": wp.settings.vacation_days,

            "hc1_parallel_shift": wp.hc1_parallel_shift,
            "hc2_parallel_shift": wp.hc2_parallel_shift,

            "operating_mode_code": s.mode,
        }

    async def async_write(self, method, *args):
        """Execute a device command and refresh entities."""

        if not self.last_update_success:
            raise HomeAssistantError(
                "Heat pump is unavailable"
            )

        try:
            await method(*args)

        except ValueError as error:
            raise ServiceValidationError(str(error)) from error

        except (ModbusError, OSError, RuntimeError) as error:
            raise HomeAssistantError(
                f"Dimplex write failed: {error}"
            ) from error

        finally:
            await self.async_request_refresh()
