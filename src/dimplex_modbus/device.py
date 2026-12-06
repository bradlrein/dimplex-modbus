
import asyncio

from modbus_connection import ModbusTcpParams
from modbus_connection.tmodbus import ModbusConnection

from .registers import (
    Temperatures,
    OperatingHours,
    OperatingStatus,
    Outputs,
    Inputs,
    Firmware,
    HeatEnergy,
    Settings,
    HeatingSettings,
)

from .converters import (
    decode_energy,
    decode_firmware,
    decode_optional_parallel_shift,
    hot_water_bounds,
    encode_parallel_shift,
)

from .status_codes import (
    STATUS_CODES,
    LOCK_CODES,
    FAULT_CODES,
    SENSOR_FAULT_CODES,
    OPERATING_MODES,
    decode_code,
)

from .const import (
    OperatingMode,
    REG_OPERATING_MODE,
    DEFAULT_PORT,
    DEFAULT_DEVICE_ID,
    REG_HC1_PARALLEL_SHIFT,
    REG_HC2_PARALLEL_SHIFT,
    SmartGridMode,
    SMART_GRID_MODES,
    SMART_GRID_STATES,
    COIL_SMART_GRID_1,
    COIL_SMART_GRID_2,
)

class DimplexDevice:
    """Dimplex heat pump with Modbus interface."""

    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        device_id: int = DEFAULT_DEVICE_ID,
        smart_grid_enabled: bool = False,
        timeout: float = 10.0,
        message_spacing: float = 0.0,
    ):

        self.smart_grid_enabled = smart_grid_enabled

        self.connection = ModbusConnection(
            ModbusTcpParams(
                host=host,
                port=port,
            ),
            timeout=timeout,
            message_spacing=message_spacing,
        )

        self.unit = self.connection.for_unit(device_id)
        self._lock = asyncio.Lock()
        self.settings = Settings(self.unit)

        # Register components
        self.temperatures = Temperatures(self.unit)
        self.hours = OperatingHours(self.unit)
        self.status = OperatingStatus(self.unit)
        self.outputs = Outputs(self.unit)
        self.inputs = Inputs(self.unit)
        self.firmware = Firmware(self.unit)
        self.energy = HeatEnergy(self.unit)
        self.heating = HeatingSettings(self.unit)
        self.smart_grid_enabled = smart_grid_enabled

    async def async_initialize(self):
        """Read static device information."""

        async with self._lock:
            await self.firmware.async_update()

    async def async_update(self):
        """Update all operating data."""

        async with self._lock:
            await self.temperatures.async_update()
            await self.hours.async_update()
            await self.status.async_update()
            await self.outputs.async_update()
            await self.inputs.async_update()
            await self.energy.async_update()
            await self.settings.async_update()
            await self.heating.async_update()

    async def async_disconnect(self):
        """Recycle the TCP link without permanently closing the connection."""
        async with self._lock:
            await self.connection.disconnect()

    async def async_close(self):
        """Close the Modbus connection."""

        async with self._lock:
            await self.connection.close()


    # --------------------------------------------------
    # Write operations
    # --------------------------------------------------

    async def _async_check_write_firmware(self) -> None:
        """Verify live firmware under the existing device lock before writing."""
        await self.firmware.async_update()
        if self.firmware_version != "L23.2":
            raise RuntimeError(f"Unsupported firmware: {self.firmware_version}")

    async def async_set_operating_mode(
        self,
        mode: OperatingMode,
    ) -> None:
        """Set and verify the operating mode."""

        # Validate operating mode
        mode = OperatingMode(mode)

        async with self._lock:

            await self._async_check_write_firmware()

            # Write operating mode (FC06)
            await self.unit.write_register(
                REG_OPERATING_MODE,
                mode.value,
            )

            # Wait for the controller to process the value
            await asyncio.sleep(0.5)

            # Read back operating status
            await self.status.async_update()

            # Verify the actual operating mode
            if self.status.mode != mode.value:
                raise RuntimeError(
                    f"Operating mode verification failed: "
                    f"requested={mode.value}, "
                    f"actual={self.status.mode}"
                )

         
    async def async_set_setting(
        self,
        name: str,
        value: int,
    ) -> None:
        """Write and verify a device setting."""

        if type(value) is not int:
            raise ValueError("An integer value is required")

        async with self._lock:

            await self._async_check_write_firmware()

            # Read current settings and temperature limits
            await self.settings.async_update()

            # Allowed settings and their limits
            limits = {
                "party_hours": (0, 72),
                "vacation_days": (0, 150),
                "hot_water_hysteresis": (2, 15),
            }
            if name == "hot_water_target":
                bounds = hot_water_bounds(
                    self.settings.hot_water_min, self.settings.hot_water_max
                )
                if bounds is None:
                    raise ValueError("Invalid hot water limits reported by controller")
                limits[name] = bounds

            # Reject unknown settings
            if name not in limits:
                raise ValueError(
                    f"Unknown or protected setting: {name}"
                )

            minimum, maximum = limits[name]

            # Validate the requested value
            if not minimum <= value <= maximum:
                raise ValueError(
                    f"{name}: {value} outside allowed "
                    f"range {minimum} to {maximum}"
                )

            # Write the register (FC06)
            await self.settings.write(name, value)

            # Wait for the controller
            await asyncio.sleep(0.5)

            # Read back the actual setting
            await self.settings.async_update()

            actual = getattr(self.settings, name)

            if actual != value:
                raise RuntimeError(
                    f"{name}: requested={value}, "
                    f"actual={actual}"
                )


    async def async_set_heating_shift(
        self,
        circuit: int,
        shift: int,
    ) -> None:
        """Set the heating curve parallel shift."""

        if type(circuit) is not int or circuit not in (1, 2):
            raise ValueError("Invalid heating circuit")

        if type(shift) is not int:
            raise ValueError("Shift must be an integer")

        raw = encode_parallel_shift(shift)

        async with self._lock:

            await self._async_check_write_firmware()
            await self.heating.async_update()

            if circuit == 1:
                register = REG_HC1_PARALLEL_SHIFT
                attribute = "hc1_shift_raw"

            else:
                register = REG_HC2_PARALLEL_SHIFT
                attribute = "selected_shift_raw"

                if self.heating.selected_circuit != 2:
                    raise RuntimeError(
                        "Heating circuit 2 is not selected; refusing to change the selector"
                    )

            # Avoid unnecessary writes
            if getattr(self.heating, attribute) == raw:
                return

            # Write parallel shift
            await self.unit.write_register(register, raw)

            await asyncio.sleep(0.5)
            await self.heating.async_update()

            # Verify selected circuit
            if circuit == 2:
                if self.heating.selected_circuit != 2:
                    raise RuntimeError(
                        "Heating circuit selection changed"
                    )

            # Verify written value
            actual = getattr(self.heating, attribute)

            if actual != raw:
                raise RuntimeError(
                    f"Heating circuit {circuit}: "
                    f"requested={raw}, actual={actual}"
                )



    async def async_set_smart_grid_mode(
        self,
        mode: SmartGridMode,
    ) -> None:
        """Set and verify Smart Grid operating mode."""

        mode = SmartGridMode(mode)

        if not self.smart_grid_enabled:
            raise RuntimeError("Smart Grid is not enabled")

        if mode == SmartGridMode.ELECTRIC_BOOST:
            raise ValueError("Electric boost is not enabled")

        async with self._lock:
            await self._async_check_write_firmware()
            await self.inputs.async_update()

            target = SMART_GRID_STATES[mode]

            coils = (
                COIL_SMART_GRID_1,
                COIL_SMART_GRID_2,
            )

            attributes = (
                "hot_water_thermostat",
                "pool_thermostat",
            )

            # Disable coils before enabling others
            for desired in (False, True):
                for address, attribute, value in zip(
                    coils, attributes, target
                ):
                    if value != desired:
                        continue

                    states = tuple(getattr(self.inputs, attr) for attr in attributes)
                    if any(type(state) is not bool for state in states):
                        raise RuntimeError("Invalid Smart Grid input state")
                    # Do not enable a coil if the other input is still active.
                    if value and any(
                        state for attr, state in zip(attributes, states)
                        if attr != attribute
                    ):
                        raise RuntimeError("Other Smart Grid input is still active")

                    current = getattr(self.inputs, attribute)

                    if current == value:
                        continue

                    await self.unit.write_coil(address, value)

                    await asyncio.sleep(0.5)
                    await self.inputs.async_update()

                    if getattr(self.inputs, attribute) != value:
                        raise RuntimeError(
                            f"Smart Grid coil {address}: "
                            "verification failed"
                        )

            if self.smart_grid_mode != mode:
                raise RuntimeError(
                    f"Smart Grid verification failed: "
                    f"requested={mode}, "
                    f"actual={self.smart_grid_mode}"
                )


    # --------------------------------------------------
    # Device information
    # --------------------------------------------------

    @property
    def firmware_version(self) -> str:
        values = (self.firmware.version, self.firmware.number, self.firmware.index)
        if any(type(value) is not int for value in values):
            return "Unknown"
        return decode_firmware(*values)

    # --------------------------------------------------
    # Status descriptions
    # --------------------------------------------------

    @property
    def operating_mode(self) -> str:
        return decode_code(
            OPERATING_MODES, self.status.mode
        )

    @property
    def operating_state(self) -> str:
        return decode_code(
            STATUS_CODES, self.status.status
        )

    @property
    def lock_text(self) -> str:
        return decode_code(
            LOCK_CODES, self.status.lock
        )

    @property
    def fault_text(self) -> str:
        return decode_code(
            FAULT_CODES, self.status.fault
        )

    @property
    def sensor_fault_text(self) -> str:
        return decode_code(
            SENSOR_FAULT_CODES, self.status.sensor_fault
        )

    # --------------------------------------------------
    # Calculated values
    # --------------------------------------------------

    @property
    def delta_temperature(self) -> float:
        return round(
            self.temperatures.supply_flow
            - self.temperatures.return_flow,
            1,
        )

    @property
    def heating_energy(self) -> int:
        return decode_energy(
            self.energy.heating_low,
            self.energy.heating_mid,
            self.energy.heating_high,
        )

    @property
    def hot_water_energy(self) -> int:
        return decode_energy(
            self.energy.hot_water_low,
            self.energy.hot_water_mid,
            self.energy.hot_water_high,
        )

    @property
    def pool_energy(self) -> int:
        return decode_energy(
            self.energy.pool_low,
            self.energy.pool_mid,
            self.energy.pool_high,
        )

    @property
    def total_energy(self) -> int:
        return (
            self.heating_energy
            + self.hot_water_energy
            + self.pool_energy
        )

    @property
    def hc1_parallel_shift(self) -> int | None:
        return decode_optional_parallel_shift(
            self.heating.hc1_shift_raw
        )

    @property
    def hc2_parallel_shift(self) -> int | None:
        if self.heating.selected_circuit != 2:
            return None

        return decode_optional_parallel_shift(
            self.heating.selected_shift_raw
        )

    @property
    def smart_grid_mode(self) -> SmartGridMode | None:
        """Decode Smart Grid input state."""

        if not self.smart_grid_enabled:
            return None

        # Currently supported and tested firmware family
        if self.firmware_version != "L23.2":
            return None

        state = (
            self.inputs.hot_water_thermostat,
            self.inputs.pool_thermostat,
        )

        if any(type(value) is not bool for value in state):
            return None
        return SMART_GRID_MODES.get(state)
