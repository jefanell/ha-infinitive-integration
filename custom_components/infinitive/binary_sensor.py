"""Binary sensors for shared Infinitive equipment."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_ZONE, DOMAIN
from .coordinator import InfinitiveCoordinator


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up shared equipment status sensors for this zone."""
    coordinator: InfinitiveCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([InfinitiveAuxiliaryHeatSensor(coordinator, entry.data)])


class InfinitiveAuxiliaryHeatSensor(
    CoordinatorEntity[InfinitiveCoordinator], BinarySensorEntity
):
    """Report whether the air handler's electric auxiliary heat is active."""

    _attr_has_entity_name = True
    _attr_name = "Auxiliary Heat"
    _attr_icon = "mdi:radiator"

    def __init__(self, coordinator: InfinitiveCoordinator, entry_data) -> None:
        super().__init__(coordinator)
        host = entry_data[CONF_HOST]
        port = entry_data[CONF_PORT]
        zone = entry_data[CONF_ZONE]
        device_id = f"{host}:{port}:zone:{zone}"
        self._attr_unique_id = f"{device_id}:auxiliary_heat"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=f"Infinitive Zone {zone}",
            manufacturer="Carrier",
            model="Infinity system via Infinitive",
            configuration_url=f"http://{host}:{port}",
        )

    @property
    def is_on(self) -> bool | None:
        """Return the electric heat state when Infinitive reports it."""
        airhandler = self.coordinator.data.get("_airhandler")
        if not isinstance(airhandler, dict):
            return None
        value = airhandler.get("elecHeat")
        if isinstance(value, bool):
            return value
        return None
