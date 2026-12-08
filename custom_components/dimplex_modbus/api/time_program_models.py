"""Immutable snapshots of WPM L23.2 native time programs."""
from dataclasses import dataclass
from datetime import time
from enum import IntEnum


DISINFECTION_TEMP_MIN = 60
DISINFECTION_TEMP_MAX = 85


class TimeProgram(IntEnum):
    HC1_SETBACK = 1
    HC1_BOOST = 2
    HC2_SETBACK = 3
    HC2_BOOST = 4
    HOT_WATER_LOCK = 7
    THERMAL_DISINFECTION = 8
    CIRCULATION = 12


class DaySelection(IntEnum):
    YES = 0
    NO = 1
    WINDOW_1 = 2
    WINDOW_2 = 3


def _time(hour: int, minute: int) -> time | None:
    if type(hour) is int and type(minute) is int and 0 <= hour <= 23 and 0 <= minute <= 59:
        return time(hour, minute)
    return None


@dataclass(frozen=True, slots=True)
class TimeProgramSnapshot:
    program: TimeProgram
    start_1: time | None
    end_1: time | None
    start_2: time | None
    end_2: time | None
    # Monday through Sunday (unlike the WPM's Sunday-first register order).
    weekdays: tuple[DaySelection | None, ...]
    offset_kelvin: int | None
    target_celsius: int | None
    active_1: bool | None
    active_2: bool | None
    raw_registers: tuple[int, ...]


def decode_time_program(program: TimeProgram, registers: tuple[int, ...],
                        active_1: bool | None = None,
                        active_2: bool | None = None) -> TimeProgramSnapshot:
    """Decode the contiguous holding register block 272–288."""
    program = TimeProgram(program)
    raw = tuple(registers)
    if len(raw) != 17 or any(type(x) is not int or not 0 <= x <= 65535 for x in raw):
        raise ValueError("Expected 17 unsigned registers")
    if raw[0] != program.value:
        raise RuntimeError("Time program selector mismatch")
    disinfection = program == TimeProgram.THERMAL_DISINFECTION
    valid_days = (0, 1) if disinfection else (0, 1, 2, 3)
    days = (*raw[10:16], raw[9])
    heating = program.value in (1, 2, 3, 4)
    return TimeProgramSnapshot(
        program=program,
        start_1=_time(raw[1], raw[2]),
        end_1=None if disinfection else _time(raw[3], raw[4]),
        start_2=None if disinfection else _time(raw[5], raw[6]),
        end_2=None if disinfection else _time(raw[7], raw[8]),
        weekdays=tuple(DaySelection(x) if x in valid_days else None for x in days),
        offset_kelvin=raw[16] if heating and 0 <= raw[16] <= 19 else None,
        target_celsius=raw[16] if disinfection and DISINFECTION_TEMP_MIN <= raw[16] <= DISINFECTION_TEMP_MAX else None,
        active_1=active_1 if type(active_1) is bool else None,
        active_2=active_2 if not disinfection and type(active_2) is bool else None,
        raw_registers=raw,
    )
