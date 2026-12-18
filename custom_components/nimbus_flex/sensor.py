"""Sensors."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .catalog import Item
from .const import DOMAIN
from .entity import NimbusEntity


class NimbusSensor(NimbusEntity, SensorEntity):
    """Sensor fed by MQTT."""

    def __init__(self, hub, item: Item) -> None:
        super().__init__(hub, item)
        if item.device_class:
            self._attr_device_class = SensorDeviceClass(item.device_class)
        if item.state_class:
            self._attr_state_class = SensorStateClass(item.state_class)
        self._attr_native_unit_of_measurement = item.unit
        self._attr_suggested_display_precision = item.precision
        if item.device_class == "enum":
            self._attr_options = item.options

    def _update_native(self) -> None:
        self._attr_native_value = self._value


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hub = hass.data[DOMAIN][entry.entry_id]
    hub.register_platform("sensor", async_add_entities, NimbusSensor)
