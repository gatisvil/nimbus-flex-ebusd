"""Constants for the Nimbus Flex integration."""

from __future__ import annotations

DOMAIN = "nimbus_flex"
MANUFACTURER = "Ariston"

CONF_EBUSD_PREFIX = "ebusd_prefix"
CONF_DECODER_PREFIX = "decoder_prefix"
CONF_ZONES = "zones"
CONF_WRITES = "enable_writes"

DEFAULT_EBUSD_PREFIX = "ebusd"
DEFAULT_DECODER_PREFIX = "nimbus_bn"
DEFAULT_ZONES = 1

# Write protection: the energy manager stores settings in EEPROM, so writes are
# limited per ebusd write message.
WRITE_MIN_INTERVAL = 5  # seconds between two writes of the same message
WRITE_MAX_PER_HOUR = 12  # writes of the same message per rolling hour
WRITE_RETRY_DELAY = 3  # seconds before the single retry after an ebusd ERR

PLATFORMS = ["binary_sensor", "sensor"]
WRITE_PLATFORMS = ["button", "datetime", "number", "select", "switch", "time"]
