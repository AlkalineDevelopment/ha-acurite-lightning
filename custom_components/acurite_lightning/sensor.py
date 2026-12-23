"""AcuRite measurements."""
from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfLength, UnitOfTemperature

from .entity import Reading

SENSORS = (
    SensorEntityDescription(key="today", name="Strikes today", icon="mdi:lightning-bolt",
                            state_class=SensorStateClass.TOTAL_INCREASING),
    SensorEntityDescription(key="counter", name="Sensor counter", icon="mdi:counter"),
    SensorEntityDescription(key="last", name="Last strike report", device_class=SensorDeviceClass.TIMESTAMP),
    SensorEntityDescription(key="distance", name="Estimated storm front",
                            device_class=SensorDeviceClass.DISTANCE, native_unit_of_measurement=UnitOfLength.MILES),
    SensorEntityDescription(key="temperature", name="Temperature",
                            device_class=SensorDeviceClass.TEMPERATURE, state_class=SensorStateClass.MEASUREMENT,
                            native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT, suggested_display_precision=1),
    SensorEntityDescription(key="humidity", name="Humidity", device_class=SensorDeviceClass.HUMIDITY,
                            state_class=SensorStateClass.MEASUREMENT, native_unit_of_measurement=PERCENTAGE),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Measurement(entry, description) for description in SENSORS)


class Measurement(Reading, SensorEntity):
    @property
    def native_value(self):
        return self.coordinator.data[self.entity_description.key]
