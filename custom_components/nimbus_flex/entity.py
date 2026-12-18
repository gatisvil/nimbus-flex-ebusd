"""Base entity and value parsing."""

from __future__ import annotations

from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, EntityCategory

from .catalog import (
    ACTIVE_ERRORS,
    DEVICES,
    EM_STATES,
    ERROR_HIST,
    HHMM,
    HOLIDAY,
    HP_STATE,
    QUIET_ACTIVE,
    VERSION,
    Control,
    Item,
)
from .const import DOMAIN, MANUFACTURER


def _ebusd_value(payload: dict[str, Any], field: str) -> Any:
    """Value of one field in an ebusd --mqttjson payload."""
    entry = payload.get(field)
    if isinstance(entry, dict):
        return entry.get("value")
    return entry


def _num(value: Any) -> Any:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def parse(item: Item, kind: str, field: str, payload: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """Return (value, extra attributes) for one source payload.

    The value is the native state for sensors, or True/False for binary sensors.
    None means unknown.
    """
    get = (lambda f: _ebusd_value(payload, f)) if kind == "e" else payload.get
    attrs: dict[str, Any] = {}

    if item.kind == HHMM:
        hour, minute = _num(get("hour")), _num(get("minute"))
        if hour is None or minute is None:
            return None, attrs
        return f"{int(hour):02d}:{int(minute):02d}", attrs

    if item.kind == VERSION:
        parts = [get(f) for f in ("major", "minor", "build")]
        if any(p is None for p in parts):
            return None, attrs
        return ".".join(str(p) for p in parts), attrs

    if item.kind == ERROR_HIST:
        code8, code16 = get("code8"), get("code16")
        code = code8 if code8 not in (None, "none") else code16
        if code in (None, "none"):
            code = "none"
        y, mo, d, h, mi = (get(f) for f in ("year", "month", "day", "hour", "minute"))
        if None not in (y, mo, d, h, mi):
            attrs["time"] = f"20{int(y):02d}-{int(mo):02d}-{int(d):02d} {int(h):02d}:{int(mi):02d}"
        return str(code), attrs

    if item.kind == HP_STATE:
        raw = _num(get(field))
        if raw is None or not 0 <= int(raw) < len(EM_STATES):
            return None, {"raw": raw}
        return EM_STATES[int(raw)], {"raw": int(raw)}

    if item.kind == ACTIVE_ERRORS:
        active = payload.get("aktivas") or []
        codes = [str(e.get("kods")) for e in active if isinstance(e, dict) and e.get("kods")]
        last = payload.get("pedeja")
        if isinstance(last, dict):
            attrs["last_code"] = last.get("kods")
            attrs["last_start"] = last.get("sakums")
            attrs["last_end"] = last.get("beigas")
            attrs["last_duration_s"] = last.get("ilgums_s")
        attrs["active"] = codes
        return (", ".join(codes) if codes else "none"), attrs

    if item.kind == HOLIDAY:
        raw = get(field)
        if not isinstance(raw, str) or len(raw) < 2:
            return None, attrs
        try:
            return int(raw[:2], 16) != 0, attrs
        except ValueError:
            return None, attrs

    if item.kind == QUIET_ACTIVE:
        lo = _num(get(field))
        if lo is None:
            return None, attrs
        attrs["dhw_boost"] = bool(int(lo) & 0x08)
        return bool(int(lo) & 0x02), attrs

    value = get(field)
    if item.platform == "binary_sensor":
        if value is None:
            return None, attrs
        return str(value).strip().lower() in item.on_values, attrs

    if item.enum is not None:
        if value is None:
            return None, attrs
        key = str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)
        return item.enum.get(key), attrs

    if item.unit is not None or item.state_class is not None:
        value = _num(value)
        if value is not None and value in item.invalid:
            value = None
    elif value is not None and not isinstance(value, (int, float, str)):
        value = str(value)
    return value, attrs


class NimbusEntity(Entity):
    """Entity fed by NimbusHub."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub: Any, item: Item) -> None:
        self.hub = hub
        self.item = item
        self._value: Any = None
        self._attrs: dict[str, Any] = {}
        self._attr_translation_key = item.key
        self._attr_unique_id = f"{hub.entry_id}_{item.key}"
        self._attr_entity_registry_enabled_default = item.enabled
        if item.diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if item.icon:
            self._attr_icon = item.icon
        dev = DEVICES[item.device]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{hub.entry_id}_{item.device}")},
            name=dev["name"],
            manufacturer=MANUFACTURER,
            model=dev["model"],
        )

    @property
    def available(self) -> bool:
        return self.hub.is_available(self.item)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self._attrs or None

    @callback
    def handle_payload(self, idx: int, payload: dict[str, Any]) -> None:
        kind, _sub, field = self.item.sources[idx]
        value, attrs = parse(self.item, kind, field, payload)
        for src, name in self.item.attrs:
            v = _ebusd_value(payload, src) if kind == "e" else payload.get(src)
            if v is not None:
                attrs[name] = v
        if value is None and len(self.item.sources) > 1 and self._value is not None:
            # a second source without a usable value must not blank a good one
            return
        self._value = value
        self._attrs = attrs
        self._update_native()
        if self.hass is not None and self.platform is not None:
            self.async_write_ha_state()

    def _update_native(self) -> None:
        raise NotImplementedError

    @callback
    def async_availability_changed(self) -> None:
        if self.hass is not None and self.platform is not None:
            self.async_write_ha_state()


class NimbusControlEntity(NimbusEntity):
    """Writable entity: reads its state like a sensor, writes through the hub."""

    def __init__(self, hub: Any, control: Control) -> None:
        super().__init__(hub, control.state or Item(f"{control.key}_state", control.name, ()))
        self.control = control
        self._attr_translation_key = control.key
        self._attr_unique_id = f"{hub.entry_id}_{control.key}"
        self._attr_entity_registry_enabled_default = True
        self._attr_entity_category = None
        self._attr_icon = control.icon
        dev = DEVICES[control.device]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{hub.entry_id}_{control.device}")},
            name=dev["name"],
            manufacturer=MANUFACTURER,
            model=dev["model"],
        )

    @property
    def available(self) -> bool:
        return self.hub.available.get("e", True) and self.hub.is_available(self.item)

    def _update_native(self) -> None:
        """Platforms read self._value directly."""

    async def _write(self, payload: str, optimistic: Any = None) -> None:
        await self.hub.async_write(self.control, payload)
        if optimistic is not None:
            self._value = optimistic
            self._update_native()
            self.async_write_ha_state()
