"""Constants for the VCX Smart WC integration."""

from typing import Final

DOMAIN: Final = "vcx_smartwc"
MANUFACTURER: Final = "VCX"
MODEL: Final = "Knob smart WC"

LOCAL_NAME_PREFIX: Final = "VCX-Knob"

CONF_KEEP_CONNECTED: Final = "keep_connected"
CONF_PAIR: Final = "pair"
CONF_POLL_INTERVAL: Final = "poll_interval"

DEFAULT_KEEP_CONNECTED: Final = True
DEFAULT_PAIR: Final = False
DEFAULT_POLL_INTERVAL: Final = 30
MIN_POLL_INTERVAL: Final = 10
MAX_POLL_INTERVAL: Final = 600

# Levels that the app attaches to every command, in this order, with the values
# it uses until the user changes them.
APP_LEVELS: Final = {
    "water_temperature_level": 1,
    "dryer_temperature_level": 0,
    "seat_temperature_level": 0,
}

SERVICE_FIND_STATUS: Final = "find_status"
SERVICE_SEND_COMMAND: Final = "send_command"
