#!/usr/bin/env python3

import json
import socket
import urllib.request
import sys
import uuid
import os

from pathlib import Path
from datetime import datetime, timezone

URL = os.environ["BITCOIN_MONITOR_WEBHOOK_URL"]

TOKEN = Path(
    "/etc/tracer-power-monitor/token"
).read_text().strip()

STATE = Path("/var/lib/bitcoin-monitor/state.json")


def miner_summary():
    with socket.create_connection(
        ("127.0.0.1", 4028), timeout=5
    ) as sock:
        sock.settimeout(5)
        sock.sendall(b'{"command":"summary"}')

        data = b""

        while b"\x00" not in data:
            chunk = sock.recv(65536)
            if not chunk:
                break
            data += chunk

            if len(data) > 1048576:
                raise RuntimeError("Response too large")

        result = json.loads(data.rstrip(b"\x00"))
        return result["SUMMARY"][0]


def save(state):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    tmp.replace(STATE)


def payload(summary, test=False):
    return {
        "event_id": str(uuid.uuid4()),
        "hostname": "tracer",
        "event": "bitcoin_block_found",
        "blocks": summary["Found Blocks"],
        "hashrate": summary["MHS av"],
        "best_share": summary["Best Share"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "test": test
    }


def send(event):
    request = urllib.request.Request(
        URL,
        data=json.dumps(event).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Tracer-Token": TOKEN
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as r:
        if not 200 <= r.status < 300:
            raise RuntimeError(f"HTTP {r.status}")

        print(f"Notification delivered: HTTP {r.status}")


def main():
    if "--test" in sys.argv:
        send(payload({
            "Found Blocks": 1,
            "MHS av": 333,
            "Best Share": 145000000000000
        }, test=True))
        return

    state = (
        json.loads(STATE.read_text())
        if STATE.exists()
        else {"blocks": 0, "started": 0, "pending": []}
    )

    try:
        summary = miner_summary()
    except Exception as error:
        print(f"Miner unavailable: {error}")
        summary = None

    if summary is not None:
        now = datetime.now(timezone.utc).timestamp()
        started = now - summary["Elapsed"]
        blocks = summary["Found Blocks"]

        if abs(started - state["started"]) > 5:
            state["blocks"] = 0

        if blocks < state["blocks"]:
            state["blocks"] = 0

        if blocks > state["blocks"]:
            state["pending"].append(payload(summary))
            print("BLOCK FOUND! Notification queued.")

        state["blocks"] = blocks
        state["started"] = started
        save(state)

    while state["pending"]:
        send(state["pending"][0])
        state["pending"].pop(0)
        save(state)


if __name__ == "__main__":
    main()
