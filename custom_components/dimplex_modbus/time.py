"""Time platform for native WPM schedules."""
from .time_program_entities import schedule_times

PARALLEL_UPDATES = 1


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(schedule_times(entry))
