from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from langchain.mcp import MCPAdapter

from app.mcp.connections import MCP_GROUP
from app.tools.tavily_tool import create_controlled_tavily_tool
from app.tools.tinyfish_tool import create_controlled_tinifish
from app.agents.supervisor.tools import user_tools, supervisor_state_tools
from app.tools.shared_tools import get_recipe

TAVILY_TOOL_NAME = "tavily_tavily_search"
TINYFISH_TOOL_NAME = "tinyFish_fetch_content"

@asynccontextmanager
async def mount_tools(max_tavily_calls: int = 5, verbose: bool = False) -> AsyncGenerator[dict, None]:
    """Open the MCP connections and yield the agent's tools.

    The MCP tools only work while the adapter is open, so the agent must be
    used inside this context:

        async with mount_tools() as tools:
            agent = await initialize_agent(tools)
            ...
    """
    async with MCPAdapter(MCP_GROUP) as adapter:
        mcp_tools = await adapter.list_tools()

        if verbose:
            for tool in mcp_tools:
                print("=" * 60)
                print("NAME:", tool.name)
                print("DESCRIPTION:", tool.description)

        tools_by_name = {tool.name: tool for tool in mcp_tools}

        tavily_tool = tools_by_name.get(TAVILY_TOOL_NAME)
        tinyfish_tool = tools_by_name.get(TINYFISH_TOOL_NAME)
        
        if tavily_tool is None or tinyfish_tool is None:
            raise RuntimeError(
                "Uma ou mais ferramentas MCP necessárias não estão disponíveis."
            )

        controlled_tavily = create_controlled_tavily_tool(tavily_tool, max_calls=max_tavily_calls)
        controlled_tinifish = create_controlled_tinifish(tinyfish_tool)

        yield {
            "supervisor_tools": supervisor_state_tools(),
            "recipes_tools": controlled_tavily + controlled_tinifish,
            "nutrition_facts": [],
            "user_tools": user_tools()
        }
    