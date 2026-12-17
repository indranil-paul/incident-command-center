import json
from typing import Any
from mcp.client import Client
from app.core.config import settings


def extract_tool_result(result: Any) -> Any:
    """Convert an MCP tool result into JSON-compatible Python data."""

    if result.is_error:
        raise RuntimeError(f"MCP tool execution failed: {result.content}")

    if result.structured_content is not None:
        return result.structured_content

    text_parts = [
        item.text
        for item in result.content
        if hasattr(item, "text")
    ]

    if len(text_parts) == 1:
        try:
            return json.loads(text_parts[0])
        except json.JSONDecodeError:
            return text_parts[0]

    return text_parts


async def collect_incident_evidence(service_names: list[str]) -> dict:
    """
    Connect to MCP and collect operational evidence
    for an incident.
    """

    evidence = {
        "services": None,
        "topology": None,
        "active_scenarios": None,
        "service_health": {},
        "service_metrics": {},
    }

    async with Client(settings.mcp_server_url) as client:

        # Discover available MCP tools.
        tool_list = await client.list_tools()
        available_tools = {tool.name for tool in tool_list.tools}

        required_tools = {
            "get_services",
            "get_service_topology",
            "get_active_scenarios",
            "get_service_health",
            "get_service_metrics",
        }

        missing_tools = required_tools - available_tools

        if missing_tools:
            raise RuntimeError(
                f"MCP server is missing tools: {sorted(missing_tools)}"
            )

        # General operational information.
        result = await client.call_tool("get_services", {})
        evidence["services"] = extract_tool_result(result)

        result = await client.call_tool("get_service_topology", {})
        evidence["topology"] = extract_tool_result(result)

        result = await client.call_tool("get_active_scenarios", {})
        evidence["active_scenarios"] = extract_tool_result(result)

        # Service-specific information.
        for service_name in service_names:

            result = await client.call_tool(
                "get_service_health",
                {"service_name": service_name},
            )
            evidence["service_health"][service_name] = (
                extract_tool_result(result)
            )

            result = await client.call_tool(
                "get_service_metrics",
                {"service_name": service_name},
            )
            evidence["service_metrics"][service_name] = (
                extract_tool_result(result)
            )

    return evidence
