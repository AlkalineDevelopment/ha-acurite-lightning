# Using the receiver

1. Plug an RTL-SDR into the Home Assistant OS host. For a virtual machine, pass the USB radio through to that VM. Stop other apps using the same radio.
2. Leave **device** at `0` for the first dongle. To select another, use its zero-based index or a unique serial prefixed with a colon, such as `:00000002`. Save and restart the app after changing it.
3. Start the app and enable **Start on boot**. Open **Log** and allow 90 seconds for a line like `Found AcuRite 06045M • ID 123 • channel B`.
4. [Install AcuRite Lightning from Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=AlkalineDevelopment&repository=ha-acurite-lightning&category=integration). Restart Home Assistant if prompted. In **Settings → Devices & services → Add integration**, search for **AcuRite Lightning** and accept the default address. Pick the detector matching your log.

The app uses raw USB access and serves read-only data on the internal app network at port 8045. It does not expose a host port or need MQTT. The latest reading and counter baseline for each sensor are kept in `/data`. Home Assistant records entity history.

If reception fails, check USB passthrough, make sure no other process has the device open, and check the antenna and sensor batteries. The app retries if the receiver exits. An indoor receiver can pick up a detector reporting interference. Move the detector away from electronics if the amber light flashes.

Use official weather warnings for safety. See [the project guide](https://github.com/AlkalineDevelopment/ha-acurite-lightning) for counting rules and limitations.
