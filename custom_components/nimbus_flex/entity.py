"""Base entity and value parsing."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, EntityCategory
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.util import dt as dt_util

from .catalog import (
    ACTIVE_ERRORS,
    DEVICES,
    EM_STATES,
    ERROR_HIST,
    HHMM,
    HOLIDAY,
    HP_STATE,
    QUIET_ACTIVE,
    SCHEDULE,
    VERSION,
    Control,
    Item,
)
from . import const
from .const import DOMAIN, MANUFACTURER

_LOGGER = logging.getLogger(__name__)
_NOTHING = object()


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

    if item.kind == SCHEDULE:
        # decoder copy of a weekly program (2051): day "0" = Sunday, 48 half-hour bits, 1 = comfort
        week = get(field)
        if not isinstance(week, dict):
            return None, attrs
        now = dt_util.now()
        bits = week.get(str(now.isoweekday() % 7))
        if not isinstance(bits, str) or len(bits) < 48:
            return None, attrs
        return ("comfort" if bits[now.hour * 2 + now.minute // 30] == "1" else "eco"), attrs

    if item.kind == QUIET_ACTIVE:
        lo = _num(get(field))
        if lo is None:
            return None, attrs
        attrs["dhw_boost"] = bool(int(lo) & 0x08)
        return bool(int(lo) & 0x02), attrs

    value = get(field)
    if value is None and item.null_as is not None:
        return item.null_as, attrs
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
            translation_key=item.device,
            manufacturer=MANUFACTURER,
            model=dev["model"],
        )

    @property
    def available(self) -> bool:
        return self.hub.is_available(self.item)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self._attrs or None

    async def async_added_to_hass(self) -> None:
        if self.item.kind == SCHEDULE:
            # the level changes on the half hour without a new MQTT message
            self.async_on_remove(
                async_track_time_change(self.hass, self._async_refresh, minute=(0, 30), second=1)
            )

    @callback
    def _async_refresh(self, _now: Any) -> None:
        for idx, (kind, sub, _field) in enumerate(self.item.sources):
            payload = self.hub.last_payloads.get(self.hub.topic(kind, sub))
            if payload is not None:
                self.handle_payload(idx, payload)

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
        self._value = self._incoming(value)
        self._attrs = attrs
        self._update_native()
        if self.hass is not None and self.platform is not None:
            self.async_write_ha_state()

    def _incoming(self, value: Any) -> Any:
        """Hook for control entities: the value to show for a newly reported one."""
        return value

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
            translation_key=control.device,
            manufacturer=MANUFACTURER,
            model=dev["model"],
        )

    @property
    def available(self) -> bool:
        return self.hub.available.get("e", True) and self.hub.is_available(self.item)

    def _update_native(self) -> None:
        """Platforms read self._value directly."""

    # A write shows the requested value at once. It is confirmed when the energy manager
    # reports that value; otherwise it is resent once, and if still not confirmed the
    # entity goes back to the reported value. ebusd itself gives no usable answer: it
    # echoes the requested value even when the write failed on the bus.

    def _init_confirm(self) -> None:
        self._real: Any = None
        self._expect: Any = _NOTHING
        self._payload: str | None = None
        self._attempt = 0
        self._cancel_timer: CALLBACK_TYPE | None = None

    def _incoming(self, value: Any) -> Any:
        if not hasattr(self, "_expect"):
            self._init_confirm()
        self._real = value
        if self._expect is _NOTHING:
            return value
        if _same(value, self._expect):
            _LOGGER.debug("%s confirmed: %s", self.control.write, value)
            self._clear_pending()
            return value
        return self._expect  # an older value; keep showing the requested one for now

    def _clear_pending(self) -> None:
        self._expect = _NOTHING
        self._payload = None
        self._attempt = 0
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None

    @callback
    def clear_value(self) -> None:
        """Forget the shown value (used after ending holiday)."""
        self._value = None
        self._update_native()
        self.async_write_ha_state()

    async def async_will_remove_from_hass(self) -> None:
        if hasattr(self, "_expect"):
            self._clear_pending()

    async def _write(self, payload: str, optimistic: Any = None) -> None:
        if not hasattr(self, "_expect"):
            self._init_confirm()
        await self.hub.async_write(self.control, payload)
        self._clear_pending()
        if optimistic is None:
            return
        if self.control.confirm and self.control.state is not None and self.control.state.sources:
            self._expect = optimistic
            self._payload = payload
            self._attempt = 1
            self._cancel_timer = async_call_later(self.hass, const.WRITE_CONFIRM_TIMEOUT, self._on_timeout)
        self._value = optimistic
        self._update_native()
        self.async_write_ha_state()

    @callback
    def _on_timeout(self, _now: Any) -> None:
        self._cancel_timer = None
        if self._expect is _NOTHING or self._payload is None:
            return
        if self._attempt == 1:
            _LOGGER.info("%s = %s not confirmed, sending once more", self.control.write, self._payload)
            self._attempt = 2
            self.hass.async_create_task(self.hub.async_resend(self.control, self._payload))
            self._cancel_timer = async_call_later(self.hass, const.WRITE_CONFIRM_TIMEOUT, self._on_timeout)
            return
        _LOGGER.warning(
            "%s = %s was not confirmed by the energy manager; showing the reported value again",
            self.control.write,
            self._payload,
        )
        self._clear_pending()
        self._value = self._real
        self._update_native()
        self.async_write_ha_state()


def _same(reported: Any, requested: Any) -> bool:
    if isinstance(reported, (int, float)) and isinstance(requested, (int, float)):
        return abs(float(reported) - float(requested)) < 0.01
    return reported == requested
