"""Select controls (writes)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .catalog import Control
from .const import DOMAIN
from .entity import NimbusControlEntity


class NimbusSelect(NimbusControlEntity, SelectEntity):
    """Mode written to the energy manager."""

    def __init__(self, hub, control: Control) -> None:
        super().__init__(hub, control)
        self._attr_options = control.options or []

    @property
    def current_option(self) -> str | None:
        return self._value if self._value in self._attr_options else None

    async def async_select_option(self, option: str) -> None:
        if option == self._value:
            return
        await self._write(self.control.payloads[option], optimistic=option)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hass.data[DOMAIN][entry.entry_id].register_platform("select", async_add_entities, NimbusSelect)
