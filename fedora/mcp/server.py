from telemetry_tools import register_telemetry_tools
from fastmcp import FastMCP
from pathlib import Path
import subprocess

mcp = FastMCP("FEDORA")

SOCKET = Path.home() / ".mcp-tmux/debug.sock"

@mcp.tool()
def read_terminal() -> str:
    """Read the shared debugging terminal."""
    try:
        result = subprocess.run(
            [
                "tmux", "-S", str(SOCKET),
                "capture-pane", "-p",
                "-S", "-200",
                "-t", "shared-debug"
            ],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        return result.stdout[-16000:]
    except Exception as e:
        return str(e)

register_telemetry_tools(mcp)
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000
    )
