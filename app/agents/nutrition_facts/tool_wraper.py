from langchain.tools import tool
from langgraph.graph.state import CompiledStateGraph
from langchain_core.tools import BaseTool
from langchain.messages import HumanMessage, ToolMessage
from langchain.tools import ToolRuntime
from app.agents.supervisor.state import SupervisorState
from app.core.context import UserContext
from langgraph.types import Command

def create_nutrition_facts_tool_wrapper(agent: CompiledStateGraph) -> BaseTool:

    @tool("nutrition_facts_agent")
    async def call_nutrition_facts_agent(
        runtime: ToolRuntime[UserContext, SupervisorState]
    ) -> Command:
        """Delegate recipe found from user request to the Nutrition Facts Agent."""

        recipe = runtime.state.get("recipe")

        if recipe is None:
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            "No recipe available. Call recipes_agent first.",
                            tool_call_id=runtime.tool_call_id,
                        )
                    ]
                }
            )

        # Only what the analysis needs: ingredients with quantities and servings.
        ingredients = "\n".join(
            f"- {ingredient.name}: {ingredient.quantity}" for ingredient in recipe.ingredients
        )
        servings = recipe.servings if recipe.servings is not None else "not informed"

        result = await agent.ainvoke(
            {
                "messages": [
                    HumanMessage(
                        content=(
                            "Analyze the nutritional composition of these ingredients.\n\n"
                            f"Ingredients:\n{ingredients}\n\n"
                            f"Servings: {servings}"
                        )
                    )
                ]
            },
            context=runtime.context
        )

        nutritional_analysis = result["structured_response"]

        return Command(
            update={
                "nutritional_analysis": nutritional_analysis,
                "messages": [
                    ToolMessage(
                        nutritional_analysis.model_dump_json(),
                        tool_call_id=runtime.tool_call_id,
                    )
                ]
            }
        )
        

    return call_nutrition_facts_agent