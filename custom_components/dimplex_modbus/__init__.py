
import asyncio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant

from .api import DimplexDevice
from .coordinator import DimplexCoordinator
from .time_program_coordinator import TimeProgramCoordinator
from .time_program_features import enabled_programs
from .const import (
    CONF_DEVICE_ID,
    CONF_SMART_GRID,
    CONF_TIMEOUT,
    CONF_MESSAGE_SPACING,
    DEFAULT_TIMEOUT,
    DEFAULT_MESSAGE_SPACING,
)


PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.TIME,
]

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> bool:

    device = DimplexDevice(
        host=entry.data[CONF_HOST],
        port=entry.data[CONF_PORT],
        device_id=entry.data[CONF_DEVICE_ID],

        smart_grid_enabled=entry.options.get(
            CONF_SMART_GRID,
            entry.data.get(CONF_SMART_GRID, False),
        ),

        timeout=entry.options.get(
            CONF_TIMEOUT,
            DEFAULT_TIMEOUT,
        ),

        message_spacing=entry.options.get(
            CONF_MESSAGE_SPACING,
            DEFAULT_MESSAGE_SPACING,
        ) / 1000.0,
    )

    coordinator = DimplexCoordinator(
        hass, entry, device
    )

    coordinator.time_programs = None
    try:
        await coordinator.async_config_entry_first_refresh()

        programs = enabled_programs(entry)
        if programs:
            coordinator.time_programs = TimeProgramCoordinator(hass, entry, device, programs)
            # Schedule failures must not prevent ordinary operating entities loading.
            await coordinator.time_programs.async_refresh()

        entry.runtime_data = coordinator

        await hass.config_entries.async_forward_entry_setups(
            entry, PLATFORMS
        )

    except (Exception, asyncio.CancelledError):
        if coordinator.time_programs is not None:
            await coordinator.time_programs.async_shutdown()
        await coordinator.async_shutdown()
        await device.async_close()
        raise

    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> bool:

    unloaded = await hass.config_entries.async_unload_platforms(
        entry, PLATFORMS
    )

    if unloaded:
        coordinator = entry.runtime_data

        if coordinator.time_programs is not None:
            await coordinator.time_programs.async_shutdown()
        await coordinator.async_shutdown()
        await coordinator.device.async_close()

    return unloaded
