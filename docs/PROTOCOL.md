# Bluetooth protocol

Commands follow the DM Toilet Control app 1.0.6, as documented by [ha-smart-toilet-ble](https://github.com/rafal83/ha-smart-toilet-ble) and [ha-vcx-knob-mod](https://github.com/AidenShaw2020/ha-vcx-knob-mod). Status reports come from [ha-vcx-knob](https://github.com/NNNNzs/ha-vcx-knob).

| Item | UUID | Needed |
| --- | --- | --- |
| Service | `0000ffa0-0000-1000-8000-00805f9b34fb` | Yes |
| Write | `0000ffa1-0000-1000-8000-00805f9b34fb` | Yes |
| Notify | `0000ffa2-0000-1000-8000-00805f9b34fb` | No, the app does not use it |

No pairing or login is needed. Frames are eight bytes. The last byte is the sum of the first seven, modulo 256.

```
command  AA 08 02 <command> <water> <dryer> <seat> <checksum>
status   AA 08 88 <type>    <d1>    <d2>    <d3>   <checksum>
```

The app attaches the current water, dryer and seat temperature levels (0 to 3) to every command. Water pressure and nozzle position send their own level in the first of the three bytes, then two zeros.

Example, flush with water at level 1: `AA 08 02 07 01 00 00 BC`

| Code | Action | Code | Action |
| --- | --- | --- | --- |
| `01` | Front wash | `11` | Self-clean |
| `02` | Rear wash | `12` | Foam |
| `03` | Child wash | `13` | Energy saving |
| `04` | Dry | `14` | Massage |
| `05` | Open or close lid | `20` | Dryer temperature |
| `06` | Open or close seat | `21` | Water pressure |
| `07` | Flush | `22` | Nozzle position |
| `08` | Automatic mode | `30` | Seat temperature |
| `09` | Stop | `A1` / `A2` | Automatic night light on / off |
| `0E` | Power | `C1` / `C2` | Automatic flush on / off |
| `0F` | Light | `E1` / `E2` | Automatic foam on / off |
| `10` | Water temperature | | |

One step up / down: `81` / `82` volume, `91` / `92` flush time, `B1` / `B2` radar sensitivity, `D1` / `D2` lid closing time.

Not in the app: `17` light flush, `1A` night light, `E3` pre-wet bowl, `FF` read status.

## Status types

Many WCs never send these. The decoding is in [`protocol.py`](../custom_components/vcx_smartwc/protocol.py).

| Type | Content |
| --- | --- |
| `01` | On/off flags, including occupied (`d1` bit 1) and night light (`d2` bit 2) |
| `02` | Temperature levels, water pressure, ambient light |
| `03` | Dryer and water output, radar level, lid closing time |
| `04` | Lid and seat motor force |
| `05` | Foam and flush levels |
| `06` | Foot sensor, sterilization time |
