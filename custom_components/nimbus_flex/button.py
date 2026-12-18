"""End holiday (write)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import NimbusControlEntity


class NimbusEndHoliday(NimbusControlEntity, ButtonEntity):
    """Sends 'home' (2071 all zero), like Sensys does when holiday is cancelled."""

    async def async_press(self) -> None:
        await self._write("home;0;0;0;0;0;0")


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hass.data[DOMAIN][entry.entry_id].register_platform("button", async_add_entities, NimbusEndHoliday)
