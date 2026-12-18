"""Constants for the Nimbus Flex integration."""

from __future__ import annotations

DOMAIN = "nimbus_flex"
MANUFACTURER = "Ariston"

CONF_EBUSD_PREFIX = "ebusd_prefix"
CONF_DECODER_PREFIX = "decoder_prefix"
CONF_ZONES = "zones"

DEFAULT_EBUSD_PREFIX = "ebusd"
DEFAULT_DECODER_PREFIX = "nimbus_bn"
DEFAULT_ZONES = 1

PLATFORMS = ["binary_sensor", "sensor"]
