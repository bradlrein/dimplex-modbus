"""Offline contract tests using minimal HA stubs, not a full HA runtime."""
import importlib
import json
from datetime import time
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

BASE = Path(__file__).resolve().parents[1] / 'custom_components/dimplex_modbus'
PKG = '_dimplex_schedule_ha_tests'
for name, path in [(PKG, BASE), (PKG + '.api', BASE / 'api')]:
    package = types.ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules[name] = package

class HomeAssistantError(Exception): pass
class ServiceValidationError(HomeAssistantError): pass
class UpdateFailed(Exception): pass
class ModbusError(Exception): pass
class DataUpdateCoordinator:
    def __init__(self, *args, **kwargs):
        self.data = None
        self.last_update_success = True
        self.update_interval = kwargs['update_interval']
    def async_set_updated_data(self, data):
        self.data = data
        self.last_update_success = True
    async def async_shutdown(self): pass
class CoordinatorEntity:
    def __init__(self, coordinator): self.coordinator = coordinator
    @property
    def available(self): return self.coordinator.last_update_success
class NumberEntity:
    @property
    def native_min_value(self): return self._attr_native_min_value
    @property
    def native_max_value(self): return self._attr_native_max_value
class SelectEntity: pass
class TimeEntity: pass
class BinarySensorEntity: pass

def module(**attrs):
    m = types.ModuleType('stub')
    m.__dict__.update(attrs)
    return m

with patch.dict(sys.modules, {
    'homeassistant.exceptions': module(HomeAssistantError=HomeAssistantError, ServiceValidationError=ServiceValidationError),
    'homeassistant.helpers.update_coordinator': module(DataUpdateCoordinator=DataUpdateCoordinator, CoordinatorEntity=CoordinatorEntity, UpdateFailed=UpdateFailed),
    'homeassistant.helpers.device_registry': module(DeviceInfo=lambda **kwargs: kwargs),
    'homeassistant.components.binary_sensor': module(BinarySensorEntity=BinarySensorEntity),
    'homeassistant.components.number': module(NumberEntity=NumberEntity, NumberMode=types.SimpleNamespace(BOX='box')),
    'homeassistant.components.select': module(SelectEntity=SelectEntity),
    'homeassistant.components.time': module(TimeEntity=TimeEntity),
    'homeassistant.const': module(EntityCategory=types.SimpleNamespace(CONFIG='config')),
    'modbus_connection': module(ModbusError=ModbusError),
    PKG + '.api.time_programs': module(TimePrograms=lambda device: device.api),
}):
    features = importlib.import_module(PKG + '.time_program_features')
    co = importlib.import_module(PKG + '.time_program_coordinator')
    entities = importlib.import_module(PKG + '.time_program_entities')
    models = importlib.import_module(PKG + '.api.time_program_models')
P = models.TimeProgram

def entry(**options):
    return types.SimpleNamespace(options=options, data={}, entry_id='test')

def sample(program):
    raw = (8,11,0,15,99,99,99,99,99,1,1,1,1,1,0,1,60) if program == P.THERMAL_DISINFECTION else (program.value,0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,2)
    return models.decode_time_program(program, raw)

class ScheduleFeatureTests(unittest.TestCase):
    def test_opt_in_and_installation(self):
        self.assertEqual(features.enabled_programs(entry()), ())
        self.assertEqual(features.enabled_programs(entry(time_programs_enabled=True,has_hc2=False,has_hot_water=False,has_circulation=True)), (P.HC1_SETBACK,P.HC1_BOOST))
        self.assertEqual(len(features.enabled_programs(entry(time_programs_enabled=True))), 6)
        self.assertEqual(len(features.enabled_programs(entry(time_programs_enabled=True,has_circulation=True))), 7)

    def test_entities_and_translations(self):
        e = entry(time_programs_enabled=True,has_circulation=True)
        c = types.SimpleNamespace(programs=tuple(P),device=types.SimpleNamespace(firmware_version='L23.2'),last_update_success=True,data={p:sample(p) for p in P})
        e.runtime_data = types.SimpleNamespace(time_programs=c)
        groups = {'time':entities.schedule_times(e),'select':entities.schedule_selects(e),'number':entities.schedule_numbers(e),'binary_sensor':entities.schedule_binary_sensors(e)}
        self.assertEqual([len(x) for x in groups.values()], [25,49,5,13])
        all_entities = [x for group in groups.values() for x in group]
        self.assertEqual(len(set(x._attr_unique_id for x in all_entities)),92)
        for file in ('strings.json','translations/en.json','translations/de.json'):
            data = json.loads((BASE/file).read_text())
            for kind, group in groups.items():
                for entity in group:
                    translation = data['entity'][kind][entity._attr_translation_key]
                    self.assertTrue(translation['name'])
                    if kind=='select': self.assertEqual(set(translation['state']),set(entity._attr_options))
        for ent in groups['number']:
            if ent.program==P.THERMAL_DISINFECTION:
                self.assertEqual((ent.native_min_value,ent.native_max_value,ent.native_value),(60,85,60))
        e.runtime_data.time_programs = None
        self.assertEqual(entities.schedule_times(e),[])
        self.assertEqual(entities.schedule_selects(e),[])
        self.assertEqual(entities.schedule_numbers(e),[])
        self.assertEqual(entities.schedule_binary_sensors(e),[])

    def test_activity_values_and_availability(self):
        e = entry(time_programs_enabled=True)
        p = P.HC2_SETBACK
        c = types.SimpleNamespace(programs=(p,),device=types.SimpleNamespace(firmware_version='L23.2'),last_update_success=True,data={})
        e.runtime_data = types.SimpleNamespace(time_programs=c)
        first, second = entities.schedule_binary_sensors(e)
        raw = sample(p).raw_registers
        for states in ((True,False),(False,True),(False,False),(None,True)):
            c.data = {p:models.decode_time_program(p,raw,*states)}
            for ent, state in zip((first,second),states):
                self.assertIs(ent.is_on,state)
                self.assertEqual(ent.available,state is not None)
                self.assertIsNone(ent._attr_entity_category)
        c.last_update_success = False
        self.assertFalse(second.available)
        c.last_update_success = True
        c.data = {p:None}
        self.assertFalse(first.available)
        self.assertIsNone(first.is_on)

    def test_activity_count_and_disinfection(self):
        e = entry(time_programs_enabled=True)
        c = types.SimpleNamespace(programs=features.enabled_programs(e),device=types.SimpleNamespace(firmware_version='L23.2'),last_update_success=True,data={})
        e.runtime_data = types.SimpleNamespace(time_programs=c)
        group = entities.schedule_binary_sensors(e)
        self.assertEqual(len(group),11)
        self.assertEqual([x.field for x in group if x.program==P.THERMAL_DISINFECTION],['active_1'])
        c.programs = features.enabled_programs(entry(time_programs_enabled=True,has_hc2=False,has_hot_water=False))
        self.assertEqual(len(entities.schedule_binary_sensors(e)),4)

class ScheduleCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.api = types.SimpleNamespace(async_read=AsyncMock(side_effect=sample),async_set_offset=AsyncMock(return_value=sample(P.HC1_SETBACK)))
        self.device = types.SimpleNamespace(api=self.api,firmware_version='L23.2')
        self.entry = entry(time_programs_enabled=True)
        self.c = co.TimeProgramCoordinator(None,self.entry,self.device,(P.HC1_SETBACK,P.HC1_BOOST))
        self.entry.runtime_data = types.SimpleNamespace(time_programs=self.c)

    async def test_partial_read_failure(self):
        self.api.async_read.side_effect = [OSError(), sample(P.HC1_BOOST)]
        data = await self.c._async_update_data()
        self.assertIsNone(data[P.HC1_SETBACK])
        self.assertIsNotNone(data[P.HC1_BOOST])
        self.assertEqual(self.c.update_interval.total_seconds(),60)

    async def test_all_read_failures(self):
        self.api.async_read.side_effect=OSError()
        with self.assertRaises(UpdateFailed): await self.c._async_update_data()

    async def test_write_uses_last_snapshot_and_updates_cache(self):
        self.c.data=await self.c._async_update_data()
        snapshot=self.c.data[P.HC1_SETBACK]
        await self.c.async_edit(P.HC1_SETBACK,self.api.async_set_offset,3)
        self.api.async_set_offset.assert_awaited_once_with(P.HC1_SETBACK,3,expected_raw=snapshot.raw_registers)
        self.assertIsNotNone(self.c.data[P.HC1_BOOST])

    async def test_failed_write_blocks_repeat_until_read(self):
        self.c.data=await self.c._async_update_data()
        self.api.async_set_offset.side_effect=RuntimeError('mismatch')
        for _ in range(2):
            with self.assertRaises(HomeAssistantError): await self.c.async_edit(P.HC1_SETBACK,self.api.async_set_offset,3)
        self.api.async_set_offset.assert_awaited_once()
        self.assertIsNone(self.c.data[P.HC1_SETBACK])
        self.assertIsNotNone(self.c.data[P.HC1_BOOST])
        self.c.data=await self.c._async_update_data()
        self.assertIsNotNone(self.c.data[P.HC1_SETBACK])

    async def test_entity_input_validation(self):
        self.c.data=await self.c._async_update_data()
        ent=entities.ScheduleTime(self.c,self.entry,P.HC1_SETBACK,'start_1')
        self.assertTrue(ent.available)
        with self.assertRaises(ServiceValidationError): await ent.async_set_value(time(10,0,1))
        num=entities.ScheduleNumber(self.c,self.entry,P.THERMAL_DISINFECTION,'target_celsius')
        for value in (59,86,60.5,float('nan')):
            with self.assertRaises(ServiceValidationError): await num.async_set_native_value(value)
        self.assertFalse(num.available)
        self.api.async_set_offset.assert_not_awaited()
