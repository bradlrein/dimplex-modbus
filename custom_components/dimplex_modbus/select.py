
from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import ServiceValidationError

from .api import OperatingMode, SmartGridMode
from .entity import DimplexEntity
from .time_program_entities import schedule_selects


PARALLEL_UPDATES = 1


OPERATING_OPTIONS = {
    mode.name.lower(): mode
    for mode in OperatingMode
}

SMART_GRID_OPTIONS = {
    "normal": SmartGridMode.NORMAL,
    "boost": SmartGridMode.BOOST,
    "reduced": SmartGridMode.REDUCED,
}


async def async_setup_entry(
    hass,
    entry,
    async_add_entities,
):

    coordinator = entry.runtime_data

    entities = [
        DimplexSelect(
            coordinator,
            entry,
            "operating_mode",
            OPERATING_OPTIONS,
        )
    ]

    if coordinator.device.smart_grid_enabled:

        entities.append(
            DimplexSelect(
                coordinator,
                entry,
                "smart_grid_mode",
                SMART_GRID_OPTIONS,
            )
        )

    entities.extend(schedule_selects(entry))
    async_add_entities(entities)


class DimplexSelect(DimplexEntity, SelectEntity):

    def __init__(
        self,
        coordinator,
        entry,
        key,
        options,
    ):

        super().__init__(coordinator, entry, key)

        self._options_map = options

        self._attr_translation_key = key
        self._attr_options = list(options)

        self._attr_icon = (
            "mdi:heat-pump"
            if key == "operating_mode"
            else "mdi:transmission-tower"
        )

    @property
    def current_option(self):

        data = self.coordinator.data

        if self._key == "operating_mode":

            raw = data["operating_mode_code"]

            try:
                return OperatingMode(raw).name.lower()

            except (ValueError, TypeError):
                return None

        value = data["smart_grid_mode"]

        if value in self._attr_options:
            return value

        return None

    async def async_select_option(
        self,
        option: str,
    ) -> None:

        if option not in self._options_map:
            raise ServiceValidationError(
                "Invalid option"
            )

        wp = self.coordinator.device
        mode = self._options_map[option]

        if self._key == "operating_mode":

            await self.coordinator.async_write(
                wp.async_set_operating_mode,
                mode,
            )

        else:

            await self.coordinator.async_write(
                wp.async_set_smart_grid_mode,
                mode,
            )
