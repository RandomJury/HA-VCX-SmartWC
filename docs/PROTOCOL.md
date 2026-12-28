# Bluetooth protocol

Based on NNNNzs/ha-vcx-knob. Byte meanings have not been confirmed on a real device by this project.

| Item | UUID |
| --- | --- |
| Service | `0000ffa0-0000-1000-8000-00805f9b34fb` |
| Write | `0000ffa1-0000-1000-8000-00805f9b34fb` |
| Notify | `0000ffa2-0000-1000-8000-00805f9b34fb` |

Frames are eight bytes. The last byte is the sum of the first seven, modulo 256.

```
command  AA 08 02 <command> <d1> <d2> <d3> <checksum>
status   AA 08 88 <type>    <d1> <d2> <d3> <checksum>
```

Example, full flush: `AA 08 02 07 00 00 00 BB`

## Commands in use

| Code | Action | Code | Action |
| --- | --- | --- | --- |
| `01` | Front wash | `12` | Foam |
| `02` | Rear wash | `13` | Close lid and seat |
| `04` | Dry | `14` | Massage |
| `05` | Open lid | `17` | Light flush |
| `06` | Open seat | `1A` | Night light |
| `07` | Full flush | `20` | Dryer temperature |
| `08` | Automatic mode | `26` | Factory reset |
| `09` | Stop | `30` | Seat temperature |
| `10` | Water temperature | `E3` | Pre-wet bowl |
| `11` | Self-clean | `FF` | Read status |

Temperature levels in `d1` are 0 for off, then 34, 37 and 40 °C for water and seat, or 40, 45 and 50 °C for the dryer.

Guessed by the original author: `21` dryer strength, `51` light brightness, `80` voice control, `90` radar sensitivity.

Named by the original author but not used here: `0A` water pressure, `0C` nozzle position, `18` water surface, `19` air, `1B` nozzle, `A4` foot sensor, `F1` sterilization time. The **Send raw command** action can try them.

## Status types

The decoding is in [`protocol.py`](../custom_components/vcx_smartwc/protocol.py).

| Type | Content |
| --- | --- |
| `01` | On/off flags, including occupied (`d1` bit 1) and night light (`d2` bit 2) |
| `02` | Temperature levels, water pressure, ambient light |
| `03` | Dryer and water output, radar level, lid closing time |
| `04` | Lid and seat motor force |
| `05` | Foam and flush levels |
| `06` | Foot sensor, sterilization time |
