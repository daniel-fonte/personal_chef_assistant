from langchain.tools import tool, ToolRuntime
from app.agents.supervisor.state import SupervisorState
from app.core.context import UserContext
from langchain_core.tools import BaseTool

def supervisor_state_tools() -> list[BaseTool]:

    @tool("get_user_request")
    def get_user_request(runtime: ToolRuntime[UserContext, SupervisorState]) -> str:
        """Get the last user request sent to the Recipes Agent."""

        user_request = runtime.state.get("user_request")

        if not user_request:
            return "No user request saved yet."

        return user_request

    @tool()
    def get_recipe(runtime: ToolRuntime[UserContext, SupervisorState]):
        """Get recipe from Supervisor State"""

        recipe = runtime.state.get("recipe")

        if recipe is None:
            return "Recipe not available."

        return recipe

    return [ get_user_request, get_recipe ]
