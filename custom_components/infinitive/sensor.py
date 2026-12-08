"""Shared equipment sensors for an Infinitive zone."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    CONF_HOST,
    CONF_PORT,
    UnitOfTemperature,
    UnitOfVolumeFlowRate,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_ZONE, DOMAIN
from .coordinator import InfinitiveCoordinator


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up shared equipment sensors on this zone's device."""
    coordinator: InfinitiveCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            InfinitiveModeSensor(coordinator, entry.data),
            InfinitiveFanRPMSensor(coordinator, entry.data),
            InfinitiveAirflowSensor(coordinator, entry.data),
            InfinitiveACCoilTemperatureSensor(coordinator, entry.data),
            InfinitiveACOutdoorTemperatureSensor(coordinator, entry.data),
            InfinitiveACStageSensor(coordinator, entry.data),
        ]
    )


class InfinitiveSensor(CoordinatorEntity[InfinitiveCoordinator], SensorEntity):
    """Base class for sensors attached to a zone device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator)
        host = entry_data[CONF_HOST]
        port = entry_data[CONF_PORT]
        zone = entry_data[CONF_ZONE]
        device_id = f"{host}:{port}:zone:{zone}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=f"Infinitive Zone {zone}",
            manufacturer="Carrier",
            model="Infinity system via Infinitive",
            configuration_url=f"http://{host}:{port}",
        )
        self._unique_id_prefix = device_id


class InfinitiveModeSensor(InfinitiveSensor):
    """Report the active equipment mode and stage."""

    _attr_name = "Mode"

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator, entry_data)
        self._attr_unique_id = f"{self._unique_id_prefix}:mode"

    @property
    def native_value(self) -> str | None:
        """Return the current AC stage or another active state."""
        heatpump = self.coordinator.data.get("_heatpump")
        if isinstance(heatpump, dict):
            stage = heatpump.get("stage")
            if isinstance(stage, int) and not isinstance(stage, bool):
                if stage > 0:
                    return f"AC Compressor Stage {stage}"

        airhandler = self.coordinator.data.get("_airhandler")
        if isinstance(airhandler, dict):
            if airhandler.get("elecHeat") is True:
                return "Electric Heat"

        zone_stage = self.coordinator.data.get("stage")
        zone_mode = self.coordinator.data.get("mode")
        if isinstance(zone_stage, int) and not isinstance(zone_stage, bool):
            if zone_stage > 0:
                if zone_mode == "cool":
                    return f"Cool Stage {zone_stage}"
                if zone_mode == "electric":
                    return f"Electric Heat Stage {zone_stage}"
                if zone_mode == "heatpump":
                    return f"AC Compressor Stage {zone_stage}"
                return f"Heat Stage {zone_stage}"

        if isinstance(airhandler, dict):
            rpm = airhandler.get("blowerRPM")
            if isinstance(rpm, (int, float)) and not isinstance(rpm, bool) and rpm > 0:
                return "Fan"

        if isinstance(heatpump, dict) and heatpump.get("stage") == 0:
            return "Idle"
        return None


class InfinitiveFanRPMSensor(InfinitiveSensor):
    """Report the shared air-handler blower speed."""

    _attr_name = "Fan RPM"
    _attr_native_unit_of_measurement = "rpm"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator, entry_data)
        self._attr_unique_id = f"{self._unique_id_prefix}:fan_rpm"

    @property
    def native_value(self) -> int | None:
        """Return blower RPM when Infinitive provides a numeric value."""
        airhandler = self.coordinator.data.get("_airhandler")
        if not isinstance(airhandler, dict):
            return None
        rpm = airhandler.get("blowerRPM")
        if isinstance(rpm, int) and not isinstance(rpm, bool):
            return rpm
        return None


class InfinitiveAirflowSensor(InfinitiveSensor):
    """Report air-handler airflow."""

    _attr_name = "Airflow"
    _attr_device_class = SensorDeviceClass.VOLUME_FLOW_RATE
    _attr_native_unit_of_measurement = UnitOfVolumeFlowRate.CUBIC_FEET_PER_MINUTE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator, entry_data)
        self._attr_unique_id = f"{self._unique_id_prefix}:airflow_cfm"

    @property
    def native_value(self) -> int | None:
        """Return CFM when Infinitive provides a numeric value."""
        return _number_from(self.coordinator.data.get("_airhandler"), "airFlowCFM")


class InfinitiveACCoilTemperatureSensor(InfinitiveSensor):
    """Report AC coil temperature."""

    _attr_name = "AC Coil Temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator, entry_data)
        self._attr_unique_id = f"{self._unique_id_prefix}:heat_pump_coil_temperature"

    @property
    def native_value(self) -> int | float | None:
        """Return the AC coil temperature reported by Infinitive."""
        return _number_from(self.coordinator.data.get("_heatpump"), "coilTemp")


class InfinitiveACOutdoorTemperatureSensor(InfinitiveSensor):
    """Report the AC equipment's outside temperature reading."""

    _attr_name = "AC Outdoor Temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator, entry_data)
        self._attr_unique_id = f"{self._unique_id_prefix}:heat_pump_outdoor_temperature"

    @property
    def native_value(self) -> int | float | None:
        """Return the outside temperature reported by the AC equipment."""
        return _number_from(self.coordinator.data.get("_heatpump"), "outsideTemp")


class InfinitiveACStageSensor(InfinitiveSensor):
    """Report the AC compressor stage as a numeric value."""

    _attr_name = "AC Compressor Stage"
    _attr_icon = "mdi:air-conditioner"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator, entry_data)
        self._attr_unique_id = f"{self._unique_id_prefix}:heat_pump_stage"

    @property
    def native_value(self) -> int | None:
        """Return the AC compressor stage when Infinitive provides an integer."""
        heatpump = self.coordinator.data.get("_heatpump")
        if not isinstance(heatpump, dict):
            return None
        stage = heatpump.get("stage")
        if isinstance(stage, int) and not isinstance(stage, bool):
            return stage
        return None


def _number_from(payload: object, key: str) -> int | float | None:
    """Return a numeric API field while rejecting booleans and malformed data."""
    if not isinstance(payload, dict):
        return None
    value = payload.get(key)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    return None
