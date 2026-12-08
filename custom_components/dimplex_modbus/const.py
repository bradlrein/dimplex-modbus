DOMAIN = "dimplex_modbus"

DEFAULT_PORT = 502
DEFAULT_DEVICE_ID = 1
DEFAULT_SCAN_INTERVAL = 10

CONF_DEVICE_ID = "device_id"
CONF_SMART_GRID = "smart_grid_enabled"

# Communication options
CONF_SCAN_INTERVAL = "scan_interval"
CONF_TIMEOUT = "timeout"
CONF_MESSAGE_SPACING = "message_spacing_ms"

DEFAULT_TIMEOUT = 10
DEFAULT_MESSAGE_SPACING = 0

# Configuration limits
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 300

MIN_TIMEOUT = 1
MAX_TIMEOUT = 60

MIN_MESSAGE_SPACING = 0
MAX_MESSAGE_SPACING = 1000

# Installation configuration
CONF_HAS_HC2 = "has_hc2"
CONF_HAS_HOT_WATER = "has_hot_water"
CONF_HAS_POOL = "has_pool"
CONF_HAS_AUXILIARY_HEATER = "has_auxiliary_heater"
CONF_HAS_FLANGE_HEATER = "has_flange_heater"

CONF_TIME_PROGRAMS = "time_programs_enabled"
CONF_HAS_CIRCULATION = "has_circulation"

# Keep existing installations compatible
INSTALLATION_OPTIONS = {
    CONF_TIME_PROGRAMS: False,
    CONF_HAS_CIRCULATION: False,
    CONF_HAS_HC2: True,
    CONF_HAS_HOT_WATER: True,
    CONF_HAS_POOL: True,
    CONF_HAS_AUXILIARY_HEATER: True,
    CONF_HAS_FLANGE_HEATER: True,
}
