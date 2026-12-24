"""Compiled graph exported for LangGraph Studio (see langgraph.json).

The LangGraph API imports this module in a worker thread with no running event
loop, so the agent can be built here with `asyncio.run`. Import it only from
the LangGraph API: the FastAPI app and the scripts use `mount_agents` instead.
"""

import asyncio

from langgraph.graph.state import CompiledStateGraph

from app.agents.factory import mount_agents
from app.core.state import SearchState

async def build_studio_agent() -> CompiledStateGraph:
    # The platform provides persistence, so the supervisor keeps no memory of
    # its own. The shared SearchState is the Tavily fallback for every run.
    async with mount_agents(search_state=SearchState(), with_memory=False) as agent:
        return agent


agent = asyncio.run(build_studio_agent())
