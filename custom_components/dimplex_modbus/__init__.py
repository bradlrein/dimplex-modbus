
import asyncio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant

from .api import DimplexDevice
from .coordinator import DimplexCoordinator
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

    try:
        await coordinator.async_config_entry_first_refresh()

        entry.runtime_data = coordinator

        await hass.config_entries.async_forward_entry_setups(
            entry, PLATFORMS
        )

    except (Exception, asyncio.CancelledError):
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

        await coordinator.async_shutdown()
        await coordinator.device.async_close()

    return unloaded
