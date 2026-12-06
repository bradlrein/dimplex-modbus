
from enum import IntEnum, StrEnum


# Modbus registers
REG_OPERATING_MODE = 222
REG_HEATING_CIRCUIT_SELECT = 289
REG_HC1_PARALLEL_SHIFT = 243
REG_HC2_PARALLEL_SHIFT = 293

# Connection defaults
DEFAULT_PORT = 502
DEFAULT_DEVICE_ID = 1
DEFAULT_SCAN_INTERVAL = 10


class OperatingMode(IntEnum):
    SUMMER = 0
    WINTER = 1
    VACATION = 2
    PARTY = 3
    SECOND_HEAT_SOURCE = 4
    COOLING = 5

# Smart Grid (WPM L20.2 - L23.7)
COIL_SMART_GRID_1 = 3
COIL_SMART_GRID_2 = 4


class SmartGridMode(StrEnum):
    NORMAL = "normal"
    BOOST = "boost"
    REDUCED = "reduced"
    ELECTRIC_BOOST = "electric_boost"


SMART_GRID_STATES = {
    SmartGridMode.NORMAL: (False, False),
    SmartGridMode.BOOST: (True, False),
    SmartGridMode.REDUCED: (False, True),
    SmartGridMode.ELECTRIC_BOOST: (True, True),
}

SMART_GRID_MODES = {
    state: mode
    for mode, state in SMART_GRID_STATES.items()
}

