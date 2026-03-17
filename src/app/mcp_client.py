"""MCP Client wrapper for connecting to the MCP Server"""

import asyncio
import os

from dotenv import load_dotenv
from fastmcp import Client

load_dotenv()


def _get_server_url() -> str:
    """Get the MCP server URL from environment."""
    return os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp")


def _run_async(coro):
    """Run an async coroutine from synchronous code."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # We're already inside an event loop — create a new one in a thread
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            return pool.submit(asyncio.run, coro).result()
    else:
        return asyncio.run(coro)


class MCPClientWrapper:
    """
    Wrapper around FastMCP Client that provides synchronous methods
    for discovering and calling tools on the MCP Server.
    """

    def __init__(self):
        self._server_url = _get_server_url()

    def discover_tools(self) -> list[dict]:
        """
        Discover available tools from the MCP server.

        Returns:
            List of dicts with 'name' and 'description' for each tool.
        """
        async def _discover():
            async with Client(self._server_url) as client:
                tools = await client.list_tools()
                return [
                    {"name": t.name, "description": t.description or ""}
                    for t in tools
                ]

        return _run_async(_discover())

    def call_tool(self, tool_name: str, args: dict) -> str:
        """
        Call a tool on the MCP server.

        Args:
            tool_name: Name of the tool to invoke.
            args: Dictionary of arguments to pass.

        Returns:
            The tool result as a string.
        """
        async def _call():
            async with Client(self._server_url) as client:
                result = await client.call_tool(tool_name, args)
                # result is a CallToolResult; extract text from .content blocks
                content_blocks = getattr(result, "content", None)
                if content_blocks is None:
                    # Fallback: try iterating directly or converting to string
                    return str(result)
                parts = []
                for block in content_blocks:
                    if hasattr(block, "text"):
                        parts.append(block.text)
                    else:
                        parts.append(str(block))
                return "\n".join(parts)

        return _run_async(_call())

    def is_server_reachable(self) -> bool:
        """
        Check if the MCP server is reachable.

        Returns:
            True if server responds, False otherwise.
        """
        try:
            tools = self.discover_tools()
            return len(tools) > 0
        except Exception:
            return False
