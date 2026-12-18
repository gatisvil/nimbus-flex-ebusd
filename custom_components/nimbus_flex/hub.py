"""MQTT hub: subscribes to ebusd and decoder topics and feeds the entities."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
import json
import logging
import time
from typing import TYPE_CHECKING, Any

from homeassistant.components import mqtt
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later

from .catalog import CONTROLS, ITEMS, Control, Item
from .const import DOMAIN, WRITE_MAX_PER_HOUR, WRITE_MIN_INTERVAL, WRITE_RETRY_DELAY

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
    ) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.ebusd_prefix = ebusd_prefix.strip("/")
        self.decoder_prefix = decoder_prefix.strip("/")
        self.zones = zones
        self.writes = writes
        self.controls: list[Control] = []
        self._write_log: dict[str, deque[float]] = {}
        # result topic -> (write topic, payload, attempt)
        self._pending: dict[str, tuple[str, str, int]] = {}
        self.entities: dict[str, NimbusEntity] = {}
        self.adders: dict[str, Callable[[list[Any]], None]] = {}
        self.factories: dict[str, Callable[[NimbusHub, Item], NimbusEntity]] = {}
        self.available: dict[str, bool] = {EBUSD: True, DECODER: True}
        self.last_payloads: dict[str, Any] = {}
        self._unsubs: list[Callable[[], None]] = []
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

    async def async_write(self, control: Control, payload: str) -> None:
        """Send one write to ebusd, with rate limits. Raises HomeAssistantError when refused."""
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
        if len(log) >= WRITE_MAX_PER_HOUR:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_limit",
                translation_placeholders={"count": str(WRITE_MAX_PER_HOUR)},
            )
        log.append(now)
        await self._publish(control.write, payload, 1)

    async def _publish(self, write: str, payload: str, attempt: int) -> None:
        topic = f"{self.ebusd_prefix}/{write}"
        self._pending[topic] = (write, payload, attempt)
        _LOGGER.info("Writing %s = %s (attempt %s)", write, payload, attempt)
        await mqtt.async_publish(self.hass, f"{topic}/set", payload, qos=0, retain=False)

    @callback
    def _check_write_result(self, topic: str, raw: Any) -> None:
        """ebusd answers a write on the topic without /set; retry once on ERR."""
        write, payload, attempt = self._pending.pop(topic)
        text = raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw)
        if "ERR" not in text:
            return
        if attempt >= 2:
            _LOGGER.warning("ebusd refused %s = %s: %s", write, payload, text.strip())
            return
        _LOGGER.info("ebusd answered %s for %s, retrying once", text.strip(), write)

        @callback
        def _retry(_now: Any) -> None:
            self.hass.async_create_task(self._publish(write, payload, attempt + 1))

        async_call_later(self.hass, WRITE_RETRY_DELAY, _retry)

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

    @callback
    def async_stop(self) -> None:
        """Unsubscribe."""
        while self._unsubs:
            self._unsubs.pop()()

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
        if msg.topic in self._pending:
            self._check_write_result(msg.topic, msg.payload)
        routes = self._routes.get(msg.topic)
        if not routes:
            return
        try:
            payload = json.loads(msg.payload)
        except (TypeError, ValueError):
            _LOGGER.debug("Ignoring non-JSON payload on %s", msg.topic)
            return
        if not isinstance(payload, dict):
            return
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
