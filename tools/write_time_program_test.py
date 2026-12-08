#!/usr/bin/env python3
"""Explicit L23.2 hardware test; other Modbus clients must be disabled."""
import argparse
import asyncio
from datetime import time

from dimplex_modbus.device import DimplexDevice
from dimplex_modbus.time_program_models import DaySelection, TimeProgram
from dimplex_modbus.time_programs import TimePrograms, TimeProgramSelector

BASELINE = (1, *([0] * 8), *([1] * 7), 2)
P = TimeProgram.HC1_SETBACK


async def main(args):
    device = DimplexDevice(host=args.host, port=args.port, device_id=args.unit)
    started = False
    try:
        await device.async_initialize()
        print(f"Firmware: {device.firmware_version}")
        if device.firmware_version != "L23.2":
            raise RuntimeError("Unsupported firmware")
        selector = TimeProgramSelector(device.unit)
        async with device._lock:
            await selector.async_update()
            if selector.selected != 1:
                raise RuntimeError("Select program 1 before testing")
        api = TimePrograms(device)
        data = await api.async_read(P)
        if data.raw_registers != BASELINE:
            raise RuntimeError(f"Unexpected initial settings, no edit performed: {data.raw_registers}")
        print("Baseline verified:", data.raw_registers)
        started = True
        # All days remain disabled during the time and offset tests.
        data = await api.async_set_offset(P, 3, expected_raw=data.raw_registers)
        print("Offset:", data.offset_kelvin, "K")
        data = await api.async_set_offset(P, 2, expected_raw=data.raw_registers)
        print("Offset restored:", data.offset_kelvin, "K")
        data = await api.async_set_time(P, "start_1", time(13, 15), expected_raw=data.raw_registers)
        data = await api.async_set_time(P, "end_1", time(14, 45), expected_raw=data.raw_registers)
        print("Window 1:", data.start_1, "-", data.end_1)
        # Optional weekday write: operator confirms WPM is outside Wednesday 13:15–14:45.
        if args.test_weekday:
            data = await api.async_set_weekday(P, 2, DaySelection.WINDOW_1, expected_raw=data.raw_registers)
            print("Wednesday:", data.weekdays[2].name)
            data = await api.async_set_weekday(P, 2, DaySelection.NO, expected_raw=data.raw_registers)
            print("Wednesday restored:", data.weekdays[2].name)
        else:
            print("Weekday edit skipped (optional)")
        data = await api.async_set_time(P, "start_1", time(0), expected_raw=data.raw_registers)
        data = await api.async_set_time(P, "end_1", time(0), expected_raw=data.raw_registers)
        data = await api.async_read(P)
        if data.raw_registers != BASELINE:
            raise RuntimeError(f"Baseline verification failed: {data.raw_registers}")
        started = False
        print("Original settings verified:", data.raw_registers)
        print("PASS")
    finally:
        if started:
            print("TEST INTERRUPTED: settings may have changed. No blind rollback attempted.")
            print("Keep HA disabled, select program 1, read registers 272–288 and restore the known baseline manually.")
            print("Expected baseline:", BASELINE)
        await device.async_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host")
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--unit", type=int, default=1)
    parser.add_argument("--exclusive", action="store_true", required=True, help="All other Modbus clients disabled")
    parser.add_argument("--confirm-write", action="store_true", required=True, help="Authorize temporary edits to the exact known disabled HC1 schedule")
    parser.add_argument("--test-weekday", action="store_true", help="Also temporarily enable Wednesday window 1; confirm WPM clock is outside Wednesday 13:15–14:45")
    asyncio.run(main(parser.parse_args()))
