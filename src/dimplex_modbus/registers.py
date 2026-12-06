
from modbus_connection.model import Component, gauge, integer, coil


# --------------------------------------------------
# Temperaturen
# --------------------------------------------------

class Temperatures(Component):

    register_space = "input"
    max_gap = 16

    outdoor           = gauge(1, 0.1, unit="°C")   # R1
    return_flow       = gauge(2, 0.1, unit="°C")   # R2
    hot_water         = gauge(3, 0.1, unit="°C")   # R3
    supply_flow       = gauge(5, 0.1, unit="°C")   # R9
    source_inlet      = gauge(6, 0.1, unit="°C")   # R24
    source_outlet     = gauge(7, 0.1, unit="°C")   # R6
    heating_circuit_2 = gauge(9, 0.1, unit="°C")   # R5

    return_target     = gauge(53, 0.1, unit="°C")
    hc2_target        = gauge(54, 0.1, unit="°C")
    hot_water_target  = gauge(58, 0.1, unit="°C")


# --------------------------------------------------
# Betriebsstunden
# --------------------------------------------------

class OperatingHours(Component):

    register_space = "input"
    max_gap = 16

    additional_pump = integer(71, signed=False, unit="h")
    compressor_1    = integer(72, signed=False, unit="h")
    primary_pump    = integer(74, signed=False, unit="h")
    auxiliary_heater = integer(75, signed=False, unit="h")
    hot_water_pump  = integer(77, signed=False, unit="h")
    flange_heater   = integer(78, signed=False, unit="h")


# --------------------------------------------------
# Betriebszustand und Diagnose
# --------------------------------------------------

class OperatingStatus(Component):

    register_space = "input"
    max_gap = 16

    status       = integer(103, signed=False)
    lock         = integer(104, signed=False)
    fault        = integer(105, signed=False)
    sensor_fault = integer(106, signed=False)

    mode          = integer(222, signed=False)
    party_hours   = integer(223, signed=False, unit="h")
    vacation_days = integer(224, signed=False, unit="d")

    smart_grid    = integer(374, signed=False)


# --------------------------------------------------
# Digitale Ausgänge
# --------------------------------------------------

class Outputs(Component):

    max_gap = 16

    compressor_1     = coil(41)
    fan              = coil(43)    # M2 / M11
    auxiliary_heater = coil(44)    # E10
    hot_water_pump   = coil(46)    # M18
    additional_pump  = coil(49)    # M16
    flange_heater    = coil(50)    # E9
    heating_pump     = coil(51)    # M15
    mixer_open       = coil(52)    # M22
    mixer_close      = coil(53)    # M22
    collective_fault = coil(57)    # H5


# --------------------------------------------------
# Digitale Eingänge
# --------------------------------------------------

class Inputs(Component):

    max_gap = 16

    hot_water_thermostat = coil(3)
    pool_thermostat      = coil(4)
    utility_lock         = coil(5)
    external_lock        = coil(6)


# --------------------------------------------------
# Firmwareinformationen
# --------------------------------------------------

class Firmware(Component):

    register_space = "input"
    max_gap = 16

    version = integer(65, signed=False)
    number  = integer(66, signed=False)
    index   = integer(67, signed=False)


# --------------------------------------------------
# Wärmemengenzähler
# --------------------------------------------------

class HeatEnergy(Component):

    register_space = "input"
    max_gap = 16

    heating_low  = integer(303, signed=False)
    heating_mid  = integer(304, signed=False)
    heating_high = integer(305, signed=False)

    hot_water_low  = integer(306, signed=False)
    hot_water_mid  = integer(307, signed=False)
    hot_water_high = integer(308, signed=False)

    pool_low  = integer(309, signed=False)
    pool_mid  = integer(310, signed=False)
    pool_high = integer(311, signed=False)


# --------------------------------------------------
# Writable settings
# --------------------------------------------------

class Settings(Component):

    register_space = "holding"
    max_gap = 16

    # Operating mode settings
    mode = integer(222, signed=False, writable=True)

    party_hours = integer(
        223, signed=False, unit="h", writable=True
    )

    vacation_days = integer(
        224, signed=False, unit="d", writable=True
    )

    # Domestic hot water settings
    hot_water_hysteresis = integer(
        252, signed=False, unit="K", writable=True
    )

    hot_water_target = integer(
        254, signed=False, unit="°C", writable=True
    )

    hot_water_max = integer(
        255, signed=False, unit="°C"
    )

    hot_water_min = integer(
        352, signed=False, unit="°C"
    )


# --------------------------------------------------
# Heating circuit settings
# --------------------------------------------------

class HeatingSettings(Component):

    register_space = "holding"
    max_gap = 16

    # Heating circuit 1
    hc1_shift_raw = integer(243, signed=False)
    hc1_fixed_target = integer(
        244, signed=False, unit="°C"
    )
    hc1_curve_endpoint = integer(
        245, signed=False, unit="°C"
    )

    # Selected heating circuit (2 or 3)
    selected_circuit = integer(289, signed=False)

    selected_curve_endpoint = integer(
        291, signed=False, unit="°C"
    )
    selected_fixed_target = integer(
        292, signed=False, unit="°C"
    )
    selected_shift_raw = integer(293, signed=False)

    selected_mixer_runtime = integer(
        294, signed=False, unit="min"
    )
    selected_max_temperature = integer(
        295, signed=False, unit="°C"
    )
