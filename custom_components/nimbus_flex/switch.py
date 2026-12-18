"""Switch controls (writes)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import NimbusControlEntity


class NimbusSwitch(NimbusControlEntity, SwitchEntity):
    """On/off setting written to the energy manager."""

    @property
    def is_on(self) -> bool | None:
        return self._value

    async def async_turn_on(self, **kwargs: Any) -> None:
        if self._value is not True:
            await self._write("on", optimistic=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self._value is not False:
            await self._write("off", optimistic=False)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hass.data[DOMAIN][entry.entry_id].register_platform("switch", async_add_entities, NimbusSwitch)
