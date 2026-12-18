"""MQTT hub: subscribes to ebusd and decoder topics and feeds the entities."""

from __future__ import annotations

from collections.abc import Callable
import json
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components import mqtt
from homeassistant.core import HomeAssistant, callback

from .catalog import ITEMS, Item

if TYPE_CHECKING:
    from .entity import NimbusEntity

_LOGGER = logging.getLogger(__name__)

EBUSD = "e"
DECODER = "b"


class NimbusHub:
    """Routes MQTT messages to catalogue entities, creating them on first sight."""

    def __init__(
        self, hass: HomeAssistant, entry_id: str, ebusd_prefix: str, decoder_prefix: str, zones: int
    ) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.ebusd_prefix = ebusd_prefix.strip("/")
        self.decoder_prefix = decoder_prefix.strip("/")
        self.zones = zones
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
