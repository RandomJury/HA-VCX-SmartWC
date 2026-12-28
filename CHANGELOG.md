# Changelog

## 0.4.0 - 2026-12-28

- New action **Find status reports**: tests whether your WC reveals its status in any way.
- Fixed: with **Stay connected** turned off, the connection stayed open after a command, which blocked the phone app.
- Confirmed: the integration connects to and controls a real WC.

## 0.3.0 - 2026-12-28

### Fixed

- Setup failed on WCs that never report their status. They can now be added and controlled.
- Several commands did something else on WCs that use the DM Toilet Control app. All commands now follow that app:
  - "Close lid and seat" switched energy saving. It is replaced by **Energy saving**, plus **Lid** and **Seat**, which open and close.
  - "Dryer strength" changed the water pressure. It is replaced by **Water pressure**.
  - Seat and dryer temperature were sent in the wrong place.
  - Dryer temperatures are 45, 50 and 55 °C, not 40, 45 and 50 °C.
- Setup now says why a connection failed.

### Added

- Child wash, light, energy saving, power, nozzle position, automatic flush, automatic foam and automatic night light.
- Steps for volume, flush time, radar sensitivity and lid closing time (disabled by default).

### Changed

- Setup no longer offers pairing, because the WC does not need it.
- Status sensors appear only if the WC reports a status.
- Automatic mode and night light are buttons, because the WC only switches them over.

### Removed

- Light brightness, voice control, radar sensitivity setting and factory reset: these were guesses that the app does not support.

## 0.2.0 - 2026-12-28

- New illustrated icon, shown in Home Assistant.
- New banner on the GitHub page.

Nothing else changed: same features and settings as 0.1.0.

## 0.1.0 - 2026-12-28

First release: a new implementation based on the protocol work in NNNNzs/ha-vcx-knob 1.0.7.
Tested with a simulated WC, not yet with a real one.

Compared with the original:

- English throughout, with Simplified Chinese when Home Assistant is set to it.
- WCs are discovered automatically.
- Works with ESPHome Bluetooth proxies; `bluetoothctl` is no longer needed.
- Temperature settings show the WC's actual values.
- Changes the WC reports by itself show immediately.
- Signal strength works.
- The night light switch checks the current state first, so it cannot toggle the wrong way.
- Added a raw command action, options and downloadable diagnostics.
- Factory reset and unconfirmed commands are disabled by default.

Left out:

- **Water level** setting: it sent the "open seat" command.
- Radar, sensor, foot sensor and sterilization switches: they sent nothing. Their reported values are available as sensors.
- The three pairing actions and the paired sensor: replaced by an option.
- Units on raw levels: the WC reports steps from 0 to 15, not seconds, minutes or centimetres.
