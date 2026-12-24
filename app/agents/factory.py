from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from langgraph.graph.state import CompiledStateGraph

from app.agents.supervisor.agent import initialize_agent as initialize_supervisor_agent
from app.agents.recipes.agent import initialize_agent as initialize_recipes_agent
from app.agents.nutrition_facts.agent import initialize_agent as initialize_nutrition_facts_agent

from app.agents.recipes.tool_wrapper import create_recipes_tool_wrapper
from app.agents.nutrition_facts.tool_wraper import create_nutrition_facts_tool_wrapper

from app.core.state import SearchState
from app.tools.tool_registry import mount_tools

@asynccontextmanager
async def mount_agents(
    search_state: SearchState | None = None,
    with_memory: bool = True,
) -> AsyncGenerator[CompiledStateGraph, None]:
    """Build the supervisor and its subagents.

    The MCP tools only work while `mount_tools` is open, so the supervisor is
    yielded from inside it: use it only within the `async with` block.

    Leave `search_state` empty when the agent serves several executions; each
    one must then set its own `tavily_state`.

    Pass `with_memory=False` when the platform provides persistence.
    """
    async with mount_tools(verbose=False, search_state=search_state) as tools:
        recipes_agent = await initialize_recipes_agent(tools["recipes_tools"] + tools["user_tools"])
        nutrition_facts_agent = await initialize_nutrition_facts_agent(tools["nutrition_facts"])

        subagents = [
            create_recipes_tool_wrapper(recipes_agent),
            create_nutrition_facts_tool_wrapper(nutrition_facts_agent),
        ]

        supervisor_agent = await initialize_supervisor_agent(
            subagents + tools["supervisor_tools"],
            with_memory=with_memory,
        )

        yield supervisor_agent
