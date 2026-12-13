from langchain.messages import ToolMessage
from langchain.tools import tool, ToolRuntime
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool
from langgraph.types import Command
from langgraph.graph.state import CompiledStateGraph

from app.agents.supervisor.state import SupervisorState
from app.core.context import UserContext

def create_recipes_tool_wrapper(agent: CompiledStateGraph) -> BaseTool:

    @tool("recipes_agent", parse_docstring=True)
    async def call_recipes_agent(
        request: str,
        runtime: ToolRuntime[UserContext, SupervisorState]
    ) -> Command:
        """Delegate recipe-related requests to the Recipes Agent.

        Args:
            request: Full description of what the user wants, including servings,
                dietary restrictions, allergies, available ingredients and any
                other constraints.
        """

        # Falls back to the last saved request when the model sends an empty one.
        userRequest = (request or "").strip() or runtime.state.get("user_request")

        if not userRequest:
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            "Missing user request. Provide `request` argument.",
                            tool_call_id=runtime.tool_call_id,
                        )
                    ]
                }
            )

        result = await agent.ainvoke(
            { "messages": [HumanMessage(content=userRequest)] },
            context=runtime.context
        )

        recipeFound = result["structured_response"]

        # The sub-agent saves recipes in its own state, which is discarded when
        # ainvoke returns, so they are forwarded to the supervisor's state here.
        return Command(
            update={
                "user_request": userRequest,
                "recipe": recipeFound,
                "messages": [
                    ToolMessage(
                        result["messages"][-1].text,
                        tool_call_id=runtime.tool_call_id,
                    )
                ],
            }
        )

    return call_recipes_agent
