"""Weekly time programs (2051): convert Home Assistant schedules to half-day writes.

A program has 7 days (0 = Sunday) of 48 half-hour slots, 1 = comfort. The decoder
publishes the current program under ``<decoder>/sched_<prog>`` with ``nedela`` =
{"0": "<48 x 0/1>", ...}. A write replaces one half-day:

    <slot>;<prog>;<12 bytes>   slot = half << 4 | day, half 0 = 00:00-11:59, 1 = 12:00-23:59
                               each byte = one hour, low nibble first half-hour, 5 = comfort

Sensys allows at most 4 comfort blocks per day.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from typing import Any

# program name -> (2051 program byte, decoder topic suffix, zone or None)
PROGRAMS: dict[str, tuple[str, str, int | None]] = {
    "buffer": ("0f", "sched_0f", None),
    "dhw": ("07", "sched_07", None),
    "zone_1": ("01", "sched_01", 1),
}
SCHEDULE_WRITE = "energymgr/dhw_schedule_set"  # generic 2051 write; the program is a field
MAX_BLOCKS = 4
HA_DAYS = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")
DAY_NAMES = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


def _minutes(value: Any) -> int:
    """Minutes since midnight of a schedule boundary (time or "HH:MM[:SS]")."""
    if isinstance(value, time):
        hour, minute = value.hour, value.minute
        if (hour, minute) == (23, 59):
            return 1440  # schedule.get_schedule reports 24:00 as 23:59:59.999999
        return hour * 60 + minute
    text = str(value)
    hour, minute = int(text[0:2]), int(text[3:5])
    if (hour, minute) == (23, 59) or hour == 24:
        return 1440
    return hour * 60 + minute


def bits_from_blocks(blocks: list[dict[str, Any]]) -> tuple[str, bool]:
    """48-slot bit string for one day, and whether any boundary had to be rounded to 30 min."""
    on = [False] * 48
    rounded = False
    for block in blocks:
        start, end = _minutes(block["from"]), _minutes(block["to"])
        if end == 0:
            end = 1440
        rounded |= start % 30 != 0 or end % 30 != 0
        for slot in range((start + 15) // 30, (end + 15) // 30):
            if 0 <= slot < 48:
                on[slot] = True
    return "".join("1" if x else "0" for x in on), rounded


def block_count(bits: str) -> int:
    return ("0" + bits).count("01")


def half_day_payload(day: int, half: int, bits: str, prog: str) -> str:
    """ebusd payload for one half-day of a program."""
    part = bits[half * 24 : half * 24 + 24]
    hours = [(0x50 if part[i + 1] == "1" else 0) + (0x05 if part[i] == "1" else 0) for i in range(0, 24, 2)]
    return f"{half * 16 + day:02x};{prog};" + " ".join(f"{b:02x}" for b in hours)


@dataclass
class SchedulePlan:
    """What a sync would send."""

    wanted: dict[int, str]
    rounded: list[str]
    too_many_blocks: list[str]
    differs: list[str]
    payloads: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "differs": self.differs,
            "payloads": self.payloads,
            "rounded": self.rounded,
            "too_many_blocks": self.too_many_blocks,
            "week": {str(d): bits for d, bits in self.wanted.items()},
        }


def plan(program: str, ha_schedule: dict[str, Any], current: dict[str, Any]) -> SchedulePlan:
    """Compare a schedule.get_schedule result with the decoder's copy of the program."""
    prog = PROGRAMS[program][0]
    wanted: dict[int, str] = {}
    rounded: list[str] = []
    many: list[str] = []
    differs: list[str] = []
    payloads: list[str] = []
    for day, ha_day in enumerate(HA_DAYS):
        bits, was_rounded = bits_from_blocks(ha_schedule.get(ha_day, []))
        wanted[day] = bits
        if was_rounded:
            rounded.append(DAY_NAMES[day])
        if block_count(bits) > MAX_BLOCKS:
            many.append(DAY_NAMES[day])
        now_bits = current.get(str(day))
        for half in (0, 1):
            if not isinstance(now_bits, str) or len(now_bits) != 48 or (
                bits[half * 24 : half * 24 + 24] != now_bits[half * 24 : half * 24 + 24]
            ):
                differs.append(f"{DAY_NAMES[day]} {'am' if half == 0 else 'pm'}")
                payloads.append(half_day_payload(day, half, bits, prog))
    return SchedulePlan(wanted, rounded, many, differs, payloads)
