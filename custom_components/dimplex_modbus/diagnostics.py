"""Downloadable, deliberately limited integration diagnostics."""
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry

from .const import (
    DEFAULT_PORT, DEFAULT_DEVICE_ID, DEFAULT_SCAN_INTERVAL, DEFAULT_TIMEOUT,
    DEFAULT_MESSAGE_SPACING, INSTALLATION_OPTIONS, CONF_SMART_GRID,
    CONF_SCAN_INTERVAL, CONF_TIMEOUT, CONF_MESSAGE_SPACING, CONF_DEVICE_ID,
)


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry):
    coordinator = entry.runtime_data
    stats = coordinator.communication.snapshot()
    if stats["poll_last_success"] is not None:
        stats["poll_last_success"] = stats["poll_last_success"].isoformat()
    defaults = {
        "port": DEFAULT_PORT,
        CONF_DEVICE_ID: DEFAULT_DEVICE_ID,
        CONF_SMART_GRID: False,
        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
        CONF_TIMEOUT: DEFAULT_TIMEOUT,
        CONF_MESSAGE_SPACING: DEFAULT_MESSAGE_SPACING,
        **INSTALLATION_OPTIONS,
    }
    # Allowlist only known numerical/boolean settings. No host, IDs, title,
    # serial number, entity names, full exception text, or energy/usage data.
    settings = {}
    for key, default in defaults.items():
        value = entry.options.get(key, entry.data.get(key, default))
        if type(value) in (int, float, bool):
            settings[key] = value
    data = coordinator.data or {}
    return {
        "integration_version": "1.0.1",
        "firmware_version": coordinator.device.firmware_version,
        "settings": settings,
        "communication": stats,
        "last_reading_available": coordinator.last_update_success,
        "last_read_codes": {key: data.get(key) for key in (
            "status_code", "lock_code", "fault_code", "sensor_fault_code",
            "operating_mode_code",
        )},
    }
