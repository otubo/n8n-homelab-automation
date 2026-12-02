#!/usr/bin/env python3

import json
import queue
import sqlite3
import subprocess
import threading
import time
import urllib.request
import sys
import os

from datetime import datetime, timezone
from pathlib import Path

URL = os.environ["TRACER_POWER_MONITOR_WEBHOOK_URL"]
TOKEN = Path("/etc/tracer-power-monitor/token").read_text().strip()
DATABASE = "/var/lib/tracer-power-monitor/state.db"

RECOVERY_DELAY = 300
RETRY_MAX = 300

def log(message):
    print(message, flush=True)

def command(*args):
    try:
        return subprocess.check_output(
            args, text=True, timeout=30
        ).strip()
    except Exception:
        return "unavailable"

def timestamp():
    return datetime.now(timezone.utc).isoformat()

def payload(event, test=False):
    return {
        "hostname": "tracer",
        "event": event,
        "timestamp": timestamp(),
        "temperature": command("vcgencmd", "measure_temp"),
        "frequency": command("vcgencmd", "measure_clock", "arm"),
        "throttled": command("vcgencmd", "get_throttled"),
        "uptime": command("uptime", "-p"),
        "test": test
    }

def send(data):
    request = urllib.request.Request(
        URL,
        data=json.dumps(data).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Tracer-Token": TOKEN
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=15) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError(f"HTTP {response.status}")

        log(f"Delivered: {data['event']} - HTTP {response.status}")

if "--test" in sys.argv:
    send(payload("undervoltage", test=True))
    sys.exit(0)

db = sqlite3.connect(DATABASE)

db.execute("""
    CREATE TABLE IF NOT EXISTS state (
        key TEXT PRIMARY KEY,
        value TEXT
    )
""")

db.execute("""
    CREATE TABLE IF NOT EXISTS outbox (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        payload TEXT NOT NULL
    )
""")

db.commit()

def get_state(key, default=""):
    row = db.execute(
        "SELECT value FROM state WHERE key=?", (key,)
    ).fetchone()
    return row[0] if row else default

def set_state(key, value):
    db.execute(
        "INSERT OR REPLACE INTO state VALUES (?, ?)",
        (key, str(value))
    )

def enqueue(event):
    db.execute(
        "INSERT INTO outbox(payload) VALUES (?)",
        (json.dumps(payload(event)),)
    )
    log(f"Queued event: {event}")

cursor = get_state("cursor")

if not cursor:
    last = command(
        "journalctl", "--no-pager", "-n", "1",
        "-o", "json", "_TRANSPORT=kernel"
    )

    try:
        cursor = json.loads(last)["__CURSOR"]
    except (ValueError, KeyError) as error:
        log(f"Cannot initialize journal cursor: {last[:200]}")
        raise RuntimeError("Journal cursor unavailable") from error

    with db:
        set_state("cursor", cursor)

events = queue.Queue()

journal = subprocess.Popen(
    [
        "journalctl", "--follow", "--no-pager",
        "--lines=all", "-o", "json",
        f"--after-cursor={cursor}",
        "_TRANSPORT=kernel"
    ],
    stdout=subprocess.PIPE,
    text=True
)

def read_journal():
    for line in journal.stdout:
        try:
            events.put(json.loads(line))
        except json.JSONDecodeError:
            continue
    events.put(None)

threading.Thread(
    target=read_journal, daemon=True
).start()

log("Tracer power monitor started")

retry_delay = 5
next_retry = 0

try:
    while True:
        try:
            entry = events.get(timeout=1)

            if entry is None:
                raise RuntimeError("Journal stream closed")

            message = str(entry.get("MESSAGE", "")).lower()

            with db:
                if "undervoltage detected" in message:
                    if get_state("incident") != "1":
                        enqueue("undervoltage")

                    set_state("incident", "1")
                    set_state("normal_since", "0")

                elif "voltage normalised" in message:
                    if get_state("incident") == "1":
                        set_state("normal_since", time.time())

                set_state("cursor", entry["__CURSOR"])

        except queue.Empty:
            pass

        normal_since = float(get_state("normal_since", "0"))

        if (
            events.empty()
            and get_state("incident") == "1"
            and normal_since > 0
            and time.time() - normal_since >= RECOVERY_DELAY
        ):
            status = command("vcgencmd", "get_throttled")

            try:
                undervoltage = int(status.split("=")[1], 16) & 1
            except (ValueError, IndexError):
                undervoltage = True

            if not undervoltage:
                with db:
                    enqueue("voltage_recovered")
                    set_state("incident", "0")
                    set_state("normal_since", "0")

        if time.monotonic() >= next_retry:
            row = db.execute(
                "SELECT id, payload FROM outbox ORDER BY id LIMIT 1"
            ).fetchone()

            if row:
                try:
                    send(json.loads(row[1]))

                    with db:
                        db.execute(
                            "DELETE FROM outbox WHERE id=?",
                            (row[0],)
                        )

                    retry_delay = 5
                    next_retry = 0

                except Exception as error:
                    log(f"Delivery failed: {error}")
                    log(f"Retry in {retry_delay}s")

                    next_retry = time.monotonic() + retry_delay
                    retry_delay = min(retry_delay * 2, RETRY_MAX)

finally:
    journal.terminate()
    db.close()
