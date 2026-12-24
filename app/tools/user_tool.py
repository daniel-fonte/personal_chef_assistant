from langchain.tools import tool, ToolRuntime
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

    # @tool("get_food_allergies")
    # def get_food_allergies(runtime: ToolRuntime[UserContext]) -> list[str]:
    #     """Get user food allergies"""

    #     # runtime.context is None when the agent is invoked without context=
    #     if runtime.context is None:
    #         return "User Food Allergies not available."

    #     return runtime.context.food_allergies

    return [ get_username ]