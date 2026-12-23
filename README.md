<img align="right" width="88" alt="" src="acurite_receiver/icon.png">

# AcuRite Lightning for Home Assistant

Turn a USB software-defined radio (RTL-SDR) into a local receiver for **AcuRite 06045M** lightning, temperature and humidity sensors. The detector listens for lightning. The radio receives its reports at **433.92 MHz**. One dongle can serve multiple detectors.

Home Assistant gets a device for each detector. You can graph the readings, build automations and monitor battery and interference. No MQTT broker, cloud weather subscription or SSH login is required.

## Choose your setup

| Where is the radio? | What to install | Receiver URL |
| --- | --- | --- |
| Plugged into a Home Assistant OS machine | Receiver app **and** Marketplace integration | Keep the default |
| Connected to a Raspberry Pi already serving the compatible `/api/weather` dashboard | Marketplace integration only. Skip to [step 2](#2-install-the-integration) | Enter your Pi's local URL |
| Home Assistant Container | Marketplace integration plus a separate compatible receiver | Enter that receiver's URL |

Use Home Assistant **2026.11 or later**. Apps require Home Assistant OS. On a virtual machine, pass the USB dongle through to the guest. The Pi option requires the dashboard API described below. A stock `rtl_433` server uses a different format.

## 1. Install the receiver app

[![Add app repository](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FAlkalineDevelopment%2Fha-acurite-lightning)

1. Plug the RTL-SDR and antenna into the Home Assistant OS host. Only one program can use the radio at a time.
2. Click the badge above and confirm **Add**. Alternatively open **Settings → Apps → Install app → ⋮ → Repositories** and paste the repository URL below.
3. Find **AcuRite Lightning Receiver** and select **Install**. The first install builds the app locally and needs internet access. Allow several minutes.
4. Leave **device** at `0` for one dongle. Enable **Start on boot**, select **Start**, then open **Log**. Within about 90 seconds look for `Found AcuRite 06045M` followed by the sensor ID and channel. [Radio options and troubleshooting](acurite_receiver/DOCS.md).

Use this same GitHub URL in Apps and Marketplace. Omit any trailing slash, branch or `.git` suffix so the default internal hostname matches.

```text
https://github.com/AlkalineDevelopment/ha-acurite-lightning
```

## 2. Install the integration

[![Install from Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=AlkalineDevelopment&repository=ha-acurite-lightning&category=integration)

1. Click the Marketplace badge above. Or open **Settings → Marketplace → Add from link** and paste the same URL. Connect GitHub if prompted and choose **Integration** if asked. This is a custom repository.
2. Install **AcuRite Lightning**. Restart Home Assistant if prompted.
3. Open **[Settings → Devices & services → Add integration](https://my.home-assistant.io/redirect/config_flow_start/?domain=acurite_lightning)** and search for **AcuRite Lightning**.
4. **USB app** users keep `http://6498fb46-acurite-receiver:8045`. **Pi** users replace it with the local dashboard address, for example `http://weatherpi.local`. You may also paste the full `/api/weather` URL.
5. Select the sensor ID and channel from the live list. Repeat step 3 for each additional detector. Verify **Sensor counter**, **Temperature** and **Humidity** on the device page. Use **Add to dashboard** for the entities you want.

Moving the same detector to another receiver on the same Home Assistant instance? Select **Reconfigure** on the integration entry and enter the new URL. The detector must be reporting with the same ID and channel. Entity identities stay the same. Daily counts come from each receiver independently and do not transfer. On a different Home Assistant installation, run setup there from the beginning.

## What the numbers mean

| Entity | Meaning |
| --- | --- |
| Strikes today | New detections observed by this receiver since local midnight |
| Sensor counter | The detector's own 8-bit count, from 0 through 255 |
| Last strike report | When a packet first showed a new detection. Unknown until one is observed |
| Estimated storm front | Approximate range at the last detection, when a known code is available. No bearing |
| Temperature and humidity | Air temperature in Home Assistant's preferred units and relative humidity |
| Low battery, interference, active scanning | Three diagnostic flags from the sensor. Active scanning alone does not indicate a new strike |

### Why a counter of 71 can mean zero strikes today

The first packet sets a baseline. If it says **71**, the receiver starts at **0** new detections. Repeated packets at 71 add nothing. A change from 71 to 73 adds two.

The detector retains its counter across power cycles. After **255** it returns to **0**. Going from **254 → 255 → 0 → 1** adds **three**, even if the receiver only hears 254 and 1. Only the daily total resets at midnight. Use **Strikes today** for a daily graph. The raw counter is cyclic and cannot give a lifetime total.

The USB app ignores repeated packets within four seconds. A gap over 90 seconds or an implausible jump over 127 causes a new baseline. Detections in a gap may be missed. A stale receiver makes entities unavailable. Reports normally arrive every 24 seconds in standby and every 8 seconds during active scanning. Home Assistant polls every 8 seconds.

The receiver uses [observed display codes](https://github.com/merbanan/rtl_433/discussions/3717) for approximate storm range. Unknown codes, interference or a report older than 30 minutes leave the estimate unknown. The sensor cannot determine direction. Never rely on this device alone for lightning safety.

## Compatibility and troubleshooting

- **Radio** — Target hardware is an RTL2832U-family receiver with a Rafael Micro R820T tuner. Other dongles supported by Debian's `librtlsdr` that tune to 433.92 MHz may work. A dedicated 1090 MHz filter can block weather signals.
- **Detector** — Only the 06045M reporting as `Acurite-6045M` is supported. A/B/C identify channels in the packet. Multiple detectors can share one receiver if their ID/channel pairs differ.
- **No receiver** — Confirm the app is running and that you added the exact URL above. If you installed a fork, use its actual app hostname with port 8045. For a Pi, confirm that Home Assistant can reach the dashboard over the LAN.
- **No detectors** — Allow 90 seconds, check the app log, antenna, USB selection and batteries. If the interference indicator flashes, [AcuRite recommends at least three feet of separation from electronics](https://support.acurite.com/hc/en-us/articles/360007657213-Interference-or-Yellow-Light-is-Blinking-on-Lightning-Detector-Model-06045M).
- **Privacy** — The app requires raw USB access. The read-only API listens on the internal app network without publishing a host port. Use only a trusted local network for a separate receiver. Do not forward it to the internet.

## Implementation and testing

The [app](acurite_receiver/) runs [rtl_433 protocol 40](https://github.com/merbanan/rtl_433/blob/25.02/src/devices/acurite.c#L236-L340) and stores the last reading and counts in SQLite under `/data`. The [integration](custom_components/acurite_lightning/) reads `GET /api/weather` and creates nine entities per detector. [API format and local tests](TESTING.md).

The initial release was tested on Home Assistant Core 2026.12.3 with live Pi readings and a replayed 06045M radio capture through the receiver image on amd64. Both amd64 and emulated ARM64 images built and decoded the sample. Physical USB passthrough on Home Assistant OS still needs field verification. This is an independent community project.
