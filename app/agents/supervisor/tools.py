from langchain.tools import tool, ToolRuntime
from app.agents.supervisor.state import SupervisorState
from app.core.context import UserContext
from langchain_core.tools import BaseTool

def user_tools() -> list[BaseTool]:

    @tool("get_username")
    def get_username(runtime: ToolRuntime[UserContext]) -> str:
        """Get current username from user"""

        # runtime.context is None when the agent is invoked without context=
        if runtime.context is None:
            return "Username not available."

        username = runtime.context.user_name

        return username

    return [ get_username ]


def supervisor_state_tools() -> list[BaseTool]:

    @tool("get_user_request")
    def get_user_request(runtime: ToolRuntime[UserContext, SupervisorState]) -> str:
        """Get the last user request sent to the Recipes Agent."""

        user_request = runtime.state.get("user_request")

        if not user_request:
            return "No user request saved yet."

        return user_request

    return [ get_user_request ]
