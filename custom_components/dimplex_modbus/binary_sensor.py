
from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
    BinarySensorDeviceClass,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .features import entity_enabled
from .time_program_entities import schedule_binary_sensors

# --------------------------------------------------
# Binary sensor description helper
# --------------------------------------------------

def running(key, icon):

    return BinarySensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=BinarySensorDeviceClass.RUNNING,
        icon=icon,
    )


# --------------------------------------------------
# Digital outputs
# --------------------------------------------------

OUTPUTS = (

    running(
        "compressor", "mdi:engine"
    ),
    running(
        "fan", "mdi:fan"
    ),
    running(
        "auxiliary_heater", "mdi:heating-coil"
    ),
    running(
        "hot_water_pump", "mdi:pump"
    ),
    running(
        "additional_pump", "mdi:pump"
    ),
    running(
        "flange_heater", "mdi:heating-coil"
    ),
    running(
        "heating_pump", "mdi:pump"
    ),

    BinarySensorEntityDescription(
        key="mixer_open",
        translation_key='mixer_open',
        icon="mdi:valve-open",
    ),

    BinarySensorEntityDescription(
        key="mixer_close",
        translation_key='mixer_close',
        icon="mdi:valve-closed",
    ),

    BinarySensorEntityDescription(
        key="collective_fault",
        translation_key='collective_fault',
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
)


# --------------------------------------------------
# Digital inputs
# --------------------------------------------------

INPUTS = (

    BinarySensorEntityDescription(
        key="utility_lock",
        translation_key='utility_lock',
        icon="mdi:transmission-tower-off",
    ),

    BinarySensorEntityDescription(
        key="external_lock",
        translation_key='external_lock',
        icon="mdi:lock",
    ),
)


SMART_GRID_INPUTS = (

    BinarySensorEntityDescription(
        key="input_1",
        translation_key='smart_grid_input_1',
        icon="mdi:flash",
    ),

    BinarySensorEntityDescription(
        key="input_2",
        translation_key='smart_grid_input_2',
        icon="mdi:flash",
    ),
)


THERMOSTAT_INPUTS = (

    BinarySensorEntityDescription(
        key="input_1",
        translation_key='hot_water_thermostat',
        icon="mdi:thermostat",
    ),

    BinarySensorEntityDescription(
        key="input_2",
        translation_key='pool_thermostat',
        icon="mdi:pool",
    ),
)


# --------------------------------------------------
# Platform setup
# --------------------------------------------------

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
):

    coordinator = entry.runtime_data

    descriptions = OUTPUTS + INPUTS

    if coordinator.device.smart_grid_enabled:
        descriptions += SMART_GRID_INPUTS
    else:
        descriptions += THERMOSTAT_INPUTS

    async_add_entities(
        DimplexBinarySensor(coordinator, entry, description)
        for description in descriptions
        if entity_enabled(entry, description.key)
    )
    async_add_entities(schedule_binary_sensors(entry))


# --------------------------------------------------
# Binary sensor entity
# --------------------------------------------------

class DimplexBinarySensor(
    CoordinatorEntity,
    BinarySensorEntity,
):

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, description):

        super().__init__(coordinator)

        self.entity_description = description

        self._attr_unique_id = (
            f"{entry.entry_id}_{description.key}"
        )

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Dimplex",
            translation_key="heat_pump",
            name="Dimplex heat pump",
            model="WPM",
            sw_version=coordinator.device.firmware_version,
        )

    @property
    def is_on(self):

        return self.coordinator.data[
            self.entity_description.key
        ]
