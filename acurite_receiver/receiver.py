"""Local RTL-SDR receiver for Home Assistant OS. No host port or API token needed."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

DB = "/data/acurite.sqlite3"
STALE = 90
# Observed front-of-storm estimates, not strike positions. No interpolation.
# https://github.com/merbanan/rtl_433/discussions/3717
MILES = {0: 1, 4: 3, 5: 4, 7: 5, 8: 6, 10: 7, 12: 9, 15: 11,
         17: 12, 20: 15, 22: 17, 24: 19, 28: 23}
RADIO = threading.Event()


def initialize(db):
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute("""CREATE TABLE IF NOT EXISTS stations (
      id INTEGER, channel TEXT, ts INTEGER, packet TEXT, day TEXT,
      today INTEGER, last INTEGER, miles INTEGER, PRIMARY KEY(id, channel))""")
    db.commit()


def day(ts):
    return dt.datetime.fromtimestamp(ts).date().isoformat()


def valid(p):
    return (isinstance(p, dict) and p.get("model") == "Acurite-6045M"
            and type(p.get("id")) is int and 0 <= p["id"] < 16384
            and p.get("channel") in ("A", "B", "C") and not p.get("exception")
            and type(p.get("strike_count")) is int and 0 <= p["strike_count"] <= 255
            and type(p.get("humidity")) is int and 0 <= p["humidity"] <= 100
            and type(p.get("temperature_F")) in (int, float) and -40 <= p["temperature_F"] <= 158
            and all(p.get(k) in (0, 1) for k in ("battery_ok", "rfi", "active")))


def record(db, p, ts):
    if not valid(p):
        return False
    key = p["id"], p["channel"]
    old = db.execute("SELECT ts,packet,day,today,last,miles FROM stations WHERE id=? AND channel=?",
                     key).fetchone()
    today, last, miles = 0, None, None
    if old:
        prev_ts, packet, prev_day, today, last, miles = old
        gap = ts - prev_ts
        if 0 <= gap < 4:
            return False  # repeats in a burst
        if prev_day != day(ts):
            today = 0
        delta = (p["strike_count"] - json.loads(packet)["strike_count"]) % 256
        if 0 < gap <= STALE and 0 < delta <= 127:
            today += delta
            last = ts
            miles = None if p["rfi"] else MILES.get(p.get("storm_dist"))
        elif gap < 0 or gap > STALE or delta > 127:
            miles = None
    else:
        print(f"Found AcuRite 06045M • ID {key[0]} • channel {key[1]}", flush=True)
    with db:
        db.execute("INSERT OR REPLACE INTO stations VALUES (?,?,?,?,?,?,?,?)",
                   (*key, ts, json.dumps(p), day(ts), today, last, miles))
    return True


def snapshot(db, now):
    devices = []
    for sid, ch, ts, packet, date, total, last, miles in db.execute(
            "SELECT * FROM stations WHERE ts>=? ORDER BY ts DESC", (now - 86400,)):
        p = json.loads(packet)
        if not last or not 0 <= now - last < 1800 or p["rfi"]:
            miles = None
        devices.append(dict(sensor=sid, channel=ch, ts=ts, now=now,
                            radio=RADIO.is_set(), stale_after=STALE, latest=p,
                            today=total if date == day(now) else 0, last=last,
                            storm_miles=miles))
    return {"devices": devices}


class Handler(BaseHTTPRequestHandler):
    def log_request(self, *args):
        pass

    def do_GET(self):
        if self.path != "/api/weather":
            self.send_error(404)
            return
        data = json.dumps(snapshot(self.server.db, int(time.time()))).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Server(HTTPServer):
    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(5)
        return sock, addr


def receive(device):
    db = sqlite3.connect(DB)
    db.execute("PRAGMA synchronous=NORMAL")
    args = ["rtl_433", "-d", device, "-R", "40", "-f", "433.92M", "-M", "level", "-F", "json"]
    while True:
        with subprocess.Popen(args, stdout=subprocess.PIPE, text=True,
                              env={k: v for k, v in os.environ.items() if k != "SUPERVISOR_TOKEN"}) as proc:
            try:
                for line in proc.stdout:
                    try:
                        packet = json.loads(line)
                    except ValueError:
                        continue
                    if record(db, packet, int(time.time())):
                        RADIO.set()
            finally:
                RADIO.clear()
                if proc.poll() is None:
                    proc.terminate()
        print("Receiver stopped. Check the USB dongle and close other SDR apps. Retrying in 10s.")
        time.sleep(10)


if __name__ == "__main__":
    device = json.loads(Path("/data/options.json").read_text()).get("device", "0")
    if not re.fullmatch(r"[0-9]+|:[a-zA-Z0-9_.-]+", device):
        raise SystemExit("Use a USB index (0) or a colon followed by the RTL-SDR serial.")
    with Server(("0.0.0.0", 8045), Handler) as server:
        server.db = sqlite3.connect(DB)
        initialize(server.db)
        print(f"Listening for 06045M at 433.92 MHz. Time zone: {time.tzname[0]}")
        reader = threading.Thread(target=receive, args=(device,), daemon=True)
        reader.start()
        server.timeout = 3
        while reader.is_alive():
            server.handle_request()
        raise SystemExit("Receiver thread exited")
