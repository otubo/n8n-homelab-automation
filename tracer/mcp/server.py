from deco_tools import register_deco_tools
from fastmcp import FastMCP
from pathlib import Path
import subprocess

mcp = FastMCP("TRACER")

SOCKET = Path.home() / ".mcp-tmux/debug.sock"


def run(*args):
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=10,
            check=True
        )
        return result.stdout.strip()
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def get_hostname() -> str:
    """Get the system hostname."""
    return run("hostname")


@mcp.tool()
def get_uptime() -> str:
    """Get current uptime and load average."""
    return run("uptime")


@mcp.tool()
def get_memory() -> str:
    """Get current RAM and swap utilization."""
    return run("free", "-h")


@mcp.tool()
def get_storage() -> str:
    """Get filesystem storage utilization."""
    return run("df", "-h", "/")


@mcp.tool()
def get_temperature() -> str:
    """Get CPU temperature in Celsius."""
    path = Path("/sys/class/thermal/thermal_zone0/temp")
    return f"{int(path.read_text().strip()) / 1000:.1f} C"


@mcp.tool()
def get_network() -> str:
    """Get network interfaces and routing table."""
    return run("ip", "-br", "a") + "\n" + run("ip", "route")


@mcp.tool()
def get_pihole_status() -> str:
    """Get Pi-hole service status."""
    return run("pihole", "status")


@mcp.tool()
def read_terminal() -> str:
    """Read the shared debugging terminal."""
    return run(
        "tmux", "-S", str(SOCKET),
        "capture-pane", "-p", "-S", "-200",
        "-t", "shared-debug"
    )[-16000:]


register_deco_tools(mcp)

from bitcoin_tools import cgminer_query, power_status


@mcp.tool()
def get_mining_summary() -> dict:
    """Get Bitcoin miner hashrate and share statistics."""
    return cgminer_query("summary")


@mcp.tool()
def get_mining_devices() -> dict:
    """Get ASIC mining device statistics."""
    return cgminer_query("devs")


@mcp.tool()
def get_mining_pool() -> dict:
    """Get Bitcoin mining pool connection statistics."""
    return cgminer_query("pools")


@mcp.tool()
def get_power_status() -> dict:
    """Get Raspberry Pi power and throttling flags."""
    return power_status()


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000,
        path="/mcp"
    )
