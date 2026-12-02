from deco_connection import connect
from threading import Lock
from dataclasses import asdict, is_dataclass

lock = Lock()


def serialize(obj):
    if is_dataclass(obj):
        return asdict(obj)

    if isinstance(obj, list):
        return [serialize(item) for item in obj]

    if isinstance(obj, dict):
        return {
            key: serialize(value)
            for key, value in obj.items()
        }

    return obj


def query(callback):
    try:
        with lock:
            with connect() as deco:
                return serialize(callback(deco))

    except Exception as e:
        return {
            "error": type(e).__name__,
            "status_code": getattr(e, "status_code", None)
        }


def register_deco_tools(mcp):

    @mcp.tool()
    def deco_get_clients() -> dict:
        """List network clients connected to the Deco mesh."""
        return {
            "clients": query(
                lambda d: d.get_client_list()
            )
        }

    @mcp.tool()
    def deco_get_mesh_nodes() -> dict:
        """List Deco mesh nodes, firmware and connectivity."""
        return {
            "nodes": query(
                lambda d: d.get_device_list()
            )
        }

    @mcp.tool()
    def deco_get_performance() -> dict:
        """Get Deco router CPU and memory utilization."""
        return {
            "performance": query(
                lambda d: d.get_performance()
            )
        }

    @mcp.tool()
    def deco_get_device_mode() -> dict:
        """Get Deco operating mode and region."""
        return {
            "mode": query(
                lambda d: d.get_device_mode()
            )
        }

    @mcp.tool()
    def deco_get_reservations() -> dict:
        """List existing DHCP address reservations."""
        return query(
            lambda d: d.request(
                "admin/client",
                "addr_reservation",
                {"operation": "getlist"}
            )
        )
