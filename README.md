# VCX Smart Toilet for Home Assistant

Control a VCX-Knob smart toilet from Home Assistant over Bluetooth. No cloud, no account, no internet connection.

[中文说明](README.zh-Hans.md)

> [!WARNING]
> Version 0.1.0 has been tested against a simulated toilet only, not yet against a real one. Try the first washes and temperature changes with nobody seated.

## What you need

- Home Assistant 2026.2.3 or newer
- A Bluetooth adapter, or an ESPHome Bluetooth proxy with active connections, near the toilet
- A toilet that shows up over Bluetooth with a name starting with `VCX-Knob`

## Install

1. In HACS, open the three-dot menu and choose **Custom repositories**.
2. Add `https://github.com/RandomJury/HA-VCX-SmartWC` with type **Integration**, then download **VCX Smart Toilet**.
3. Restart Home Assistant.
4. Close the toilet's phone app. The toilet may accept only one connection at a time.
5. Go to **Settings > Devices & services**. The toilet should appear as discovered. If not, choose **Add integration** and search for **VCX Smart Toilet**.

Without HACS, copy `custom_components/vcx_toilet` into the `custom_components` folder of your Home Assistant configuration and restart.

If you used `ha-vcx-knob` before, remove it first. Two integrations cannot share the connection. Entity names change, so automations need updating.

## Language

Names follow the language set in Home Assistant: English by default, Simplified Chinese if Home Assistant is set to 简体中文.

## What you get

| Type | Enabled from the start | Available, but disabled |
| --- | --- | --- |
| Buttons | Full flush, light flush, front wash, rear wash, massage, dry, stop, foam, open lid, open seat, close lid and seat, pre-wet bowl, self-clean | Factory reset |
| Settings | Water, seat and dryer temperature | Dryer strength, light brightness, radar sensitivity (all unconfirmed) |
| Switches | Night light, automatic mode | Voice control (unconfirmed) |
| Binary sensors | Occupied, connection | 13 status flags |
| Sensors | Signal strength, dryer output, water output, water pressure level, ambient light brightness | 16 raw levels |

**Unconfirmed** means that the original author guessed the command code. Enable these only if you want to help test them.

The toilet does not report automatic mode, so Home Assistant shows the last value it sent.

## Options

Under **Settings > Devices & services > VCX Smart Toilet > Configure**:

- **Stay connected** (on): faster reactions. Turn it off if you also use the phone app.
- **Status check interval** (30 seconds)
- **Pair with the toilet** (off): turn it on only if the toilet connects but ignores commands.

## Example automation

```yaml
alias: Close the toilet after use
triggers:
  - trigger: state
    entity_id: binary_sensor.vcx_knob_occupied
    from: "on"
    to: "off"
    for: "00:05:00"
actions:
  - action: button.press
    target:
      entity_id: button.vcx_knob_close_lid_and_seat
```

Your entity IDs depend on the toilet's Bluetooth name.

## Privacy

The integration has no network code and installs no extra packages. It talks to the toilet only through Home Assistant's own Bluetooth support. An automated test fails if network code, external programs or web addresses are ever added to the source. See the [security audit](docs/SECURITY_AUDIT.md) for how the original project was checked.

With an ESPHome proxy, Bluetooth data travels across your home network between the proxy and Home Assistant.

## Problems

- **Not found:** move the adapter or proxy closer and close the phone app.
- **Connects, but commands do nothing:** turn on **Pair with the toilet**.
- **Anything else:** open the integration, choose **Enable debug logging**, repeat the problem, and attach the log to an [issue](https://github.com/RandomJury/HA-VCX-SmartWC/issues). Check the log first: it can contain your toilet's Bluetooth address.

## Credits

The Bluetooth protocol was worked out by [NNNNzs/ha-vcx-knob](https://github.com/NNNNzs/ha-vcx-knob) (MIT). This project is a separate implementation based on that work. It is not affiliated with or endorsed by VCX.

[MIT license](LICENSE) · [Protocol](docs/PROTOCOL.md) · [Changelog](CHANGELOG.md)
