import sys

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_stdio_discovery_and_tool_annotations():
    params = StdioServerParameters(command=sys.executable, args=["-m", "clickup_mcp.server"])
    with anyio.fail_after(30):
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = {tool.name: tool for tool in (await session.list_tools()).tools}
                assert set(tools) == {
                    "search_operations",
                    "inspect_operation",
                    "execute_read",
                    "execute_write",
                    "execute_destructive",
                }
                assert tools["execute_read"].annotations.readOnlyHint
                assert tools["execute_write"].annotations.destructiveHint
                result = await session.call_tool("search_operations", {"query": "create task"})
                assert not result.isError
                assert "v2.CreateTask" in str(result)
                result = await session.call_tool("execute_read", {"operation_id": "v2.DeleteTask"})
                assert result.isError
