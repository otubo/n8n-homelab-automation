import socket
import subprocess
import shutil
from pathlib import Path


def run(*args):
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=15
        )

        return {
            "exit_code": result.returncode,
            "output": result.stdout.strip(),
            "stderr": result.stderr.strip()
        }

    except (OSError, subprocess.TimeoutExpired) as e:
        return {"error": type(e).__name__}


def register_telemetry_tools(mcp):

    @mcp.tool()
    def get_hostname() -> dict:
        """Get Fedora hostname."""
        return {"hostname": socket.gethostname()}

    @mcp.tool()
    def get_uptime() -> dict:
        """Get uptime and system load."""
        return run("uptime")

    @mcp.tool()
    def get_cpu() -> dict:
        """Get CPU architecture and hardware details."""
        return run("lscpu")

    @mcp.tool()
    def get_memory() -> dict:
        """Get RAM and swap utilization."""
        return run("free", "-h")

    @mcp.tool()
    def get_storage() -> dict:
        """Get filesystem storage utilization."""
        return run("df", "-h", "/")

    @mcp.tool()
    def get_gpu() -> dict:
        """Get NVIDIA GPU utilization and VRAM."""

        binary = shutil.which("nvidia-smi")

        if not binary:
            candidate = Path("/usr/lib/wsl/lib/nvidia-smi")
            if candidate.exists():
                binary = str(candidate)

        if not binary:
            return {"error": "nvidia-smi not found"}

        return run(
            binary,
            "--query-gpu=name,driver_version,"
            "temperature.gpu,utilization.gpu,"
            "memory.total,memory.used,memory.free",
            "--format=csv"
        )

    @mcp.tool()
    def get_network() -> dict:
        """Get network interfaces and routes."""
        return {
            "interfaces": run("ip", "-br", "addr"),
            "routes": run("ip", "route")
        }

    @mcp.tool()
    def get_services() -> dict:
        """Get status of managed systemd services."""
        services = [
            "sshd",
            "ollama",
            "fedora-mcp",
            "fedora-tunnel",
            "fedora-tmux"
        ]

        return {
            service: run(
                "systemctl", "is-active", service
            )
            for service in services
        }

    @mcp.tool()
    def get_models() -> dict:
        """List installed Ollama models."""
        return run("ollama", "list")

    @mcp.tool()
    def get_loaded_models() -> dict:
        """List Ollama models loaded into memory."""
        return run("ollama", "ps")

    @mcp.tool()
    def get_listening_ports() -> dict:
        """List listening TCP ports."""
        return run("ss", "-lnt")
