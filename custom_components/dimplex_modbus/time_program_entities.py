"""Native controls and activity sensors for the WPM's schedules."""
from datetime import time
from math import isfinite

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.select import SelectEntity
from homeassistant.components.time import TimeEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ServiceValidationError

from .api.time_program_models import (
    DISINFECTION_TEMP_MIN, DISINFECTION_TEMP_MAX, DaySelection, TimeProgram,
)
from .entity import DimplexEntity


class ScheduleEntity(DimplexEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, entry, program, field):
        key = f"time_program_{program.name.lower()}_{field}"
        super().__init__(coordinator, entry, key)
        self._attr_translation_key = key
        self.program = program
        self.field = field

    @property
    def snapshot(self):
        return (self.coordinator.data or {}).get(self.program)

    @property
    def available(self):
        return super().available and self.snapshot is not None and self.value is not None

    @property
    def value(self):
        return getattr(self.snapshot, self.field, None)


class ScheduleTime(ScheduleEntity, TimeEntity):
    @property
    def native_value(self):
        return self.value

    async def async_set_value(self, value: time):
        # WPM stores minutes only; reject sub-minute input, do not round silently.
        if value.second or value.microsecond or value.tzinfo is not None:
            raise ServiceValidationError("Use a local time with seconds set to 00")
        await self.coordinator.async_edit(self.program, self.coordinator.api.async_set_time,
                                          self.field, value)


class ScheduleDay(ScheduleEntity, SelectEntity):
    def __init__(self, coordinator, entry, program, weekday):
        super().__init__(coordinator, entry, program, f"day_{weekday}")
        self.weekday = weekday
        choices = (DaySelection.YES, DaySelection.NO) if program == TimeProgram.THERMAL_DISINFECTION else tuple(DaySelection)
        self._choices = {value.name.lower(): value for value in choices}
        self._attr_options = list(self._choices)

    @property
    def value(self):
        return self.snapshot.weekdays[self.weekday] if self.snapshot is not None else None

    @property
    def current_option(self):
        return self.value.name.lower() if self.value is not None else None

    async def async_select_option(self, option):
        if option not in self._choices:
            raise ServiceValidationError("Invalid weekday option")
        await self.coordinator.async_edit(self.program, self.coordinator.api.async_set_weekday,
                                          self.weekday, self._choices[option])


class ScheduleNumber(ScheduleEntity, NumberEntity):
    _attr_mode = NumberMode.BOX
    _attr_native_step = 1

    def __init__(self, coordinator, entry, program, field):
        super().__init__(coordinator, entry, program, field)
        target = field == "target_celsius"
        self._attr_native_min_value = DISINFECTION_TEMP_MIN if target else 0
        self._attr_native_max_value = DISINFECTION_TEMP_MAX if target else 19
        self._attr_native_unit_of_measurement = "°C" if target else "K"

    @property
    def native_value(self):
        return self.value

    async def async_set_native_value(self, value):
        if (isinstance(value, bool) or not isfinite(value) or int(value) != value
                or not self.native_min_value <= value <= self.native_max_value):
            raise ServiceValidationError("Invalid integer setting")
        method = (self.coordinator.api.async_set_disinfection_target if self.field == "target_celsius"
                  else self.coordinator.api.async_set_offset)
        await self.coordinator.async_edit(self.program, method, int(value))


def schedule_times(entry):
    coordinator = entry.runtime_data.time_programs
    if coordinator is None:
        return []
    return [ScheduleTime(coordinator, entry, program, field)
            for program in coordinator.programs
            for field in (("start_1",) if program == TimeProgram.THERMAL_DISINFECTION
                          else ("start_1", "end_1", "start_2", "end_2"))]


def schedule_selects(entry):
    coordinator = entry.runtime_data.time_programs
    if coordinator is None:
        return []
    return [ScheduleDay(coordinator, entry, program, weekday)
            for program in coordinator.programs for weekday in range(7)]


def schedule_numbers(entry):
    coordinator = entry.runtime_data.time_programs
    if coordinator is None:
        return []
    return [ScheduleNumber(coordinator, entry, program,
                           "target_celsius" if program == TimeProgram.THERMAL_DISINFECTION else "offset_kelvin")
            for program in coordinator.programs if program.value in (1, 2, 3, 4, 8)]


class ScheduleActivity(ScheduleEntity, BinarySensorEntity):
    """Report the controller's activity coil, not a locally calculated schedule."""

    _attr_entity_category = None
    _attr_icon = "mdi:clock-check-outline"

    @property
    def is_on(self) -> bool | None:
        return self.value


def schedule_binary_sensors(entry):
    coordinator = entry.runtime_data.time_programs
    if coordinator is None:
        return []
    return [ScheduleActivity(coordinator, entry, program, field)
            for program in coordinator.programs
            for field in (("active_1",) if program == TimeProgram.THERMAL_DISINFECTION
                          else ("active_1", "active_2"))]
