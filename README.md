![VCX Smart WC for Home Assistant](docs/images/banner.png)

# VCX Smart WC for Home Assistant

Control a VCX-Knob smart WC (smart toilet) from Home Assistant over Bluetooth. No cloud, no account, no internet connection.

[Instructions in Chinese](README.zh-Hans.md)

> [!WARNING]
> This integration works with a real WC, but not every function has been checked yet. Try the first washes and temperature changes with nobody seated.

## What you need

- Home Assistant 2026.2.3 or newer
- A Bluetooth adapter, or an ESPHome Bluetooth proxy with active connections, near the WC
- A WC that shows up over Bluetooth with a name starting with `VCX-Knob`

## Install

1. In HACS, open the three-dot menu and choose **Custom repositories**.
2. Add `https://github.com/RandomJury/HA-VCX-SmartWC` with type **Integration**, then download **VCX Smart WC**.
3. Restart Home Assistant.
4. Close the WC's phone app. The WC may accept only one connection at a time.
5. Go to **Settings > Devices & services**. The WC should appear as discovered. If not, choose **Add integration** and search for **VCX Smart WC**.

Without HACS, copy `custom_components/vcx_smartwc` into the `custom_components` folder of your Home Assistant configuration and restart.

If you used `ha-vcx-knob` before, remove it first. Two integrations cannot share the connection. Entity names change, so automations need updating.

## Language

Names follow the language set in Home Assistant: English by default, Simplified Chinese if Home Assistant is set to Chinese.

## What you get

| Type | Enabled from the start | Available, but disabled |
| --- | --- | --- |
| Buttons | Flush, front wash, rear wash, child wash, massage, dry, stop, foam, lid, seat, self-clean, automatic mode, light, energy saving, power | Light flush, night light, pre-wet bowl; steps for volume, flush time, radar sensitivity and lid closing time |
| Settings | Water, seat and dryer temperature, water pressure, nozzle position | |
| Switches | Automatic flush, automatic foam, automatic night light | |
| Status | Connection, signal strength | |

The commands follow the **DM Toilet Control** app. Light flush, night light and pre-wet bowl are not in that app, so they may not work on every WC.

**Most WCs only accept commands and never report their status.** Home Assistant then shows the last value it sent, and does not notice changes made with the remote. If your WC does report its status, sensors such as **Occupied** appear by themselves.

To test whether yours reveals its status in another way, run the action **Find status reports** under **Developer tools > Actions** and use the remote while it runs.

## Options

Under **Settings > Devices & services > VCX Smart WC > Configure**:

- **Stay connected** (on): faster reactions. Turn it off if you also use the phone app.
- **Status check interval** (30 seconds)
- **Pair with the WC** (off): normally not needed.

## Example automation

```yaml
alias: Warm the seat in the morning
triggers:
  - trigger: time
    at: "06:30:00"
actions:
  - action: select.select_option
    target:
      entity_id: select.vcx_knob_seat_temperature
    data:
      option: "37"
```

Your entity IDs depend on the WC's Bluetooth name.

## Privacy

The integration has no network code and installs no extra packages. It talks to the WC only through Home Assistant's own Bluetooth support. An automated test fails if network code, external programs or web addresses are ever added to the source. See the [security audit](docs/SECURITY_AUDIT.md) for how the original project was checked.

With an ESPHome proxy, Bluetooth data travels across your home network between the proxy and Home Assistant.

## Problems

### The WC is not found

Home Assistant cannot see the WC over Bluetooth.

1. Check that the WC has power.
2. Fully close the WC's phone app, or turn off Bluetooth on the phone. While a phone is connected, the WC may be invisible to Home Assistant.
3. Bring Bluetooth closer. Move the Home Assistant device or its USB Bluetooth adapter towards the bathroom, or place an ESPHome Bluetooth proxy (a small ESP32 board) near the WC.
4. Check that the WC's Bluetooth name starts with `VCX-Knob`, using a Bluetooth scanner app such as nRF Connect. Other names are not supported.

### Setup says the connection failed

The message shows the reason. Try these in order:

1. Fully close the phone app, or turn off Bluetooth on the phone.
2. Switch the WC off at the mains for 10 seconds. This ends any connection that is still open.
3. Bring an adapter or Bluetooth proxy closer. An ESPHome proxy needs `active: true` under `bluetooth_proxy`.

### Does the WC need to be paired?

Normally not. The phone app connects without pairing, and so does this integration. There is nothing to confirm on the WC or its remote. Pairing the remote control is separate and does not affect Bluetooth control.

### It connects, but buttons do nothing

1. Try **Light** first, because you can see the result right away.
2. Check that the phone app can control the WC. Close the app again afterwards.
3. As a last resort, turn on **Pair with the WC** under **Settings > Devices & services > VCX Smart WC > Configure**.

### Something else is wrong

Record a log, which shows what happened between Home Assistant and the WC.

1. Go to **Settings > Devices & services > VCX Smart WC**.
2. In the three-dot menu, choose **Enable debug logging**.
3. Repeat what went wrong.
4. Choose **Disable debug logging**. Your browser downloads the log file.
5. Open the file and replace your WC's Bluetooth address (it looks like `AA:BB:CC:DD:EE:FF`) if you do not want it public.
6. Open an [issue](https://github.com/RandomJury/HA-VCX-SmartWC/issues), describe the problem and attach the file.

## Credits

This is a separate implementation based on the work of three MIT-licensed projects:

- [NNNNzs/ha-vcx-knob](https://github.com/NNNNzs/ha-vcx-knob): the protocol and status reports
- [rafal83/ha-smart-toilet-ble](https://github.com/rafal83/ha-smart-toilet-ble) and [AidenShaw2020/ha-vcx-knob-mod](https://github.com/AidenShaw2020/ha-vcx-knob-mod): the commands used by the DM Toilet Control app

It is not affiliated with or endorsed by VCX or the makers of the app.

[MIT license](LICENSE) · [Protocol](docs/PROTOCOL.md) · [Changelog](CHANGELOG.md)
