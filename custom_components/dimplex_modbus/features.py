
"""Feature configuration for Dimplex heat pumps."""

from .const import (
    CONF_SMART_GRID,
    CONF_HAS_HC2,
    CONF_HAS_HOT_WATER,
    CONF_HAS_POOL,
    CONF_HAS_AUXILIARY_HEATER,
    CONF_HAS_FLANGE_HEATER,
    INSTALLATION_OPTIONS,
)


FEATURE_ENTITIES = {

    CONF_HAS_HC2: {
        "heating_circuit_2",
        "hc2_target",
        "hc2_curve_endpoint",
        "hc2_fixed_target",
        "hc2_max_temperature",
        "hc2_mixer_runtime",
        "hc2_parallel_shift",
        "mixer_open",
        "mixer_close",
    },

    CONF_HAS_HOT_WATER: {
        "hot_water",
        "hot_water_target",
        "hot_water_energy",
        "hot_water_pump",
        "hours_hot_water_pump",
        "hot_water_min",
        "hot_water_max",
        "setting_hot_water_target",
        "setting_hot_water_hysteresis",
        "flange_heater",
        "hours_flange_heater",
    },

    CONF_HAS_POOL: {
        "pool_energy",
    },

    CONF_HAS_AUXILIARY_HEATER: {
        "auxiliary_heater",
        "hours_auxiliary_heater",
    },

    CONF_HAS_FLANGE_HEATER: {
        "flange_heater",
        "hours_flange_heater",
    },
}


def feature_enabled(entry, feature):
    """Return whether an installation feature is enabled."""

    return entry.options.get(
        feature,
        entry.data.get(
            feature,
            INSTALLATION_OPTIONS.get(feature, False),
        ),
    )


def smart_grid_enabled(entry):
    """Return whether Smart Grid is enabled."""

    return entry.options.get(
        CONF_SMART_GRID,
        entry.data.get(CONF_SMART_GRID, False),
    )


def entity_enabled(entry, key):
    """Return whether an entity belongs to this installation."""

    # Smart Grid has independent digital inputs
    if key == "smart_grid_mode":
        return smart_grid_enabled(entry)

    if key == "input_1":
        return (
            smart_grid_enabled(entry)
            or feature_enabled(entry, CONF_HAS_HOT_WATER)
        )

    if key == "input_2":
        return (
            smart_grid_enabled(entry)
            or feature_enabled(entry, CONF_HAS_POOL)
        )

    # Check installation-dependent entities
    for feature, entities in FEATURE_ENTITIES.items():

        if key in entities:

            if not feature_enabled(entry, feature):
                return False

    return True
