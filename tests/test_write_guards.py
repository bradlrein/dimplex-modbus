"""Exercise the real device write methods without loading a Modbus backend."""
import asyncio
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'src/dimplex_modbus'
PKG = '_dimplex_write_tests'
package = types.ModuleType(PKG)
package.__path__ = [str(BASE)]
sys.modules[PKG] = package
backend = types.ModuleType('modbus_connection')
backend.ModbusTcpParams = object
transport = types.ModuleType('modbus_connection.tmodbus')
transport.ModbusConnection = object
registers = types.ModuleType(PKG + '.registers')
for name in ('Temperatures', 'OperatingHours', 'OperatingStatus', 'Outputs',
             'Inputs', 'Firmware', 'HeatEnergy', 'Settings', 'HeatingSettings'):
    setattr(registers, name, object)
sys.modules[registers.__name__] = registers
spec = importlib.util.spec_from_file_location(PKG + '.device', BASE / 'device.py')
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
with patch.dict(sys.modules, {'modbus_connection': backend,
                             'modbus_connection.tmodbus': transport}):
    spec.loader.exec_module(module)
from importlib import import_module
converters = import_module(PKG + '.converters')


class ConverterTests(unittest.TestCase):
    def test_invalid_offset_is_unknown_but_write_encoder_remains_strict(self):
        for raw in (None, -1, 39, 65535, True, 19.0):
            self.assertIsNone(converters.decode_optional_parallel_shift(raw))
        for shift in range(-19, 20):
            self.assertEqual(converters.decode_optional_parallel_shift(
                converters.encode_parallel_shift(shift)), shift)
        with self.assertRaises(ValueError):
            converters.encode_parallel_shift(20)

    def test_hot_water_limits(self):
        self.assertEqual(converters.hot_water_bounds(10, 60), (10, 60))
        self.assertEqual(converters.hot_water_bounds(10, 90), (10, 85))
        for bounds in ((None, 60), (10, None), (70, 60), (85, 100), (-1, 60)):
            self.assertIsNone(converters.hot_water_bounds(*bounds))


class DeviceGuardTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.wp = module.DimplexDevice.__new__(module.DimplexDevice)
        self.wp._lock = asyncio.Lock()
        self.wp.smart_grid_enabled = True
        self.wp.firmware = types.SimpleNamespace(version=12, number=23, index=2,
                                                async_update=AsyncMock())
        self.wp.heating = types.SimpleNamespace(selected_circuit=3, hc1_shift_raw=65535,
                                               selected_shift_raw=17, async_update=AsyncMock())
        self.wp.inputs = types.SimpleNamespace(hot_water_thermostat=False,
                                             pool_thermostat=True, async_update=AsyncMock())
        self.wp.settings = types.SimpleNamespace(hot_water_min=None, hot_water_max=None,
                                               party_hours=8, async_update=AsyncMock(), write=AsyncMock())
        self.wp.unit = types.SimpleNamespace(write_register=AsyncMock(), write_coil=AsyncMock())

    async def test_all_writes_reject_unsupported_firmware(self):
        self.wp.firmware.index = 3
        for method, args in ((self.wp.async_set_operating_mode, (module.OperatingMode.WINTER,)),
                             (self.wp.async_set_setting, ('party_hours', 8)),
                             (self.wp.async_set_heating_shift, (1, 3)),
                             (self.wp.async_set_smart_grid_mode, (module.SmartGridMode.NORMAL,))):
            with self.assertRaisesRegex(RuntimeError, 'Unsupported firmware'):
                await method(*args)
        self.assertEqual(self.wp.firmware.async_update.await_count, 4)
        self.wp.unit.write_register.assert_not_awaited()
        self.wp.unit.write_coil.assert_not_awaited()
        self.wp.settings.write.assert_not_awaited()

    async def test_hc2_selector_is_never_changed_automatically(self):
        with self.assertRaisesRegex(RuntimeError, 'not selected'):
            await self.wp.async_set_heating_shift(2, -1)
        self.wp.unit.write_register.assert_not_awaited()
        self.assertIsNone(self.wp.hc1_parallel_shift)
        self.assertIsNone(self.wp.hc2_parallel_shift)

    async def test_invalid_hot_water_limits_only_block_hot_water_target(self):
        with self.assertRaisesRegex(ValueError, 'Invalid hot water limits'):
            await self.wp.async_set_setting('hot_water_target', 55)
        self.wp.settings.write.assert_not_awaited()
        with patch.object(module.asyncio, 'sleep', new=AsyncMock()):
            await self.wp.async_set_setting('party_hours', 8)
        self.wp.settings.write.assert_awaited_once_with('party_hours', 8)

    async def test_invalid_smart_grid_inputs_block_writes(self):
        self.wp.inputs.pool_thermostat = None
        self.assertIsNone(self.wp.smart_grid_mode)
        with self.assertRaisesRegex(RuntimeError, 'Invalid Smart Grid input'):
            await self.wp.async_set_smart_grid_mode(module.SmartGridMode.BOOST)
        self.wp.unit.write_coil.assert_not_awaited()

    async def test_smart_grid_switch_clears_old_coil_first(self):
        states = []
        async def write(address, value):
            attr = {3: 'hot_water_thermostat', 4: 'pool_thermostat'}[address]
            setattr(self.wp.inputs, attr, value)
            states.append((self.wp.inputs.hot_water_thermostat, self.wp.inputs.pool_thermostat))
        self.wp.unit.write_coil.side_effect = write
        with patch.object(module.asyncio, 'sleep', new=AsyncMock()):
            await self.wp.async_set_smart_grid_mode(module.SmartGridMode.BOOST)
        self.assertEqual(states, [(False, False), (True, False)])
        self.assertEqual(self.wp.smart_grid_mode, module.SmartGridMode.BOOST)

    async def test_electric_boost_is_blocked(self):
        with self.assertRaises(ValueError):
            await self.wp.async_set_smart_grid_mode(module.SmartGridMode.ELECTRIC_BOOST)
        self.wp.unit.write_coil.assert_not_awaited()
