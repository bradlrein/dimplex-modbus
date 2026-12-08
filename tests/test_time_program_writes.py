"""Exercise schedule I/O sequencing with a simulated WPM, no hardware."""
import asyncio
from datetime import time
import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

BASE = Path(__file__).resolve().parents[1] / 'src/dimplex_modbus'
PKG = '_dimplex_schedule_write_tests'
pkg = types.ModuleType(PKG)
pkg.__path__ = [str(BASE)]
sys.modules[PKG] = pkg
backend = types.ModuleType('modbus_connection')
model = types.ModuleType('modbus_connection.model')
class Component:
    def __init__(self, unit):
        self.unit = unit
model.Component = Component
model.coil = model.integer = lambda *a, **k: None
with patch.dict(sys.modules, {'modbus_connection': backend, 'modbus_connection.model': model}):
    m = importlib.import_module(PKG + '.time_programs')
P, D = m.TimeProgram, m.DaySelection

class TimeProgramWriteTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.blocks = {p.value: [p.value, *([0]*8), *([1]*7), 2] for p in P}
        self.blocks[8] = [8,11,0,15,99,99,99,99,99,*([1]*7),60]
        self.selected = 1
        self.events = []
        self.lock = asyncio.Lock()
        async def firmware():
            self.assertTrue(self.lock.locked())
            self.events.append(('firmware',))
        async def single(addr, value):
            self.assertTrue(self.lock.locked())
            self.events.append(('single',addr,value))
            if addr == 272:
                self.selected = value
            else:
                self.blocks[self.selected][addr-272] = value
        async def multi(addr, values):
            self.assertTrue(self.lock.locked())
            self.events.append(('multi',addr,tuple(values)))
            self.blocks[self.selected][addr-272:addr-272+len(values)] = values
        self.device = types.SimpleNamespace(_lock=self.lock,
            _async_check_write_firmware=AsyncMock(side_effect=firmware),
            unit=types.SimpleNamespace(write_register=AsyncMock(side_effect=single),
                                       write_registers=AsyncMock(side_effect=multi)))
        self.api = m.TimePrograms(self.device)
        async def snapshot():
            self.assertTrue(self.lock.locked())
            self.events.append(('read', self.selected))
            for k,v in zip(m._FIELDS,self.blocks[self.selected]):
                setattr(self.api._registers,k,v)
        async def selector():
            self.api._selector.selected = self.selected
        async def activity():
            self.api._activity.active_1 = False
            self.api._activity.active_2 = False
        self.api._registers.async_update = AsyncMock(side_effect=snapshot)
        self.api._selector.async_update = AsyncMock(side_effect=selector)
        self.api._activity.async_update = AsyncMock(side_effect=activity)
        async def sleep(delay):
            self.assertTrue(self.lock.locked())
            self.events.append(('sleep',delay))
        self.delay = patch.object(m.asyncio, 'sleep', side_effect=sleep)
        self.delay.start()
        self.addCleanup(self.delay.stop)

    async def test_offset_independent_and_ordered(self):
        data = await self.api.async_set_offset(P.HC2_SETBACK, 4)
        self.assertEqual(data.offset_kelvin,4)
        self.assertEqual(self.blocks[1][-1],2)
        self.assertEqual(self.events,[('firmware',),('single',272,3),('sleep',1.0),('read',3),('single',288,4),('sleep',1.0),('read',3)])

    async def test_time_fc16(self):
        data = await self.api.async_set_time(P.HC1_SETBACK,'end_2',time(4,15))
        self.assertEqual(data.end_2,time(4,15))
        self.device.unit.write_registers.assert_awaited_once_with(279,[4,15])

    async def test_weekday_mapping(self):
        for day in range(7):
            data = await self.api.async_set_weekday(P.HC1_SETBACK,day,D.WINDOW_1)
            self.assertEqual(data.weekdays[day],D.WINDOW_1)
            self.assertEqual(self.blocks[1][9+(day+1)%7],2)

    async def test_invalid_inputs_no_io(self):
        for coro in (self.api.async_set_offset(P.HOT_WATER_LOCK,2),
                     self.api.async_set_offset(P.HC1_SETBACK,20),
                     self.api.async_set_offset(P.HC1_SETBACK,True),
                     self.api.async_set_time(P.THERMAL_DISINFECTION,'end_1',time(12)),
                     self.api.async_set_time(P.HC1_SETBACK,'start_1',time(12,0,1)),
                     self.api.async_set_weekday(P.THERMAL_DISINFECTION,0,D.WINDOW_1),
                     self.api.async_set_weekday(P.HC1_SETBACK,7,D.NO)):
            with self.assertRaises(ValueError):
                await coro
        self.assertEqual(self.events,[])

    async def test_disinfection_undocumented_register_preserved(self):
        data = await self.api.async_set_time(P.THERMAL_DISINFECTION,'start_1',time(12))
        self.assertEqual(data.raw_registers[3:9],(15,99,99,99,99,99))
        self.assertEqual(data.target_celsius,60)

    async def test_firmware_rejected(self):
        self.device._async_check_write_firmware.side_effect = RuntimeError('Unsupported firmware')
        with self.assertRaisesRegex(RuntimeError,'Unsupported firmware'):
            await self.api.async_set_offset(P.HC1_SETBACK,3)
        self.device.unit.write_register.assert_not_awaited()

    async def test_selector_mismatch_blocks_edit(self):
        async def wrong():
            self.api._selector.selected = 2
        self.api._selector.async_update.side_effect = wrong
        with self.assertRaisesRegex(RuntimeError,'selector changed'):
            await self.api.async_set_offset(P.HC1_SETBACK,3)
        self.device.unit.write_register.assert_awaited_once_with(272,1)

    async def test_readback_mismatch_no_retry(self):
        async def ignored(addr,value):
            if addr == 272:
                self.selected = value
        self.device.unit.write_register.side_effect = ignored
        with self.assertRaisesRegex(RuntimeError,'verification failed'):
            await self.api.async_set_offset(P.HC1_SETBACK,3)
        self.assertEqual(self.device.unit.write_register.await_count,2)

    async def test_stale_snapshot_blocks_edit(self):
        with self.assertRaisesRegex(RuntimeError,'changed since'):
            await self.api.async_set_offset(P.HC1_SETBACK,3,expected_raw=(1,))
        self.device.unit.write_register.assert_awaited_once_with(272,1)

    async def test_noop_does_not_write_setting(self):
        await self.api.async_set_offset(P.HC1_SETBACK,2)
        self.device.unit.write_register.assert_awaited_once_with(272,1)

    async def test_shared_lock_serializes_programs(self):
        a,b = await asyncio.gather(self.api.async_set_offset(P.HC1_SETBACK,3),self.api.async_set_offset(P.HC2_SETBACK,4))
        self.assertEqual((a.offset_kelvin,b.offset_kelvin),(3,4))
        self.assertEqual([e for e in self.events if e[0]=='single'],[('single',272,1),('single',288,3),('single',272,3),('single',288,4)])

    async def test_disinfection_full_range(self):
        for value in (85, 60):
            snapshot = await self.api.async_set_disinfection_target(P.THERMAL_DISINFECTION, value)
            self.assertEqual(snapshot.target_celsius, value)
            self.assertEqual(snapshot.raw_registers[3:9], (15,99,99,99,99,99))
        self.assertEqual(self.blocks[1][-1], 2)

    async def test_disinfection_invalid_values_no_io(self):
        for value in (59, 86, True, 60.5):
            with self.assertRaises(ValueError):
                await self.api.async_set_disinfection_target(P.THERMAL_DISINFECTION, value)
        with self.assertRaises(ValueError):
            await self.api.async_set_disinfection_target(P.HC1_SETBACK, 65)
        self.assertEqual(self.events, [])
