"""Separate polling for native schedules on the existing device connection."""
import asyncio
from datetime import timedelta
import logging

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from modbus_connection import ModbusError

from .api.time_programs import TimePrograms
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
_ERRORS = (ModbusError, OSError, TimeoutError, RuntimeError, ValueError)


class TimeProgramCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, device, programs):
        super().__init__(hass, _LOGGER, config_entry=entry,
                         name=f"{DOMAIN} time programs", update_interval=timedelta(seconds=60))
        self.device = device
        self.programs = tuple(programs)
        self.api = TimePrograms(device)
        self._operations = asyncio.Lock()
        self._stopping = False

    async def _async_update_data(self):
        async with self._operations:
            result = {}
            for program in self.programs:
                if self._stopping:
                    raise UpdateFailed("Time program coordinator stopping")
                try:
                    result[program] = await self.api.async_read(program)
                except _ERRORS as error:
                    # No stale value is presented as current. A failed schedule
                    # must not invalidate unrelated operating entities.
                    result[program] = None
                    _LOGGER.debug("Schedule %s read failed: %s", program.name, type(error).__name__)
            if not any(value is not None for value in result.values()):
                raise UpdateFailed("Unable to read native time programs")
            return result

    async def async_edit(self, program, method, *args):
        # Serialize cache updates as well as the device-level Modbus transactions.
        async with self._operations:
            if self._stopping or not self.last_update_success or program not in self.programs:
                raise HomeAssistantError("Time program unavailable")
            current = (self.data or {}).get(program)
            if current is None:
                raise HomeAssistantError("Time program unavailable")
            try:
                updated = await method(program, *args, expected_raw=current.raw_registers)
            except asyncio.CancelledError:
                self.async_set_updated_data({**(self.data or {}), program: None})
                raise
            except _ERRORS as error:
                # Never retry a write or roll back automatically. Block subsequent
                # edits of this program until the next successful periodic read.
                self.async_set_updated_data({**(self.data or {}), program: None})
                if isinstance(error, ValueError):
                    raise ServiceValidationError(str(error)) from error
                raise HomeAssistantError("Time program edit failed; refresh before retrying") from error
            self.async_set_updated_data({**self.data, program: updated})

    async def async_shutdown(self):
        self._stopping = True
        await super().async_shutdown()
        # Wait for an in-flight transaction before closing the shared device.
        async with self._operations:
            pass
