
from math import isfinite

from homeassistant.components.number import (
    NumberEntity,
    NumberMode,
)

from homeassistant.exceptions import ServiceValidationError

from .api.converters import hot_water_bounds
from .entity import DimplexEntity
from .features import entity_enabled
from .time_program_entities import schedule_numbers


PARALLEL_UPDATES = 1


# key, min, max, unit, enabled
NUMBERS = (
    (
        "setting_hot_water_target",
        10, 85, "°C", True,
    ),
    (
        "setting_hot_water_hysteresis",
        2, 15, "K", True,
    ),
    (
        "party_hours",
        0, 72, "h", True,
    ),
    (
        "vacation_days",
        0, 150, "d", True,
    ),
    (
        "hc1_parallel_shift",
        -19, 19, None, False,
    ),
    (
        "hc2_parallel_shift",
        -19, 19, None, False,
    ),
)


async def async_setup_entry(
    hass,
    entry,
    async_add_entities,
):

    coordinator = entry.runtime_data

    entities = [
        DimplexNumber(coordinator, entry, *definition)
        for definition in NUMBERS
        if entity_enabled(entry, definition[0])
    ]
    entities.extend(schedule_numbers(entry))
    async_add_entities(entities)


class DimplexNumber(DimplexEntity, NumberEntity):

    _attr_mode = NumberMode.BOX
    _attr_native_step = 1

    def __init__(
        self,
        coordinator,
        entry,
        key,
        minimum,
        maximum,
        unit,
        enabled,
    ):

        super().__init__(coordinator, entry, key)

        self._attr_translation_key = key
        self._minimum = minimum
        self._maximum = maximum

        self._attr_native_unit_of_measurement = unit
        self._attr_entity_registry_enabled_default = enabled

    @property
    def native_value(self):

        return self.coordinator.data[self._key]

    @property
    def available(self):

        return (
            super().available
            and self.native_value is not None
            and (self._key != "setting_hot_water_target" or self._hot_water_bounds is not None)
        )

    @property
    def _hot_water_bounds(self):
        data = self.coordinator.data
        return hot_water_bounds(data["hot_water_min"], data["hot_water_max"])

    @property
    def native_min_value(self):

        if self._key == "setting_hot_water_target":
            bounds = self._hot_water_bounds
            if bounds is not None:
                return bounds[0]

        return self._minimum

    @property
    def native_max_value(self):

        if self._key == "setting_hot_water_target":
            bounds = self._hot_water_bounds
            if bounds is not None:
                return bounds[1]

        return self._maximum

    async def async_set_native_value(
        self,
        value: float,
    ) -> None:

        if not self.available:
            raise ServiceValidationError(
                "Setting is unavailable"
            )

        if not isfinite(value) or value != int(value):
            raise ServiceValidationError(
                "An integer value is required"
            )

        value = int(value)

        if not (
            self.native_min_value
            <= value
            <= self.native_max_value
        ):
            raise ServiceValidationError(
                "Value outside allowed range"
            )

        wp = self.coordinator.device

        if self._key == "hc1_parallel_shift":

            await self.coordinator.async_write(
                wp.async_set_heating_shift,
                1,
                value,
            )

        elif self._key == "hc2_parallel_shift":

            await self.coordinator.async_write(
                wp.async_set_heating_shift,
                2,
                value,
            )

        else:

            name = self._key.removeprefix("setting_")

            await self.coordinator.async_write(
                wp.async_set_setting,
                name,
                value,
            )
