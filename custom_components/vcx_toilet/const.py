"""Constants for the VCX Smart Toilet integration."""

from typing import Final

DOMAIN: Final = "vcx_toilet"
MANUFACTURER: Final = "VCX"
MODEL: Final = "Knob smart toilet"

LOCAL_NAME_PREFIX: Final = "VCX-Knob"

CONF_KEEP_CONNECTED: Final = "keep_connected"
CONF_PAIR: Final = "pair"
CONF_POLL_INTERVAL: Final = "poll_interval"

DEFAULT_KEEP_CONNECTED: Final = True
DEFAULT_PAIR: Final = False
DEFAULT_POLL_INTERVAL: Final = 30
MIN_POLL_INTERVAL: Final = 10
MAX_POLL_INTERVAL: Final = 600

SERVICE_SEND_COMMAND: Final = "send_command"
