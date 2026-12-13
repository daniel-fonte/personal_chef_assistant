from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from app.agents.nutrition_facts.prompts import SYSTEM_PROMPT
from app.core.context import UserContext
from app.agents.nutrition_facts.schemas import NutritionAnalysisSchema

# Ollama
# MODEL = "gpt-oss:20b"

# Groq
MODEL = "openai/gpt-oss-120b"

# def create_llm() -> ChatOllama:
#     return ChatOllama(
#         model=MODEL,
#         temperature=0.3,
#         validate_model_on_init=True,
#         num_ctx=8192,
#     )

async def initialize_agent(tools):
    # LLM = create_llm()

    LLM = ChatGroq(
        model=MODEL,
        temperature=0.3,
        reasoning_effort='low'
    )

    AGENT = create_agent(
        model=LLM,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        response_format=NutritionAnalysisSchema,
        context_schema=UserContext
    )

    return AGENT
