"""Select native schedules for the configured installation."""
from .api.time_program_models import TimeProgram
from .const import CONF_TIME_PROGRAMS, CONF_HAS_HC2, CONF_HAS_HOT_WATER, CONF_HAS_CIRCULATION
from .features import feature_enabled


def enabled_programs(entry):
    if not feature_enabled(entry, CONF_TIME_PROGRAMS):
        return ()
    programs = [TimeProgram.HC1_SETBACK, TimeProgram.HC1_BOOST]
    if feature_enabled(entry, CONF_HAS_HC2):
        programs.extend((TimeProgram.HC2_SETBACK, TimeProgram.HC2_BOOST))
    if feature_enabled(entry, CONF_HAS_HOT_WATER):
        programs.extend((TimeProgram.HOT_WATER_LOCK, TimeProgram.THERMAL_DISINFECTION))
        if feature_enabled(entry, CONF_HAS_CIRCULATION):
            programs.append(TimeProgram.CIRCULATION)
    return tuple(programs)
