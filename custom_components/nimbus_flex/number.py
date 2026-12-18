"""Number controls (writes)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .catalog import Control
from .const import DOMAIN
from .entity import NimbusControlEntity


class NimbusNumber(NimbusControlEntity, NumberEntity):
    """Setpoint written to the energy manager."""

    _attr_mode = NumberMode.BOX

    def __init__(self, hub, control: Control) -> None:
        super().__init__(hub, control)
        self._attr_native_step = control.step
        self._attr_native_unit_of_measurement = control.unit

    def _limit(self, name: str, default: float) -> float:
        reported = self._attrs.get(name) if self.control.reported_limits else None
        if isinstance(reported, (int, float)) and not isinstance(reported, bool):
            return max(default, reported) if name == "min" else min(default, reported)
        return default

    @property
    def native_min_value(self) -> float:
        return self._limit("min", self.control.min)

    @property
    def native_max_value(self) -> float:
        return self._limit("max", self.control.max)

    @property
    def native_value(self) -> float | None:
        return self._value

    async def async_set_native_value(self, value: float) -> None:
        step = self.control.step
        value = round(round(value / step) * step, 2)
        if not self.native_min_value <= value <= self.native_max_value:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="out_of_range",
                translation_placeholders={
                    "min": str(self.native_min_value),
                    "max": str(self.native_max_value),
                },
            )
        if self._value is not None and abs(self._value - value) < step / 2:
            return
        payload = str(int(value)) if float(step).is_integer() else str(value)
        await self._write(payload, optimistic=value)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    hass.data[DOMAIN][entry.entry_id].register_platform("number", async_add_entities, NimbusNumber)
