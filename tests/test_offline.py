"""Offline unit tests. Do not import HA setup or open a Modbus connection."""
import asyncio
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'custom_components/dimplex_modbus'
# Load only pure modules, without executing either package's __init__.py.
PKG = '_dimplex_offline_tests'
for name, path in [(PKG, BASE), (PKG + '.api', BASE / 'api')]:
    package = types.ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules[name] = package
api = sys.modules[PKG + '.api']
api_const = importlib.import_module(PKG + '.api.const')
api.OperatingMode = api_const.OperatingMode
api.SmartGridMode = api_const.SmartGridMode
features = importlib.import_module(PKG + '.features')
states = importlib.import_module(PKG + '.state_keys')
comm = importlib.import_module(PKG + '.communication')


def entry(**options):
    return types.SimpleNamespace(data={}, options=options)


class FeatureTests(unittest.TestCase):
    def test_hc2(self):
        self.assertTrue(features.entity_enabled(entry(), 'hc2_target'))
        self.assertFalse(features.entity_enabled(entry(has_hc2=False), 'hc2_target'))
        self.assertTrue(features.entity_enabled(entry(has_hc2=False), 'outdoor'))

    def test_hot_water(self):
        self.assertFalse(features.entity_enabled(entry(has_hot_water=False), 'setting_hot_water_target'))
        self.assertFalse(features.entity_enabled(entry(has_hot_water=False, has_flange_heater=True), 'flange_heater'))
        self.assertFalse(features.entity_enabled(entry(has_flange_heater=False), 'flange_heater'))

    def test_smart_grid_inputs(self):
        e = entry(has_pool=False, has_hot_water=False, smart_grid_enabled=True)
        for key in ('input_1', 'input_2', 'smart_grid_mode'):
            self.assertTrue(features.entity_enabled(e, key))
        self.assertFalse(features.entity_enabled(entry(has_pool=False), 'input_2'))

    def test_options_override_data(self):
        e = types.SimpleNamespace(data={'smart_grid_enabled': False}, options={'smart_grid_enabled': True})
        self.assertTrue(features.smart_grid_enabled(e))


class StateTests(unittest.TestCase):
    def test_known_states(self):
        self.assertEqual(states.state_value('operating_state', {'status_code': 2}), 'code_2')
        self.assertEqual(states.state_value('operating_mode', {'operating_mode_code': 1}), 'winter')

    def test_unknown_missing(self):
        self.assertEqual(states.state_value('fault', {'fault_code': 65535}), 'unknown_code')
        self.assertIsNone(states.state_value('fault', {'fault_code': None}))
        self.assertEqual(states.raw_code_attributes('fault', {'fault_code': 65535}), {'raw_code': 65535})

    def test_enum_translations(self):
        for lang in ('de', 'en'):
            data = json.loads((BASE / 'translations' / f'{lang}.json').read_text(encoding='utf-8'))
            for key, options in states.ENUM_OPTIONS.items():
                with self.subTest(lang=lang, key=key):
                    self.assertEqual(set(options), set(data['entity']['sensor'][key]['state']))


class StatisticsTests(unittest.IsolatedAsyncioTestCase):
    def test_counters_and_durations(self):
        stat = comm.CommunicationStatistics()
        self.assertIsNone(stat.snapshot()['poll_success_rate'])
        stat.record_success(400)
        stat.record_failure(TimeoutError('private address'))
        stat.record_success(600)
        result = stat.snapshot()
        self.assertEqual(result['poll_successful'], 2)
        self.assertEqual(result['poll_failed'], 1)
        self.assertEqual(result['poll_duration_average'], 500)
        self.assertEqual(result['poll_duration_min'], 400)
        self.assertEqual(result['poll_duration_max'], 600)
        self.assertAlmostEqual(result['poll_success_rate'], 200/3)
        self.assertEqual(result['poll_consecutive_failures'], 0)
        self.assertEqual(result['poll_last_error'], 'TimeoutError')

    async def test_poll_failure_then_recovery(self):
        stat = comm.CommunicationStatistics()
        reader = AsyncMock(side_effect=[TimeoutError(), OSError(), {'outdoor': 3}])
        disconnect = AsyncMock()
        events = []
        remove = stat.add_listener(lambda: events.append(stat.snapshot()['poll_failed']))
        for count, err in enumerate((TimeoutError, OSError), 1):
            with self.assertRaises(err):
                await stat.poll(reader, disconnect, (OSError, TimeoutError))
            self.assertEqual(stat.snapshot()['poll_consecutive_failures'], count)
            self.assertEqual(stat.snapshot()['communication_status'], 'offline')
        self.assertEqual(await stat.poll(reader, disconnect, (OSError, TimeoutError)), {'outdoor': 3})
        self.assertEqual(stat.snapshot()['communication_status'], 'online')
        self.assertEqual(stat.snapshot()['poll_consecutive_failures'], 0)
        self.assertEqual(disconnect.await_count, 2)
        self.assertEqual(events, [1, 2, 2])
        remove()

    async def test_cancel_not_counted(self):
        stat = comm.CommunicationStatistics()
        disconnect = AsyncMock()
        with self.assertRaises(asyncio.CancelledError):
            await stat.poll(AsyncMock(side_effect=asyncio.CancelledError()), disconnect, (OSError,))
        self.assertEqual(stat.snapshot()['poll_failed'], 0)
        disconnect.assert_not_awaited()


class TranslationTests(unittest.TestCase):
    def test_key_parity(self):
        def keys(data, prefix=()):
            if isinstance(data, dict):
                return {p for key, value in data.items() for p in keys(value, prefix + (key,))}
            return {prefix}
        de, en = [json.loads((BASE / 'translations' / f'{lang}.json').read_text(encoding='utf-8')) for lang in ('de', 'en')]
        self.assertEqual(keys(de), keys(en))
