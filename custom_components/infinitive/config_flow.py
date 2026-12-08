"""Config flow for Infinitive."""

import logging

from aiohttp import ClientError
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_ZONE, DEFAULT_PORT, DEFAULT_ZONE, DOMAIN

_LOGGER = logging.getLogger(__name__)


async def _validate_connection(
    hass: HomeAssistant, host: str, port: int, zone: int
) -> None:
    """Check that the configured Infinitive endpoint responds."""
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            f"http://{host}:{port}/api/zone/{zone}/config", timeout=10
        ) as response:
            response.raise_for_status()
            # Infinitive returns JSON without setting Content-Type.
            data = await response.json(content_type=None)
    except (ClientError, TimeoutError, ValueError) as err:
        raise CannotConnect from err
    if not isinstance(data, dict) or "currentTemp" not in data:
        raise InvalidResponse


class CannotConnect(HomeAssistantError):
    """Error raised when the Infinitive API cannot be reached."""


class InvalidResponse(HomeAssistantError):
    """Error raised when Infinitive returns unexpected data."""


class InfinitiveConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Infinitive."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Configure the Infinitive host, port, and zone."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            zone = user_input[CONF_ZONE]
            try:
                await _validate_connection(self.hass, host, port, zone)
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidResponse:
                errors["base"] = "invalid_response"
            else:
                await self.async_set_unique_id(f"{host}:{port}:zone:{zone}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Infinitive ({host}, zone {zone})",
                    data={CONF_HOST: host, CONF_PORT: port, CONF_ZONE: zone},
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=65535)
                ),
                vol.Optional(CONF_ZONE, default=DEFAULT_ZONE): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=8)
                ),
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )

