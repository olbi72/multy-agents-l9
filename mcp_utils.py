import asyncio
import threading
from typing import Any

from fastmcp import Client

from config import settings


def run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    result_container = {"result": None, "error": None}

    def runner():
        try:
            result_container["result"] = asyncio.run(coro)
        except Exception as e:
            result_container["error"] = e

    thread = threading.Thread(target=runner)
    thread.start()
    thread.join()

    if result_container["error"] is not None:
        raise result_container["error"]

    return result_container["result"]


def _normalize_mcp_result(result: Any) -> str:
    if hasattr(result, "data"):
        return str(result.data)

    if isinstance(result, list):
        parts = []
        for item in result:
            if hasattr(item, "text"):
                parts.append(item.text)
            else:
                parts.append(str(item))
        return "\n".join(parts)

    if hasattr(result, "text"):
        return str(result.text)

    return str(result)


async def call_search_mcp_tool(tool_name: str, args: dict[str, Any]) -> str:
    client = Client(f"{settings.search_mcp_url}/mcp")

    async with client:
        result = await client.call_tool(tool_name, args)

    return _normalize_mcp_result(result)


async def call_report_mcp_tool(tool_name: str, args: dict[str, Any]) -> str:
    client = Client(f"{settings.report_mcp_url}/mcp")

    async with client:
        result = await client.call_tool(tool_name, args)

    return _normalize_mcp_result(result)


async def read_search_mcp_resource(resource_uri: str) -> str:
    client = Client(f"{settings.search_mcp_url}/mcp")

    async with client:
        result = await client.read_resource(resource_uri)

    return _normalize_mcp_result(result)


async def read_report_mcp_resource(resource_uri: str) -> str:
    client = Client(f"{settings.report_mcp_url}/mcp")

    async with client:
        result = await client.read_resource(resource_uri)

    return _normalize_mcp_result(result)