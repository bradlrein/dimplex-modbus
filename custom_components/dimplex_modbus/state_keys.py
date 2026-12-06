"""Stable Home Assistant state keys, independent of display language."""

from .api import OperatingMode, SmartGridMode
from .api.status_codes import (
    STATUS_CODES, LOCK_CODES, FAULT_CODES, SENSOR_FAULT_CODES,
)

CODE_STATES = {
    "operating_state": ("status_code", STATUS_CODES),
    "lock": ("lock_code", LOCK_CODES),
    "fault": ("fault_code", FAULT_CODES),
    "sensor_fault": ("sensor_fault_code", SENSOR_FAULT_CODES),
}

ENUM_OPTIONS = {
    key: [f"code_{code}" for code in codes] + ["unknown_code"]
    for key, (_, codes) in CODE_STATES.items()
}
ENUM_OPTIONS["operating_mode"] = [
    mode.name.lower() for mode in OperatingMode
] + ["unknown_code"]
ENUM_OPTIONS["smart_grid_mode"] = [mode.value for mode in SmartGridMode]


def state_value(key, data):
    """Return a stable state key, or None for missing data."""
    if key in CODE_STATES:
        raw_key, codes = CODE_STATES[key]
        code = data[raw_key]
        if code is None:
            return None
        return f"code_{code}" if code in codes else "unknown_code"
    if key == "operating_mode":
        code = data["operating_mode_code"]
        if code is None:
            return None
        try:
            return OperatingMode(code).name.lower()
        except (ValueError, TypeError):
            return "unknown_code"
    return data[key]


def raw_code_attributes(key, data):
    """Keep the original numeric code available for diagnostics."""
    if key in CODE_STATES:
        return {"raw_code": data[CODE_STATES[key][0]]}
    if key == "operating_mode":
        return {"raw_code": data["operating_mode_code"]}
    return None
