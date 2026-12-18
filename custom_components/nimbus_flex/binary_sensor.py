"""Binary sensors."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .catalog import Item
from .const import DOMAIN
from .entity import NimbusEntity


class NimbusBinarySensor(NimbusEntity, BinarySensorEntity):
    """Binary sensor fed by MQTT."""

    def __init__(self, hub, item: Item) -> None:
        super().__init__(hub, item)
        if item.device_class:
            self._attr_device_class = BinarySensorDeviceClass(item.device_class)

    def _update_native(self) -> None:
        self._attr_is_on = self._value


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hub = hass.data[DOMAIN][entry.entry_id]
    hub.register_platform("binary_sensor", async_add_entities, NimbusBinarySensor)
