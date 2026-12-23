"""Select a receiver, then pair by radio ID and channel."""
from homeassistant.config_entries import ConfigFlow
try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from .api import DEFAULT_URL, DOMAIN, fetch, normalize


class AcuRiteFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        return await self._receiver("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return await self._receiver("reconfigure", user_input)

    async def _receiver(self, step, user_input):
        entry = self._get_reconfigure_entry() if step == "reconfigure" else None
        default = entry.data["url"] if entry else DEFAULT_URL
        errors = {}
        if user_input is not None:
            default = user_input["url"]
            try:
                self._url = normalize(default)
                devices = await fetch(self.hass, self._url)
            except ValueError:
                errors["url"] = "invalid_url"
            except ConnectionError:
                errors["base"] = "cannot_connect"
            else:
                if not devices:
                    errors["base"] = "no_sensor"
                elif entry:
                    if entry.unique_id in devices:
                        return self.async_update_reload_and_abort(entry, data_updates={"url": self._url})
                    errors["base"] = "wrong_sensor"
                else:
                    self._choices = {key: f"06045M · {key}" for key in sorted(devices)}
                    return await self.async_step_device()
        return self.async_show_form(
            step_id=step, errors=errors,
            data_schema=vol.Schema({vol.Required("url", default=default): str}),
        )

    async def async_step_device(self, user_input=None):
        if user_input is not None:
            key = user_input["detector"]
            await self.async_set_unique_id(key)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=f"AcuRite {key}", data={"url": self._url})
        return self.async_show_form(
            step_id="device",
            data_schema=vol.Schema({
                vol.Required("detector", default=next(iter(self._choices))): vol.In(self._choices)
            }),
        )
