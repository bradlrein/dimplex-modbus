"""Offline schedule decoding tests: no HA or Modbus connection needed."""
from datetime import time
from pathlib import Path
import importlib.util
import sys
import unittest

path = Path(__file__).resolve().parents[1] / "src/dimplex_modbus/time_program_models.py"
spec = importlib.util.spec_from_file_location("_dimplex_schedule_models_test", path)
models = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = models
spec.loader.exec_module(models)
P = models.TimeProgram
D = models.DaySelection


class TimeProgramModelTests(unittest.TestCase):
    def test_hc1(self):
        data = models.decode_time_program(P.HC1_SETBACK, (1, *([0]*8), *([1]*7), 2), False, False)
        self.assertEqual(data.offset_kelvin, 2)
        self.assertEqual(data.start_1, time(0))
        self.assertEqual(data.weekdays, (D.NO,)*7)
        self.assertFalse(data.active_1)

    def test_hc2_midnight(self):
        data = models.decode_time_program(P.HC2_SETBACK, (3,21,0,0,0,0,0,4,0,*([1]*7),1))
        self.assertEqual((data.start_1,data.end_1,data.end_2),(time(21),time(0),time(4)))

    def test_disinfection(self):
        data = models.decode_time_program(P.THERMAL_DISINFECTION, (8,11,0,15,99,99,99,99,99,1,1,1,1,1,0,1,60),False,True)
        self.assertEqual(data.start_1,time(11))
        self.assertIsNone(data.end_1)
        self.assertIsNone(data.active_2)
        self.assertEqual(data.weekdays[4],D.YES)
        self.assertEqual(data.target_celsius,60)
        self.assertEqual(data.raw_registers[3],15)

    def test_unused_value(self):
        data = models.decode_time_program(P.HOT_WATER_LOCK,(7,17,0,2,0,5,0,9,0,*([1]*7),99))
        self.assertIsNone(data.offset_kelvin)
        self.assertIsNone(data.target_celsius)
        self.assertEqual(data.end_1,time(2))

    def test_weekday_order(self):
        data = models.decode_time_program(P.HC1_BOOST,(2,*([0]*8),3,0,1,2,3,0,1,2))
        self.assertEqual(data.weekdays,(D.YES,D.NO,D.WINDOW_1,D.WINDOW_2,D.YES,D.NO,D.WINDOW_2))

    def test_invalid_values(self):
        data = models.decode_time_program(P.HC1_SETBACK,(1,99,0,0,60,0,0,0,0,99,*([1]*6),99))
        self.assertIsNone(data.start_1)
        self.assertIsNone(data.end_1)
        self.assertIsNone(data.weekdays[6])
        self.assertIsNone(data.offset_kelvin)

    def test_selector_mismatch(self):
        with self.assertRaises(RuntimeError):
            models.decode_time_program(P.HC1_SETBACK,(3,*([0]*16)))

    def test_invalid_block(self):
        with self.assertRaises(ValueError):
            models.decode_time_program(P.HC1_SETBACK,(1,0))

    def test_disinfection_day_limits(self):
        data = models.decode_time_program(P.THERMAL_DISINFECTION,(8,*([0]*8),2,*([1]*6),59))
        self.assertIsNone(data.weekdays[6])
        self.assertIsNone(data.target_celsius)
