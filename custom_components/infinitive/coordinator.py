"""Poll and control Infinitive's local HTTP API."""

from datetime import timedelta
import logging

from aiohttp import ClientError
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import UPDATE_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)


class InfinitiveCoordinator(DataUpdateCoordinator[dict[str, object]]):
    """Coordinate data updates from the Infinitive API."""

    def __init__(self, hass: HomeAssistant, host: str, port: int, zone: int) -> None:
        self.host = host
        self.port = port
        self.zone = zone
        self.base_url = f"http://{host}:{port}"
        self.session = async_get_clientsession(hass)
        self._consecutive_failures = 0
        super().__init__(
            hass,
            _LOGGER,
            name=f"Infinitive {host} zone {zone}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )

    async def _async_update_data(self) -> dict[str, object]:
        """Fetch zone data and shared air-handler / AC readings."""
        try:
            async with self.session.get(
                f"{self.base_url}/api/zone/{self.zone}/config",
                timeout=10,
                allow_redirects=False,
            ) as response:
                response.raise_for_status()
                # Infinitive returns JSON without setting Content-Type.
                payload = await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            return self._last_good_or_fail(f"Cannot read Infinitive API: {err}")

        required_keys = {
            "currentTemp",
            "mode",
            "fanMode",
            "heatSetpoint",
            "coolSetpoint",
        }
        if not isinstance(payload, dict) or not required_keys.issubset(payload):
            return self._last_good_or_fail(
                "Infinitive returned an invalid zone response"
            )

        self._consecutive_failures = 0
        result = dict(payload)
        # These readings describe shared equipment, so each zone coordinator
        # fetches the same endpoints and exposes them on its zone device.
        result["_airhandler"] = await self._async_get_optional_json("/api/airhandler")
        result["_heatpump"] = await self._async_get_optional_json("/api/heatpump")
        return result

    async def _async_get_optional_json(self, path: str) -> dict[str, object] | None:
        """Fetch optional shared equipment data without taking a zone offline."""
        try:
            async with self.session.get(
                f"{self.base_url}{path}", timeout=10, allow_redirects=False
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            _LOGGER.debug("Cannot read optional Infinitive endpoint %s: %s", path, err)
            return None

        if not isinstance(payload, dict):
            _LOGGER.debug("Infinitive returned invalid data from %s", path)
            return None
        return payload

    def _last_good_or_fail(self, reason: str) -> dict[str, object]:
        """Keep entities available through brief upstream read failures."""
        self._consecutive_failures += 1
        if self.data is not None and self._consecutive_failures < 3:
            if self._consecutive_failures == 1:
                _LOGGER.warning(
                    "%s for zone %s; keeping the last valid reading",
                    reason,
                    self.zone,
                )
            return self.data
        raise UpdateFailed(reason)

    async def async_set_config(self, values: dict[str, object]) -> None:
        """Send a partial zone configuration update."""
        try:
            async with self.session.put(
                f"{self.base_url}/api/zone/{self.zone}/config",
                json=values,
                timeout=10,
                allow_redirects=False,
            ) as response:
                response.raise_for_status()
        except (ClientError, TimeoutError) as err:
            raise HomeAssistantError(f"Cannot update Infinitive: {err}") from err
        await self.async_request_refresh()
