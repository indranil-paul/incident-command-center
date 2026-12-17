import os
import httpx
from typing import Any
from mcp.server import MCPServer


mcp = MCPServer("Incident Command Center MCP Server")

SIMULATOR_URL = os.getenv(
    "SIMULATOR_URL", "http://localhost:8001"
).rstrip("/")

SERVICES_PATH = "/api/v1/ops/services"
ACTIVE_SCENARIOS_PATH = "/api/v1/ops/scenarios/active"


async def simulator_get(path: str) -> Any:
    """Fetch operational data from the external simulator."""
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f"{SIMULATOR_URL}{path}")
        response.raise_for_status()
        return response.json()


def extract_services(data: Any) -> list[dict]:
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        services = data.get("services")
        if isinstance(services, list):
            return services

    return []


def find_service(services: list[dict], service_name: str):
    return next(
        (
            service for service in services
            if service.get("service") == service_name
        ),
        None,
    )


@mcp.tool()
async def get_services() -> dict:
    """Retrieve all registered simulator services."""
    try:
        data = await simulator_get(SERVICES_PATH)
        return {"services": extract_services(data)}
    except httpx.HTTPError as exc:
        return {"error": str(exc)}


@mcp.tool()
async def get_service_topology() -> dict:
    """Retrieve dependency topology derived from the service registry."""
    try:
        data = await simulator_get(SERVICES_PATH)
        services = extract_services(data)

        return {
            "dependencies": [
                {
                    "service": service.get("service"),
                    "depends_on": service.get("depends_on", []),
                }
                for service in services
            ]
        }
    except httpx.HTTPError as exc:
        return {"error": str(exc)}


@mcp.tool()
async def get_active_scenarios() -> dict:
    """Retrieve currently active failure scenarios."""
    try:
        return await simulator_get(ACTIVE_SCENARIOS_PATH)
    except httpx.HTTPError as exc:
        return {"error": str(exc)}


@mcp.tool()
async def get_service_health(service_name: str) -> dict:
    """Retrieve health status for a specific service."""
    try:
        data = await simulator_get(SERVICES_PATH)
        service = find_service(extract_services(data), service_name)

        if service is None:
            return {
                "service": service_name,
                "found": False,
            }

        return {
            "service": service_name,
            "found": True,
            "status": service.get("status", "unknown"),
            "type": service.get("type"),
        }
    except httpx.HTTPError as exc:
        return {"error": str(exc)}


@mcp.tool()
async def get_service_metrics(service_name: str) -> dict:
    """Retrieve available metrics without inventing unavailable values."""
    try:
        data = await simulator_get(SERVICES_PATH)
        service = find_service(extract_services(data), service_name)

        if service is None:
            return {
                "service": service_name,
                "found": False,
            }

        metric_fields = (
            "metrics",
            "cpu",
            "memory",
            "latency",
            "error_rate",
        )

        metrics = {
            key: service[key]
            for key in metric_fields
            if key in service
        }

        return {
            "service": service_name,
            "found": True,
            "metrics": metrics,
            "available": bool(metrics),
            "message": (
                None if metrics
                else "Simulator does not currently expose metrics."
            ),
        }
    except httpx.HTTPError as exc:
        return {"error": str(exc)}


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8002,
        stateless_http=True,
        json_response=True,
    )
