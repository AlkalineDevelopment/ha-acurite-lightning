"""Read a local AcuRite receiver or the standalone Pi dashboard."""
import asyncio
from datetime import UTC, datetime

from aiohttp import ClientError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from yarl import URL

DOMAIN = "acurite_lightning"
DEFAULT_URL = "http://6498fb46-acurite-receiver:8045"


def normalize(value):
    value = value.strip()
    url = URL(value if "://" in value else "http://" + value)
    if (url.scheme not in ("http", "https") or not url.host or url.user is not None
            or url.query_string or url.fragment or url.path.rstrip("/") not in ("", "/api/weather")):
        raise ValueError("Invalid receiver URL")
    return str(url.origin())


def extract(item):
    p = item["latest"]
    if (not p or not item["radio"] or not 0 <= item["now"] - item["ts"] <= item["stale_after"]
            or p["model"] != "Acurite-6045M" or p["channel"] not in ("A", "B", "C")
            or p["id"] != item["sensor"] or p["channel"] != item["channel"]
            or type(p["id"]) is not int or not 0 <= p["id"] < 16384
            or not 0 <= p["strike_count"] <= 255 or not 0 <= p["humidity"] <= 100
            or not -40 <= p["temperature_F"] <= 158):
        return None
    return {
        "temperature": p["temperature_F"], "humidity": p["humidity"],
        "counter": p["strike_count"], "today": item["today"],
        "last": datetime.fromtimestamp(item["last"], UTC) if item.get("last") else None,
        "distance": None if p["rfi"] else item.get("storm_miles"),
        "low_battery": not p["battery_ok"], "interference": bool(p["rfi"]),
        "active": bool(p["active"]),
    }


async def fetch(hass, url):
    try:
        async with asyncio.timeout(6):
            async with async_get_clientsession(hass).get(
                url + "/api/weather", allow_redirects=False
            ) as response:
                response.raise_for_status()
                if response.status != 200:
                    raise ValueError
                payload = await response.json()
        if not isinstance(payload, dict):
            raise ValueError
        result = {}
        for item in payload.get("devices", [payload]):
            if (values := extract(item)) is not None:
                result[f"{item['sensor']}-{item['channel']}"] = values
        return result
    except (ClientError, TimeoutError, KeyError, ValueError, TypeError, OverflowError, OSError) as exc:
        raise ConnectionError("Cannot read the AcuRite receiver") from exc
