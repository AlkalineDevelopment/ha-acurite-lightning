import datetime as dt
import hashlib
import json
from pathlib import Path
import sqlite3
import unittest

from acurite_receiver import receiver as rx


class TestReceiver(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        rx.initialize(self.db)
        self.t = int(dt.datetime(2026, 1, 3, 23, 59, 30).timestamp())
        self.packet = dict(model="Acurite-6045M", id=123, channel="B",
                           temperature_F=70.1, humidity=63, battery_ok=1,
                           rfi=0, active=0, storm_dist=4)

    def send(self, seconds, counter, **changes):
        return rx.record(self.db, dict(self.packet, strike_count=counter, **changes),
                         self.t + seconds)

    def get(self, seconds):
        return rx.snapshot(self.db, self.t + seconds)["devices"][0]

    def test_baseline_repeat_rollover_and_midnight(self):
        self.send(0, 254)
        self.assertIsNone(self.get(0)["storm_miles"])
        self.assertEqual(self.get(0)["today"], 0)
        self.assertFalse(self.send(1, 254))
        self.send(8, 1)
        self.send(16, 1)
        self.assertEqual(self.get(16)["today"], 3)
        self.assertEqual(self.get(16)["last"], self.t + 8)
        self.assertEqual(self.get(32)["today"], 0)
        self.send(32, 2)
        self.assertEqual(self.get(32)["today"], 1)

    def test_two_detectors(self):
        self.send(0, 8)
        self.send(0, 88, channel="A")
        self.send(8, 90, channel="A")
        self.send(16, 9)
        devices = rx.snapshot(self.db, self.t + 17)["devices"]
        self.assertEqual({d["channel"]: d["today"] for d in devices}, {"A": 2, "B": 1})

    def test_gaps_and_counter_jump(self):
        self.send(0, 12)
        self.send(100, 21)
        self.send(108, 1)
        self.assertEqual(self.get(108)["today"], 0)
        self.send(116, 2)
        self.assertEqual(self.get(116)["today"], 1)

    def test_range(self):
        self.send(0, 4)
        self.send(8, 5)
        self.assertEqual(self.get(8)["storm_miles"], 3)
        self.assertIsNone(self.get(1808)["storm_miles"])
        self.send(16, 6, rfi=1)
        self.assertIsNone(self.get(16)["storm_miles"])
        self.send(24, 7, storm_dist=31)
        self.assertIsNone(self.get(24)["storm_miles"])

    def test_reject_bad_data(self):
        for kwargs in [dict(model="Acurite-Atlas"), dict(id=-1), dict(channel="D"),
                       dict(temperature_F=159), dict(humidity=101), dict(exception=1)]:
            self.assertFalse(self.send(0, 1, **kwargs))
        self.assertFalse(self.send(0, 256))

    def test_install_metadata(self):
        root = Path(__file__).resolve().parents[1]
        component = root / "custom_components" / "acurite_lightning"
        manifest = json.loads((component / "manifest.json").read_text())
        self.assertEqual(manifest["domain"], component.name)
        self.assertEqual(manifest["name"], json.loads((root / "hacs.json").read_text())["name"])
        slug = hashlib.sha1(manifest["documentation"].lower().encode()).hexdigest()[:8]
        self.assertIn(f"{slug}-acurite-receiver:8045", (component / "api.py").read_text())
