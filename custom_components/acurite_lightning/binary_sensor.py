"""Diagnostic indicators reported by the detector."""
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory

from .entity import Reading

FLAGS = (
    BinarySensorEntityDescription(key="low_battery", name="Low battery",
        device_class=BinarySensorDeviceClass.BATTERY, entity_category=EntityCategory.DIAGNOSTIC),
    BinarySensorEntityDescription(key="interference", name="Interference",
        device_class=BinarySensorDeviceClass.PROBLEM, entity_category=EntityCategory.DIAGNOSTIC),
    BinarySensorEntityDescription(key="active", name="Active scanning", icon="mdi:radar",
        entity_category=EntityCategory.DIAGNOSTIC),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Indicator(entry, description) for description in FLAGS)


class Indicator(Reading, BinarySensorEntity):
    @property
    def is_on(self):
        return self.coordinator.data[self.entity_description.key]
