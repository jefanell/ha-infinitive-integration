"""Climate entity for an Infinitive zone."""

from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature
from homeassistant.components.climate.const import HVACMode
from homeassistant.const import ATTR_TEMPERATURE, CONF_HOST, CONF_PORT, UnitOfTemperature
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import API_MODE_TO_HA, CONF_ZONE, DOMAIN
from .coordinator import InfinitiveCoordinator

_HA_MODE_TO_API = {value: key for key, value in API_MODE_TO_HA.items()}


def _api_setpoint(value) -> int:
    """Convert Home Assistant's possibly fractional temperature to API units.

    Infinitive decodes setpoints as unsigned integer degrees; JSON decimals
    cause its endpoint to reject the entire request with HTTP 400.
    """
    return int(round(float(value)))


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up the Infinitive climate entity."""
    coordinator: InfinitiveCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([InfinitiveClimate(coordinator, entry.data)])


class InfinitiveClimate(CoordinatorEntity[InfinitiveCoordinator], ClimateEntity):
    """Represent one Carrier Infinity thermostat zone."""

    _attr_has_entity_name = True
    _attr_name = "Thermostat"
    _attr_native_temperature_unit = UnitOfTemperature.FAHRENHEIT
    _attr_hvac_modes = [
        HVACMode.OFF,
        HVACMode.HEAT,
        HVACMode.COOL,
        HVACMode.AUTO,
    ]
    _attr_fan_modes = ["auto", "low", "med", "high"]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
        | ClimateEntityFeature.FAN_MODE
    )
    _attr_min_temp = 50
    _attr_max_temp = 90
    _attr_target_temperature_step = 1

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator)
        host = entry_data[CONF_HOST]
        port = entry_data[CONF_PORT]
        zone = entry_data[CONF_ZONE]
        self._attr_unique_id = f"{host}:{port}:zone:{zone}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}:{port}:zone:{zone}")},
            name=f"Infinitive Zone {zone}",
            manufacturer="Carrier",
            model="Infinity system via Infinitive",
            configuration_url=f"http://{host}:{port}",
        )

    @property
    def native_current_temperature(self):
        """Return the zone temperature in Fahrenheit."""
        return self.coordinator.data.get("currentTemp")

    @property
    def current_humidity(self):
        """Return the zone humidity."""
        return self.coordinator.data.get("currentHumidity")

    @property
    def hvac_mode(self):
        """Return the current operating mode."""
        mode = self.coordinator.data.get("mode")
        return API_MODE_TO_HA.get(str(mode), HVACMode.OFF)

    @property
    def fan_mode(self):
        """Return the current fan mode."""
        return self.coordinator.data.get("fanMode")

    @property
    def native_target_temperature_low(self):
        """Return the heat setpoint."""
        return self.coordinator.data.get("heatSetpoint")

    @property
    def native_target_temperature_high(self):
        """Return the cool setpoint."""
        return self.coordinator.data.get("coolSetpoint")

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set the thermostat operating mode."""
        await self.coordinator.async_set_config(
            {"mode": _HA_MODE_TO_API[hvac_mode]}
        )

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """Set the thermostat fan mode."""
        await self.coordinator.async_set_config({"fanMode": fan_mode})

    async def async_set_temperature(self, **kwargs) -> None:
        """Set heating and/or cooling setpoints."""
        values: dict[str, object] = {}
        if "target_temp_low" in kwargs:
            values["heatSetpoint"] = _api_setpoint(kwargs["target_temp_low"])
        if "target_temp_high" in kwargs:
            values["coolSetpoint"] = _api_setpoint(kwargs["target_temp_high"])
        if ATTR_TEMPERATURE in kwargs:
            mode = self.hvac_mode
            setpoint = _api_setpoint(kwargs[ATTR_TEMPERATURE])
            if mode == HVACMode.HEAT:
                values["heatSetpoint"] = setpoint
            elif mode == HVACMode.COOL:
                values["coolSetpoint"] = setpoint
            elif mode == HVACMode.AUTO:
                current = self.native_current_temperature
                if current is None or setpoint <= current:
                    values["heatSetpoint"] = setpoint
                else:
                    values["coolSetpoint"] = setpoint
        if values:
            await self.coordinator.async_set_config(values)
