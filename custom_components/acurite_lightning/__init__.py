"""AcuRite Lightning integration."""
from datetime import timedelta
import logging

from homeassistant.const import Platform
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import DOMAIN, fetch

PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)


async def async_setup_entry(hass, entry):
    async def update():
        try:
            devices = await fetch(hass, entry.data["url"])
        except ConnectionError as exc:
            raise UpdateFailed("Receiver unreachable") from exc
        if entry.unique_id not in devices:
            raise UpdateFailed("No fresh packets from this detector")
        return devices[entry.unique_id]

    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), config_entry=entry,
        name=f"{DOMAIN}_{entry.unique_id}", update_method=update,
        update_interval=timedelta(seconds=8), always_update=False,
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
