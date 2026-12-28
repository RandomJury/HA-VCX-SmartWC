# Changelog

## 0.1.0 - 2026-12-28

First release: a new implementation based on the protocol work in NNNNzs/ha-vcx-knob 1.0.7.
Tested with a simulated toilet, not yet with a real one.

Compared with the original:

- English throughout, with Simplified Chinese when Home Assistant is set to it.
- Toilets are discovered automatically.
- Works with ESPHome Bluetooth proxies; `bluetoothctl` is no longer needed.
- Temperature settings show the toilet's actual values.
- Changes the toilet reports by itself show immediately.
- Signal strength works.
- The night light switch checks the current state first, so it cannot toggle the wrong way.
- Added a raw command action, options and downloadable diagnostics.
- Factory reset and unconfirmed commands are disabled by default.

Left out:

- **Water level** setting: it sent the "open seat" command.
- Radar, sensor, foot sensor and sterilization switches: they sent nothing. Their reported values are available as sensors.
- The three pairing actions and the paired sensor: replaced by an option.
- Units on raw levels: the toilet reports steps from 0 to 15, not seconds, minutes or centimetres.
