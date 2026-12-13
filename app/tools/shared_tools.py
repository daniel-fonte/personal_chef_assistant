from langchain.tools import tool, ToolRuntime
from app.agents.supervisor.state import SupervisorState
from app.core.context import UserContext

@tool()
def get_recipe(runtime: ToolRuntime[UserContext, SupervisorState]):
    """Get recipe from Supervisor State"""

    recipe = runtime.state.get("recipe")

    if recipe is None:
        return "Recipe not available."

    return recipe