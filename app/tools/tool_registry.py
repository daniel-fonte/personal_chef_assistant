import logging

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from langchain.mcp import MCPAdapter
from app.core.state import SearchState
from app.tools.tavily_tool import create_controlled_tavily_tool
from app.tools.tinyfish_tool import create_controlled_tinifish
from app.agents.supervisor.tools import supervisor_state_tools
from app.tools.user_tool import user_tools
from app.mcp.client_factory import create_mcp_group

logger = logging.getLogger(__name__)

TAVILY_TOOL_NAME = "tavily_tavily_search"
TINYFISH_TOOL_NAME = "tinyFish_fetch_content"

@asynccontextmanager
async def mount_tools(
    max_tavily_calls: int = 5,
    verbose: bool = False,
    search_state: SearchState | None = None,
) -> AsyncGenerator[dict, None]:
    """Open the MCP connections and yield the agent's tools.

    The MCP tools only work while the adapter is open, so the agent must be
    used inside this context:

        async with mount_tools() as tools:
            agent = await initialize_agent(tools)
            ...
    """
    logger.info("MOUNT_TOOLS: iniciando")
    
    group = create_mcp_group()

    async with MCPAdapter(group) as adapter:

        logger.info("MOUNT_TOOLS: adapter conectado")

        mcp_tools = await adapter.list_tools(
            cache_mode="use"
        )

        logger.info("MCP TOOLS DISCOVERED: %s", len(mcp_tools))
        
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

    controlled_tavily = create_controlled_tavily_tool(
        tavily_tool, max_calls=max_tavily_calls, fallback_state=search_state
    )

    controlled_tinifish = create_controlled_tinifish(tinyfish_tool)

    yield {
        "supervisor_tools": supervisor_state_tools(),
        "recipes_tools": controlled_tavily + controlled_tinifish,
        "nutrition_facts": [],
        "user_tools": user_tools()
    }

    logger.info("MOUNT_TOOLS: adapter encerrado")
    