"""Sensys clock sync (fe 2070).

Sensys accepts the time from ebusd only while its menu 19.0.3 "Internet time" is off.
The frame has no seconds, so it is sent exactly at hh:mm:00 and Sensys starts that
minute when it receives it. ebusd gives no usable answer over MQTT, so the result is
checked with the decoder's clock offset (``<decoder>/clock``, field ``v`` in seconds,
``ts`` local time of the measurement); without a good offset it is sent again at the
next full minute, at most CLOCK_ATTEMPTS times.

The nightly sync only writes when the last offset is at least DAILY_MIN_OFFSET, so
Sensys is not written every night for a few seconds of drift (about +11 s a day).
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.event import async_track_point_in_time, async_track_time_change
from homeassistant.util import dt as dt_util

from .catalog import Control

if TYPE_CHECKING:
    from .hub import NimbusHub

_LOGGER = logging.getLogger(__name__)

CLOCK_WRITE = "energymgr/clock_set"
CLOCK_ATTEMPTS = 3
# seconds after sending: the decoder measures the offset at the next Sensys minute change
# (about 60 s after the frame) and publishes it only when it moved by 5 s or more
CLOCK_CHECK_DELAY = 75
CLOCK_TOLERANCE = 20  # seconds; the decoder measures with about 10 s precision
DAILY_AT = (2, 59, 30)  # schedule the daily sync for 03:00:00
DAILY_MIN_OFFSET = 120  # seconds; smaller offsets are left alone at night
DAILY_MAX_AGE = timedelta(hours=2)  # the decoder publishes the offset at least every 30 min
WINTER_FLAG = 1  # last byte of 2070; the summer value is not confirmed yet


def clock_payload(now: datetime) -> str:
    """ebusd payload for clock_set: minute;hour;day;month;weekday;yy;flag.

    Weekday as Sensys broadcasts it: Mon = 1 ... Sat = 6, Sun = 0 (not 7).
    """
    return f"{now.minute};{now.hour};{now.day};{now.month};{now.isoweekday() % 7};{now.year % 100};{WINTER_FLAG}"


class ClockSync:
    """Sends the Home Assistant time to Sensys at the next full minute and checks the result."""

    def __init__(self, hub: NimbusHub, control: Control, daily: bool) -> None:
        self.hub = hub
        self.control = control
        self.daily = daily
        self.attempt = 0
        self.last_result: str | None = None
        self._sent_at: datetime | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._timer: CALLBACK_TYPE | None = None

    @callback
    def start(self) -> None:
        if self.daily:
            h, m, s = DAILY_AT
            self._unsubs.append(
                async_track_time_change(self.hub.hass, self._daily, hour=h, minute=m, second=s)
            )

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()
        self._cancel()

    def _cancel(self) -> None:
        if self._timer is not None:
            self._timer()
            self._timer = None

    @property
    def busy(self) -> bool:
        return self._timer is not None

    @callback
    def _daily(self, _now: datetime) -> None:
        if self.busy:
            return
        offset = self.offset_after(dt_util.now() - DAILY_MAX_AGE)
        if offset is None or abs(offset) < DAILY_MIN_OFFSET:
            _LOGGER.debug("Nightly Sensys clock sync skipped, offset %s s", offset)
            return
        self.hub.hass.async_create_task(self.async_request())

    async def async_request(self) -> None:
        """Start a sync: the rate limit is checked now, the frame goes out at the next :00."""
        self.hub.check_write_allowed(self.control)
        self._cancel()
        self.attempt = 0
        self._schedule_send()

    def _schedule_send(self) -> None:
        now = dt_util.now()
        at = now.replace(second=0, microsecond=0) + timedelta(minutes=1)
        self._timer = async_track_point_in_time(self.hub.hass, self._send, at)

    @callback
    def _send(self, now: datetime) -> None:
        self.attempt += 1
        local = dt_util.as_local(now)
        self._sent_at = local
        payload = clock_payload(local)
        if self.attempt == 1:
            self.hub.hass.async_create_task(self.hub.async_write(self.control, payload, checked=True))
        else:
            self.hub.hass.async_create_task(self.hub.async_resend(self.control, payload))
        self._timer = async_track_point_in_time(
            self.hub.hass, self._check, now + timedelta(seconds=CLOCK_CHECK_DELAY)
        )

    @callback
    def _check(self, _now: datetime) -> None:
        self._timer = None
        offset = self.offset_after(self._sent_at)
        if offset is not None and abs(offset) <= CLOCK_TOLERANCE:
            self.last_result = "ok"
            _LOGGER.info("Sensys clock set, offset now %s s", offset)
            return
        if self.attempt < CLOCK_ATTEMPTS:
            _LOGGER.info("Sensys clock offset %s s after sync, sending again", offset)
            self._schedule_send()
            return
        self.last_result = "not_confirmed"
        _LOGGER.warning(
            "Sensys clock sync not confirmed after %s attempts (offset %s s). "
            "Check that Sensys menu 19.0.3 Internet time is off",
            self.attempt,
            offset,
        )

    def offset_after(self, sent_at: datetime | None) -> float | None:
        """The decoder's clock offset, if it was measured after sent_at."""
        payload: dict[str, Any] | None = self.hub.last_payloads.get(self.hub.topic("b", "clock"))
        if not payload or sent_at is None:
            return None
        offset = payload.get("v")
        try:
            ts = datetime.strptime(str(payload.get("ts")), "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=dt_util.get_default_time_zone()
            )
        except ValueError:
            return None
        if ts < sent_at or not isinstance(offset, (int, float)) or isinstance(offset, bool):
            return None
        return float(offset)
