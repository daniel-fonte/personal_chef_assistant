from langchain.agents import AgentState
from app.agents.recipes.schemas import RecipeSchema
from app.agents.nutrition_facts.schemas import NutritionAnalysisSchema

class SupervisorState(AgentState):
    user_request: str | None
    recipe: RecipeSchema | None
    nutritional_analysis: NutritionAnalysisSchema | None
    food_research: list[dict]
