"""Integration actions: sync a weekly program from a Home Assistant schedule."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN
from .schedule import PROGRAMS

SERVICE_SYNC_SCHEDULE = "sync_schedule"

SYNC_SCHEMA = vol.Schema(
    {
        vol.Required("program"): vol.In(list(PROGRAMS)),
        vol.Required("schedule_entity"): cv.entity_domain("schedule"),
        vol.Optional("dry_run", default=False): cv.boolean,
        vol.Optional("config_entry_id"): cv.string,
    }
)


def _hub(hass: HomeAssistant, entry_id: str | None) -> Any:
    hubs = hass.data.get(DOMAIN, {})
    if entry_id is not None:
        hub = hubs.get(entry_id)
    else:
        hub = next(iter(hubs.values()), None) if len(hubs) == 1 else None
    if hub is None:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_entry")
    return hub


async def _sync_schedule(call: ServiceCall) -> ServiceResponse:
    hass = call.hass
    hub = _hub(hass, call.data.get("config_entry_id"))
    entity_id = call.data["schedule_entity"]
    if hass.states.get(entity_id) is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="schedule_entity",
            translation_placeholders={"entity_id": entity_id},
        )
    response = await hass.services.async_call(
        "schedule", "get_schedule", {"entity_id": entity_id}, blocking=True, return_response=True
    )
    ha_schedule = (response or {}).get(entity_id, {})
    return await hub.async_sync_schedule(call.data["program"], ha_schedule, call.data["dry_run"])


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions once."""
    if hass.services.has_service(DOMAIN, SERVICE_SYNC_SCHEDULE):
        return
    hass.services.async_register(
        DOMAIN,
        SERVICE_SYNC_SCHEDULE,
        _sync_schedule,
        schema=SYNC_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
