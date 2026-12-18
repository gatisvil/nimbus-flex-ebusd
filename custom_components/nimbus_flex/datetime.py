"""Holiday end (write)."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.datetime import DateTimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .entity import NimbusControlEntity


class NimbusHolidayUntil(NimbusControlEntity, DateTimeEntity):
    """Setting a time switches holiday (away) on until then; the decoder reports the end."""

    @property
    def native_value(self) -> datetime | None:
        if not isinstance(self._value, str):
            return None
        try:
            local = datetime.strptime(self._value, "%d.%m.%Y %H:%M")
        except ValueError:
            return None
        return local.replace(tzinfo=dt_util.get_default_time_zone())

    async def async_set_value(self, value: datetime) -> None:
        local = dt_util.as_local(value)
        if local < dt_util.now() + timedelta(minutes=10):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="holiday_past")
        text = local.strftime("%d.%m.%Y %H:%M")
        if text == self._value:
            return
        payload = f"away;{local.minute};{local.hour};{local.day};{local.month};{local.year % 100};0"
        await self._write(payload, optimistic=text)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hass.data[DOMAIN][entry.entry_id].register_platform("datetime", async_add_entities, NimbusHolidayUntil)
