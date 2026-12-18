"""Time controls (writes)."""

from __future__ import annotations

from datetime import time as dt_time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import NimbusControlEntity


def _parse(value: object) -> dt_time | None:
    if not isinstance(value, str) or len(value) < 4 or ":" not in value:
        return None
    try:
        hour, minute = (int(p) for p in value.split(":")[:2])
        return dt_time(hour, minute)
    except ValueError:
        return None


class NimbusTime(NimbusControlEntity, TimeEntity):
    """Clock time written to the energy manager (minutes in Sensys steps)."""

    @property
    def native_value(self) -> dt_time | None:
        return _parse(self._value)

    async def async_set_value(self, value: dt_time) -> None:
        step = self.control.minute_step
        minute = value.minute // step * step
        text = f"{value.hour:02d}:{minute:02d}"
        if text == self._value:
            return
        await self._write(f"{minute};{value.hour}", optimistic=text)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hass.data[DOMAIN][entry.entry_id].register_platform("time", async_add_entities, NimbusTime)
