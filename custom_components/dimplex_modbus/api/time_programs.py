"""Read and edit native schedules under the device's shared lock."""
import asyncio
from datetime import time
from typing import TYPE_CHECKING

from modbus_connection.model import Component, coil, integer

from .time_program_models import (
    DISINFECTION_TEMP_MIN, DISINFECTION_TEMP_MAX,
    DaySelection, TimeProgram, TimeProgramSnapshot, decode_time_program,
)

if TYPE_CHECKING:
    from .device import DimplexDevice

TIME_PROGRAM_READ_DELAY = 0.5
TIME_PROGRAM_WRITE_DELAY = 1.0
TIME_PROGRAM_VERIFY_DELAY = 1.0


class TimeProgramRegisters(Component):
    register_space = "holding"
    max_gap = 16
    selected = integer(272, signed=False)
    start_hour_1 = integer(273, signed=False)
    start_minute_1 = integer(274, signed=False)
    end_hour_1 = integer(275, signed=False)
    end_minute_1 = integer(276, signed=False)
    start_hour_2 = integer(277, signed=False)
    start_minute_2 = integer(278, signed=False)
    end_hour_2 = integer(279, signed=False)
    end_minute_2 = integer(280, signed=False)
    sunday = integer(281, signed=False)
    monday = integer(282, signed=False)
    tuesday = integer(283, signed=False)
    wednesday = integer(284, signed=False)
    thursday = integer(285, signed=False)
    friday = integer(286, signed=False)
    saturday = integer(287, signed=False)
    value = integer(288, signed=False)


class TimeProgramSelector(Component):
    register_space = "holding"
    selected = integer(272, signed=False)


class TimeProgramActivity(Component):
    active_1 = coil(125)
    active_2 = coil(126)


_FIELDS = (
    "selected", "start_hour_1", "start_minute_1", "end_hour_1", "end_minute_1",
    "start_hour_2", "start_minute_2", "end_hour_2", "end_minute_2",
    "sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "value",
)


class TimePrograms:
    """A schedule read is a selector write plus a data read, not a settings write.

    Callers must ensure exclusive ownership of the WPM Modbus interface.
    The selector remains on the last program accessed. Reads never edit schedule data.
    A local lock cannot protect against other Modbus clients.
    """
    def __init__(self, device: "DimplexDevice") -> None:
        self._device = device
        self._registers = TimeProgramRegisters(device.unit)
        self._selector = TimeProgramSelector(device.unit)
        self._activity = TimeProgramActivity(device.unit)

    @staticmethod
    def _program(program: TimeProgram) -> TimeProgram:
        if isinstance(program, bool) or not isinstance(program, int):
            raise ValueError("Invalid time program")
        return TimeProgram(program)

    async def _async_select_locked(self, program: TimeProgram, delay: float) -> None:
        device = self._device
        await device._async_check_write_firmware()
        await device.unit.write_register(272, program.value)
        await asyncio.sleep(delay)

    async def _async_snapshot_locked(self, program: TimeProgram) -> TimeProgramSnapshot:
        await self._registers.async_update()
        raw = tuple(getattr(self._registers, name) for name in _FIELDS)
        if raw[0] != program.value:
            raise RuntimeError("Time program selector mismatch before coil read")
        await self._activity.async_update()
        await self._selector.async_update()
        if self._selector.selected != program.value:
            raise RuntimeError("Time program selector changed during read")
        return decode_time_program(program, raw, self._activity.active_1, self._activity.active_2)

    async def async_read(self, program: TimeProgram) -> TimeProgramSnapshot:
        program = self._program(program)
        async with self._device._lock:
            await self._async_select_locked(program, TIME_PROGRAM_READ_DELAY)
            return await self._async_snapshot_locked(program)

    async def _async_write(self, program: TimeProgram, address: int,
                           values: tuple[int, ...], *,
                           expected_raw: tuple[int, ...] | None = None) -> TimeProgramSnapshot:
        """Private writer: called only by validated field-specific methods.

        On I/O failure or verification mismatch, never retry or roll back blindly.
        The caller must refresh the affected program before further writes.
        """
        device = self._device
        async with device._lock:
            await self._async_select_locked(program, TIME_PROGRAM_WRITE_DELAY)
            before = await self._async_snapshot_locked(program)
            if expected_raw is not None and before.raw_registers != expected_raw:
                raise RuntimeError("Time program changed since previous read; no settings written")
            start = address - 272
            end = start + len(values)
            if before.raw_registers[start:end] == values:
                return before
            expected = before.raw_registers[:start] + values + before.raw_registers[end:]
            # Snapshot includes a final selector read. Do not select again here.
            if len(values) == 1:
                await device.unit.write_register(address, values[0])
            else:
                await device.unit.write_registers(address, list(values))
            await asyncio.sleep(TIME_PROGRAM_VERIFY_DELAY)
            after = await self._async_snapshot_locked(program)
            if after.raw_registers != expected:
                raise RuntimeError("Time program write verification failed; refresh before retrying")
            return after

    async def async_set_time(self, program: TimeProgram, field: str, value: time, *,
                             expected_raw: tuple[int, ...] | None = None) -> TimeProgramSnapshot:
        """Set one hour/minute pair atomically with FC16, at minute precision."""
        program = self._program(program)
        addresses = {"start_1": 273, "end_1": 275, "start_2": 277, "end_2": 279}
        if field not in addresses or (program == TimeProgram.THERMAL_DISINFECTION and field != "start_1"):
            raise ValueError("Unsupported time field for program")
        if not isinstance(value, time) or value.second or value.microsecond or value.tzinfo is not None:
            raise ValueError("Expected a local time with minute precision")
        return await self._async_write(program, addresses[field], (value.hour, value.minute),
                                       expected_raw=expected_raw)

    async def async_set_weekday(self, program: TimeProgram, weekday: int, value: DaySelection, *,
                                expected_raw: tuple[int, ...] | None = None) -> TimeProgramSnapshot:
        """Set Monday=0 through Sunday=6; firmware stores Sunday first."""
        program = self._program(program)
        if type(weekday) is not int or not 0 <= weekday <= 6:
            raise ValueError("Invalid weekday")
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Invalid weekday selection")
        value = DaySelection(value)
        if program == TimeProgram.THERMAL_DISINFECTION and value not in (DaySelection.YES, DaySelection.NO):
            raise ValueError("Disinfection allows only YES or NO")
        return await self._async_write(program, 281 + (weekday + 1) % 7, (value.value,),
                                       expected_raw=expected_raw)

    async def async_set_offset(self, program: TimeProgram, value: int, *,
                               expected_raw: tuple[int, ...] | None = None) -> TimeProgramSnapshot:
        """Set the unsigned heating setback/boost magnitude, not the curve shift."""
        program = self._program(program)
        if program.value not in (1, 2, 3, 4):
            raise ValueError("Program has no heating offset")
        if type(value) is not int or not 0 <= value <= 19:
            raise ValueError("Heating offset must be an integer from 0 to 19 K")
        return await self._async_write(program, 288, (value,), expected_raw=expected_raw)

    async def async_set_disinfection_target(self, program: TimeProgram, value: int, *,
                                            expected_raw: tuple[int, ...] | None = None) -> TimeProgramSnapshot:
        """Set only the thermal disinfection target (manufacturer range)."""
        program = self._program(program)
        if program != TimeProgram.THERMAL_DISINFECTION:
            raise ValueError("Program has no disinfection temperature")
        if type(value) is not int or not DISINFECTION_TEMP_MIN <= value <= DISINFECTION_TEMP_MAX:
            raise ValueError("Disinfection temperature must be an integer from 60 to 85 °C")
        return await self._async_write(program, 288, (value,), expected_raw=expected_raw)
