# Receiver API and verification

The integration reads `GET /api/weather` every eight seconds. It accepts a single detector object from a compatible Pi dashboard, or the receiver app's object with a `devices` array. Each device has a separate baseline. Times are Unix seconds. Additional fields are ignored.

Example data for one detector

```json
{
  "devices": [
    {
      "sensor": 123,
      "channel": "B",
      "now": 1767225610,
      "ts": 1767225600,
      "stale_after": 90,
      "radio": true,
      "latest": {
        "model": "Acurite-6045M",
        "id": 123,
        "channel": "B",
        "temperature_F": 70.1,
        "humidity": 63,
        "strike_count": 71,
        "battery_ok": 1,
        "rfi": 0,
        "active": 0
      },
      "today": 0,
      "last": null,
      "storm_miles": null
    }
  ]
}
```

`ts` is the last receipt time. `last` is the receipt time of the last observed counter increase. `storm_miles` is an optional estimate. Return null for unknown values. When `radio` is false, or the packet age exceeds `stale_after`, the integration excludes the device from setup and marks paired entities unavailable.

## Local checks

Run from the repository root with Python 3.11 or newer. Docker is needed only for the app build and radio replay.

```sh
python3 -B -m unittest discover -s tests -v
docker build -t acurite-receiver ./acurite_receiver
```

To check the decoder without a USB receiver, use a [recorded 06045M capture](https://github.com/merbanan/rtl_433_tests/tree/master/tests/acurite/Acurite_6045M). The following commands use a POSIX shell.

```sh
curl -fsSL https://raw.githubusercontent.com/merbanan/rtl_433_tests/master/tests/acurite/Acurite_6045M/acurite_6045_001.cu8 -o sample.cu8
docker run --rm -v "$PWD/sample.cu8:/sample.cu8:ro" acurite-receiver rtl_433 -R 40 -f 433.92M -F json -r /sample.cu8
```

The sample contains repeated reports for ID 151 on channel B. Expect a temperature of 70 °F, humidity of 75% and a counter of 190. The first reception establishes zero new strikes.

## After installing

1. Check the app log for the detector's ID and channel. For a separate Pi, check its API in a browser instead.
2. Pair the detector. Verify the nine entities and compare the counter with the receiver. A missing distance and last report are expected before a new detection.
3. Attempting to add the same ID and channel twice should report that it is already configured.
4. After a receiver outage, live entities should become unavailable and recover when valid reports resume. The new baseline prevents a long outage from being counted as a recent storm.
5. An actual strike, range accuracy and interference behavior require field observations. Never use this test to decide whether it is safe to go outside.
