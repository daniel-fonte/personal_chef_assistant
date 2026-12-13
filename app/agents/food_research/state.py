from langchain.agents import AgentState

class FoodResearchState(AgentState):
    food_research: list[dict]
