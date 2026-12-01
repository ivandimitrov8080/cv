from typing import Any

from pydantic_ai import RunContext, ToolDefinition
from pydantic_ai.capabilities import MCP, PrepareTools
from pydantic_ai.mcp import CallToolFunc, MCPToolset, ToolResult

_ACT = frozenset(f'web_{x}' for x in ('see', 'go', 'click', 'type_text'))
_READ = frozenset(f'web_{x}' for x in ('fetch', 'search'))

async def _browser_act(_: RunContext, tool_defs: list[ToolDefinition]) -> list[ToolDefinition]:
    return [td for td in tool_defs if td.name in _ACT]

async def _browser_read(_: RunContext, tool_defs: list[ToolDefinition]) -> list[ToolDefinition]:
    return [td for td in tool_defs if td.name in _READ]

async def bridge_meta(
    ctx: RunContext[Any],
    call_tool: CallToolFunc,
    name: str,
    args: dict[str, Any],
) -> ToolResult:
    return await call_tool(name, args, metadata=dict(ctx.metadata or {}))

web4ai = MCP(local=MCPToolset("http://localhost:5353/mcp", process_tool_call=bridge_meta, id="web"), tool_prefix=True, id="web")

act = [web4ai, PrepareTools(_browser_act)]
read = [web4ai, PrepareTools(_browser_read)]
