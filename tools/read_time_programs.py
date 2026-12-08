#!/usr/bin/env python3
"""Explicit hardware test. Disable all other WPM Modbus clients first."""
import argparse
import asyncio
from time import perf_counter

from dimplex_modbus.device import DimplexDevice
from dimplex_modbus.time_program_models import TimeProgram
from dimplex_modbus.time_programs import TimePrograms, TimeProgramSelector


async def main(args):
    device = DimplexDevice(host=args.host, port=args.port, device_id=args.unit)
    try:
        await device.async_initialize()
        print(f"Firmware: {device.firmware_version}")
        if device.firmware_version != "L23.2":
            raise RuntimeError("Unsupported firmware")
        selector = TimeProgramSelector(device.unit)
        async with device._lock:
            await selector.async_update()
            original = selector.selected
        if original not in {p.value for p in TimeProgram}:
            raise RuntimeError(f"Initial selector {original} is not validated for restoration. Select program 1 first.")
        schedules = TimePrograms(device)
        try:
            for program in TimeProgram:
                started = perf_counter()
                data = await schedules.async_read(program)
                print(f"\n{program.value}: {program.name} ({perf_counter()-started:.3f}s)")
                print(f"  Window 1: {data.start_1} - {data.end_1}")
                print(f"  Window 2: {data.start_2} - {data.end_2}")
                print("  Mon–Sun:", " ".join(d.name if d is not None else "UNKNOWN" for d in data.weekdays))
                print(f"  Offset: {data.offset_kelvin} K; Target: {data.target_celsius} °C")
                print(f"  Activity: {data.active_1}, {data.active_2}")
                print(f"  Raw: {data.raw_registers}")
        finally:
            async with device._lock:
                await device._async_check_write_firmware()
                await device.unit.write_register(272, original)
                await asyncio.sleep(1.0)
                await selector.async_update()
                if selector.selected != original:
                    raise RuntimeError("Selector restore failed")
                print(f"\nRestored selector: {selector.selected}")
    finally:
        await device.async_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host")
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--unit", type=int, default=1)
    parser.add_argument("--exclusive", action="store_true", required=True, help="Confirm all other Modbus clients are disabled")
    asyncio.run(main(parser.parse_args()))
