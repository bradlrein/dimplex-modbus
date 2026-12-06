
from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorDeviceClass,
    SensorStateClass,
)

from homeassistant.config_entries import ConfigEntry

from homeassistant.const import (
    UnitOfTemperature,
    UnitOfEnergy,
    UnitOfTime,
    EntityCategory,
)

from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .features import entity_enabled
from .state_keys import ENUM_OPTIONS, state_value, raw_code_attributes

# --------------------------------------------------
# Sensor description helpers
# --------------------------------------------------

def temperature(key, measurement=True, enabled=True):
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=(
            SensorStateClass.MEASUREMENT
            if measurement else None
        ),
        suggested_display_precision=1,
        entity_registry_enabled_default=enabled,
    )


def operating_hours(key):
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
        icon="mdi:timer-outline",
    )


def energy(key, enabled=True):
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
        entity_registry_enabled_default=enabled,
    )


def status(key, icon="mdi:information-outline"):
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        icon=icon,
    )


def diagnostic(key):
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:code-tags",
    )


# --------------------------------------------------
# Sensor definitions
# --------------------------------------------------

SENSORS = (

    # Temperatures
    temperature("outdoor"),
    temperature("supply_flow"),
    temperature("return_flow"),
    temperature("hot_water"),

    temperature(
        "source_inlet",
        enabled=False,
    ),
    temperature(
        "source_outlet",
        enabled=False,
    ),

    temperature(
        "heating_circuit_2",
    ),

    temperature(
        "return_target",
        measurement=False,
    ),
    temperature(
        "hc2_target",
        measurement=False,
    ),
    temperature(
        "hot_water_target",
        measurement=False,
    ),

    SensorEntityDescription(
        key="delta_temperature",
        translation_key='delta_temperature',
        native_unit_of_measurement="K",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        icon="mdi:thermometer-lines",
    ),

    # Operating hours
    operating_hours(
        "hours_compressor"
    ),
    operating_hours(
        "hours_fan"
    ),
    operating_hours(
        "hours_additional_pump"
    ),
    operating_hours(
        "hours_auxiliary_heater"
    ),
    operating_hours(
        "hours_hot_water_pump"
    ),
    operating_hours(
        "hours_flange_heater"
    ),

    # Heat energy
    energy("heating_energy"),
    energy("hot_water_energy"),
    energy(
        "pool_energy",
        enabled=False,
    ),
    energy("total_energy"),

    # Operating status
    status("operating_mode", "mdi:cog"),
    status("operating_state", "mdi:heat-pump"),
    status("lock", "mdi:lock-alert"),
    status("fault", "mdi:alert-circle-outline"),
    status("sensor_fault", "mdi:alert-outline"),

    # Diagnostic codes
    diagnostic("status_code"),
    diagnostic("lock_code"),
    diagnostic("fault_code"),
    diagnostic("sensor_fault_code"),

    # Heating circuit settings
    temperature(
        "hc1_curve_endpoint",
        measurement=False,
    ),
    temperature(
        "hc1_fixed_target",
        measurement=False,
        enabled=False,
    ),
    temperature(
        "hc2_curve_endpoint",
        measurement=False,
    ),
    temperature(
        "hc2_fixed_target",
        measurement=False,
        enabled=False,
    ),
    temperature(
        "hc2_max_temperature",
        measurement=False,
    ),

    SensorEntityDescription(
        key="hc2_mixer_runtime",
        translation_key='hc2_mixer_runtime',
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),

    diagnostic("selected_circuit"),

    # Hot water limits
    temperature(
        "hot_water_min",
        measurement=False,
    ),
    temperature(
        "hot_water_max",
        measurement=False,
    ),

    # Smart Grid
    status(
        "smart_grid_mode",
        "mdi:transmission-tower",
    ),
)


# --------------------------------------------------
# Platform setup
# --------------------------------------------------

from .communication_sensor import diagnostic_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
):

    coordinator = entry.runtime_data

    async_add_entities(
        DimplexSensor(coordinator, entry, description)
        for description in SENSORS
        if entity_enabled(entry, description.key)
    )

    async_add_entities(diagnostic_entities(entry.runtime_data, entry))

# --------------------------------------------------
# Sensor entity
# --------------------------------------------------

class DimplexSensor(CoordinatorEntity, SensorEntity):

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, description):

        super().__init__(coordinator)

        self.entity_description = description

        if description.key in ENUM_OPTIONS:
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ENUM_OPTIONS[description.key]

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
    def native_value(self):
        return state_value(self.entity_description.key, self.coordinator.data)

    @property
    def extra_state_attributes(self):
        return raw_code_attributes(self.entity_description.key, self.coordinator.data)

