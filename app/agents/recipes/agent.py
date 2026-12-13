from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain.agents.middleware import ModelRetryMiddleware
from ollama import ResponseError
from app.agents.recipes.prompts import SYSTEM_PROMPT
from app.core.context import UserContext
from app.agents.recipes.schemas import RecipeSchema

# Ollama
MODEL = "gpt-oss:20b"

# Groq
# MODEL = "openai/gpt-oss-20b"

def create_llm(temperature: float = 0.3) -> ChatOllama:
    return ChatOllama(
        model=MODEL,
        temperature=temperature,
        validate_model_on_init=True,
        num_ctx=16384,
    )

async def initialize_agent(tools):
    LLM = create_llm()

    # LLM = ChatGroq(
    #     model=MODEL,
    #     temperature=0.3,
    #     reasoning_effort='medium'
    # )

    AGENT = create_agent(
        model=LLM,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        context_schema=UserContext,
        response_format=ToolStrategy(RecipeSchema, handle_errors=True),
        middleware=[
            # Ollama parses tool calls on the server: invalid JSON from the model
            # raises ResponseError before LangChain's handle_errors can see it.
            ModelRetryMiddleware(max_retries=2, retry_on=(ResponseError,), on_failure="error"),
        ],
    )

    return AGENT