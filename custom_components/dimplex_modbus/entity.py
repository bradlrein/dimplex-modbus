
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class DimplexEntity(CoordinatorEntity):

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key):

        super().__init__(coordinator)

        self._key = key

        self._attr_unique_id = (
            f"{entry.entry_id}_{key}"
        )

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Dimplex",
            translation_key="heat_pump",
            name="Dimplex heat pump",
            model="WPM",
            sw_version=coordinator.device.firmware_version,
        )
