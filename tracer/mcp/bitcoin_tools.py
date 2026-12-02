import json
import socket
import subprocess


def cgminer_query(command):
    if command not in ("summary", "devs", "pools"):
        raise ValueError("Unsupported command")

    try:
        with socket.create_connection(
            ("127.0.0.1", 4028), timeout=5
        ) as sock:
            sock.settimeout(5)
            sock.sendall(json.dumps({
                "command": command
            }).encode())

            data = b""

            while b"\x00" not in data:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                data += chunk

                if len(data) > 1048576:
                    raise ValueError("Response too large")

        result = json.loads(data.rstrip(b"\x00"))

        return result

    except Exception as error:
        return {
            "status": "unavailable",
            "error": str(error)
        }


def power_status():
    try:
        raw = subprocess.check_output(
            ["vcgencmd", "get_throttled"],
            text=True,
            timeout=5
        ).strip()

        flags = int(raw.split("=")[1], 16)

        return {
            "raw": raw,
            "undervoltage": bool(flags & 1),
            "frequency_capped": bool(flags & 2),
            "throttled": bool(flags & 4),
            "thermal_limit": bool(flags & 8),
            "undervoltage_occurred": bool(flags & 65536),
            "frequency_capped_occurred": bool(flags & 131072),
            "throttling_occurred": bool(flags & 262144),
            "thermal_limit_occurred": bool(flags & 524288)
        }

    except Exception as error:
        return {"error": str(error)}
