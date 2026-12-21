"""MQTT hub: subscribes to ebusd and decoder topics and feeds the entities."""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import Callable
import json
import logging
import time
from typing import TYPE_CHECKING, Any

from homeassistant.components import mqtt
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_call_later

from . import const
from .catalog import CONTROLS, ITEMS, SCHEDULE_CONTROL, Control, Item
from .clock import ClockSync
from .schedule import PROGRAMS
from .schedule import plan as schedule_plan
from .const import DOMAIN, WRITE_MAX_PER_HOUR, WRITE_MIN_INTERVAL

if TYPE_CHECKING:
    from .entity import NimbusEntity

_LOGGER = logging.getLogger(__name__)

EBUSD = "e"
DECODER = "b"


class NimbusHub:
    """Routes MQTT messages to catalogue entities, creating them on first sight."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        ebusd_prefix: str,
        decoder_prefix: str,
        zones: int,
        writes: bool = False,
        clock_sync: bool = False,
    ) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.ebusd_prefix = ebusd_prefix.strip("/")
        self.decoder_prefix = decoder_prefix.strip("/")
        self.zones = zones
        self.writes = writes
        self.controls: list[Control] = []
        self.clock: ClockSync | None = None
        self._write_log: dict[str, deque[float]] = {}
        self._write_lock = asyncio.Lock()
        self._last_publish = -1e9
        self.entities: dict[str, NimbusEntity] = {}
        self.adders: dict[str, Callable[[list[Any]], None]] = {}
        self.factories: dict[str, Callable[[NimbusHub, Item], NimbusEntity]] = {}
        self.available: dict[str, bool] = {EBUSD: True, DECODER: True}
        self.last_payloads: dict[str, Any] = {}
        self._unsubs: list[Callable[[], None]] = []
        self._timers: set[Callable[[], None]] = set()
        # full topic -> [(item, source index)]
        self._routes: dict[str, list[tuple[Item, int]]] = {}
        for item in ITEMS:
            if item.zone is not None and item.zone > zones:
                continue
            for idx, (kind, sub, _field) in enumerate(item.sources):
                self._routes.setdefault(self.topic(kind, sub), []).append((item, idx))
        if writes:
            for control in CONTROLS:
                if control.zone is not None and control.zone > zones:
                    continue
                self.controls.append(control)
                if control.key == "sync_clock":
                    self.clock = ClockSync(self, control, clock_sync)
                if control.state is None:
                    continue
                for idx, (kind, sub, _field) in enumerate(control.state.sources):
                    self._routes.setdefault(self.topic(kind, sub), []).append((control.state, idx))

    def topic(self, kind: str, sub: str) -> str:
        """Full MQTT topic for a catalogue source."""
        prefix = self.ebusd_prefix if kind == EBUSD else self.decoder_prefix
        return f"{prefix}/{sub}"

    def register_platform(
        self,
        platform: str,
        add_entities: Callable[[list[Any]], None],
        factory: Callable[[NimbusHub, Item], NimbusEntity],
    ) -> None:
        """Called by each platform during setup."""
        self.adders[platform] = add_entities
        self.factories[platform] = factory

    def add_controls(self) -> None:
        """Create the control entities (writes enabled) right away."""
        new: dict[str, list[NimbusEntity]] = {}
        for control in self.controls:
            factory = self.factories.get(control.platform)
            if factory is None:
                continue
            entity = factory(self, control)
            self.entities[control.state.key if control.state else control.key] = entity
            new.setdefault(control.platform, []).append(entity)
        for platform, entities in new.items():
            self.adders[platform](entities)

    def check_write_allowed(self, control: Control, count: int = 1) -> None:
        """Raise HomeAssistantError when writes are off or the rate limit is reached."""
        if not self.writes:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="writes_disabled")
        now = time.monotonic()
        log = self._write_log.setdefault(control.write, deque())
        while log and now - log[0] > 3600:
            log.popleft()
        if log and now - log[-1] < WRITE_MIN_INTERVAL:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_too_soon",
                translation_placeholders={"seconds": str(WRITE_MIN_INTERVAL)},
            )
        limit = control.max_per_hour or WRITE_MAX_PER_HOUR
        if len(log) + count > limit:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_limit",
                translation_placeholders={"count": str(limit)},
            )

    async def async_write(self, control: Control, payload: str, checked: bool = False) -> None:
        """Send one write to ebusd, with rate limits. Raises HomeAssistantError when refused."""
        if not checked:
            self.check_write_allowed(control)
        self._write_log.setdefault(control.write, deque()).append(time.monotonic())
        await self._publish(control.write, payload, 1)
        self._schedule_read_back(control)

    def _schedule_read_back(self, control: Control) -> None:
        if control.read_back is None:
            return

        async def _read(_now: Any) -> None:
            _LOGGER.debug("Reading back %s", control.write)
            await mqtt.async_publish(self.hass, f"{self.ebusd_prefix}/{control.write}/get", "", qos=0, retain=False)

        cancel: Callable[[], None] | None = None

        async def _fire(now: Any) -> None:
            self._timers.discard(cancel)
            await _read(now)

        cancel = async_call_later(self.hass, control.read_back, _fire)
        self._timers.add(cancel)

    async def async_sync_schedule(
        self, program: str, ha_schedule: dict[str, Any], dry_run: bool = False
    ) -> dict[str, Any]:
        """Send the half-days of a weekly program that differ from a Home Assistant schedule."""
        prog, sub, zone = PROGRAMS[program]
        if zone is not None and zone > self.zones:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="schedule_zone")
        current = (self.last_payloads.get(self.topic(DECODER, sub)) or {}).get("nedela")
        if not isinstance(current, dict) or any(
            not isinstance(current.get(str(d)), str) or len(current[str(d)]) != 48 for d in range(7)
        ):
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="schedule_unknown")
        result = schedule_plan(program, ha_schedule, current)
        if result.too_many_blocks:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="schedule_blocks",
                translation_placeholders={"days": ", ".join(result.too_many_blocks)},
            )
        out = result.as_dict()
        out["sent"] = False
        if dry_run or not result.payloads:
            return out
        control = SCHEDULE_CONTROL
        self.check_write_allowed(control, len(result.payloads))
        for payload in result.payloads:
            self._write_log.setdefault(control.write, deque()).append(time.monotonic())
            await self._publish(control.write, payload, 1, gap=const.SCHEDULE_GAP)
        out["sent"] = True
        return out

    async def async_resend(self, control: Control, payload: str) -> None:
        """The single resend of a write the energy manager did not confirm."""
        self._write_log.setdefault(control.write, deque()).append(time.monotonic())
        await self._publish(control.write, payload, 2)
        self._schedule_read_back(control)

    async def _publish(self, write: str, payload: str, attempt: int, gap: float | None = None) -> None:
        topic = f"{self.ebusd_prefix}/{write}/set"
        async with self._write_lock:
            wait = (const.WRITE_GAP if gap is None else gap) - (time.monotonic() - self._last_publish)
            if wait > 0:
                await asyncio.sleep(wait)
            _LOGGER.info("Writing %s = %s (attempt %s)", write, payload, attempt)
            await mqtt.async_publish(self.hass, topic, payload, qos=0, retain=False)
            self._last_publish = time.monotonic()

    async def async_start(self) -> None:
        """Subscribe to the topics."""
        subs = {
            f"{self.ebusd_prefix}/+/+": self._on_message,
            f"{self.decoder_prefix}/#": self._on_message,
            f"{self.ebusd_prefix}/global/running": self._on_ebusd_running,
            f"{self.decoder_prefix}/status": self._on_decoder_status,
        }
        for topic, cb in subs.items():
            self._unsubs.append(await mqtt.async_subscribe(self.hass, topic, cb, qos=0))
        if self.clock is not None:
            self.clock.start()

    @callback
    def async_stop(self) -> None:
        """Unsubscribe."""
        while self._unsubs:
            self._unsubs.pop()()
        while self._timers:
            self._timers.pop()()
        if self.clock is not None:
            self.clock.stop()

    @callback
    def _on_ebusd_running(self, msg: mqtt.ReceiveMessage) -> None:
        self._set_available(EBUSD, str(msg.payload).strip().lower() not in ("false", "0", "off"))

    @callback
    def _on_decoder_status(self, msg: mqtt.ReceiveMessage) -> None:
        self._set_available(DECODER, str(msg.payload).strip().lower() != "offline")

    @callback
    def _set_available(self, kind: str, value: bool) -> None:
        if self.available.get(kind) == value:
            return
        self.available[kind] = value
        for entity in self.entities.values():
            entity.async_availability_changed()

    def is_available(self, item: Item) -> bool:
        """An entity is available while every source it uses reports online."""
        return all(self.available.get(kind, True) for kind, _s, _f in item.sources)

    @callback
    def _on_message(self, msg: mqtt.ReceiveMessage) -> None:
        routes = self._routes.get(msg.topic)
        if not routes:
            return
        try:
            payload = json.loads(msg.payload)
        except (TypeError, ValueError):
            _LOGGER.debug("Ignoring non-JSON payload on %s", msg.topic)
            return
        if not isinstance(payload, dict):
            if not msg.topic.startswith(f"{self.ebusd_prefix}/global/"):
                return
            payload = {"value": payload}  # ebusd status values are plain, not JSON objects
        self.last_payloads[msg.topic] = payload
        new: dict[str, list[NimbusEntity]] = {}
        for item, idx in routes:
            entity = self.entities.get(item.key)
            if entity is None:
                factory = self.factories.get(item.platform)
                if factory is None:
                    continue
                entity = factory(self, item)
                self.entities[item.key] = entity
                new.setdefault(item.platform, []).append(entity)
            entity.handle_payload(idx, payload)
        for platform, entities in new.items():
            self.adders[platform](entities)
