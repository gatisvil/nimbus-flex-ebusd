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
        # the decoder reports the end again only with the next 2071 broadcast
        until = self.hub.entities.get("set_holiday_until_state")
        if until is not None and until.hass is not None:
            until.clear_value()


class NimbusSyncClock(NimbusControlEntity, ButtonEntity):
    """Sends the Home Assistant time to Sensys at the next full minute."""

    async def async_press(self) -> None:
        await self.hub.clock.async_request()


def _factory(hub, control):
    return NimbusSyncClock(hub, control) if control.key == "sync_clock" else NimbusEndHoliday(hub, control)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hass.data[DOMAIN][entry.entry_id].register_platform("button", async_add_entities, _factory)
