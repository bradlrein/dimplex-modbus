"""Communication diagnostic sensors (no extra Modbus requests)."""
from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import callback

from .entity import DimplexEntity


def diagnostic(key, *, enabled=False, **kwargs):
    return SensorEntityDescription(
        key=key, translation_key=key,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=enabled,
        **kwargs,
    )


def duration(key):
    return diagnostic(key, native_unit_of_measurement="ms",
                      suggested_display_precision=1, icon="mdi:timer-outline")


DESCRIPTIONS = (
    diagnostic("communication_status", enabled=True,
               device_class=SensorDeviceClass.ENUM,
               options=["online", "offline"], icon="mdi:lan-connect"),
    diagnostic("firmware_version", enabled=True, icon="mdi:chip"),
    duration("poll_duration"),
    duration("poll_duration_average"),
    duration("poll_duration_min"),
    duration("poll_duration_max"),
    diagnostic("poll_successful", icon="mdi:counter"),
    diagnostic("poll_failed", icon="mdi:counter"),
    diagnostic("poll_success_rate", native_unit_of_measurement="%",
               suggested_display_precision=1),
    diagnostic("poll_consecutive_failures", icon="mdi:alert-circle-outline"),
    diagnostic("poll_last_success", device_class=SensorDeviceClass.TIMESTAMP),
    diagnostic("poll_last_error", icon="mdi:alert-outline"),
)


class DimplexDiagnosticSensor(DimplexEntity, SensorEntity):
    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def available(self):
        # Diagnostic statistics remain readable even when the device is offline.
        return True

    @property
    def native_value(self):
        if self._key == "firmware_version":
            return self.coordinator.device.firmware_version
        return self.coordinator.communication.snapshot()[self._key]

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.coordinator.communication.add_listener(
            self.async_write_ha_state
        ))

    @callback
    def _handle_coordinator_update(self):
        # The independent statistics listener also receives repeated failures.
        # Keep the coordinator subscription to maintain its polling lifecycle.
        pass


def diagnostic_entities(coordinator, entry):
    return [DimplexDiagnosticSensor(coordinator, entry, description)
            for description in DESCRIPTIONS]
