"""Constants for the Nimbus Flex integration."""

from __future__ import annotations

DOMAIN = "nimbus_flex"
MANUFACTURER = "Ariston"

CONF_EBUSD_PREFIX = "ebusd_prefix"
CONF_DECODER_PREFIX = "decoder_prefix"
CONF_ZONES = "zones"
CONF_WRITES = "enable_writes"
CONF_CLOCK_SYNC = "clock_sync"

DEFAULT_EBUSD_PREFIX = "ebusd"
DEFAULT_DECODER_PREFIX = "nimbus_bn"
DEFAULT_ZONES = 1

# Write protection: the energy manager stores settings in EEPROM, so writes are
# limited per ebusd write message.
WRITE_MIN_INTERVAL = 5  # seconds between two writes of the same message
WRITE_MAX_PER_HOUR = 12  # writes of the same message per rolling hour
# ebusd does not report a failed write over MQTT (it echoes the requested value even
# after "ERR: arbitration lost"), so a write counts as done only when the energy
# manager reports the new value. Without that, it is resent once, then the entity
# shows the reported value again.
WRITE_CONFIRM_TIMEOUT = 30  # seconds to wait for the energy manager to report the new value
SCHEDULE_GAP = 3  # seconds between the half-day writes of a schedule
WRITE_GAP = 1.5  # seconds between any two writes, so they do not compete for the bus

PLATFORMS = ["binary_sensor", "sensor"]
WRITE_PLATFORMS = ["button", "datetime", "number", "select", "switch", "time"]
