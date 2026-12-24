from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware, LLMToolSelectorMiddleware
from app.agents.supervisor.prompts import SYSTEM_PROMPT, SUMMARY_PROMPT, TOOL_SELECTION_PROMPT
from app.core.context import UserContext
from app.agents.supervisor.state import SupervisorState
from langchain.agents.middleware import HumanInTheLoopMiddleware

from langchain_groq import ChatGroq

# Ollama
# MODEL = "gpt-oss:20b"
# SUMARIZE_MODEL = "QyrouNnet/summarizer:400m"
# TOOL_SELECTION_MODEL = "qwen3:4b"

# Groq
MODEL = "openai/gpt-oss-120b"
SUMARIZE_MODEL = "openai/gpt-oss-20b"
TOOL_SELECTION_MODEL = "qwen/qwen3.8-27b"

def create_llm(model: str, temperature: float, **kwargs) -> BaseChatModel:
    # Ollama
    # return ChatOllama(model=model, temperature=temperature, **kwargs)

    # Groq
    return ChatGroq(model=model, temperature=temperature, **kwargs)

async def initialize_agent(tools, with_memory: bool = True):
    """Build the supervisor.

    Pass `with_memory=False` when the platform provides persistence, as the
    LangGraph API does: it refuses compiled graphs with their own checkpointer.
    """
    # Ollama kwargs usados antes:
    #   LLM:                num_ctx=8192, validate_model_on_init=True (temperature=0.2)
    #   SUMARIZE_LLM:       num_ctx=8192, num_predict=1024, reasoning=False
    #   TOOL_SELECTION_LLM: num_ctx=4096, num_predict=1024, reasoning=False

    # temperature=0: essencial para seleção determinística
    SUMARIZE_LLM = create_llm(SUMARIZE_MODEL, temperature=0)

    TOOL_SELECTION_LLM = create_llm(
        TOOL_SELECTION_MODEL,
        temperature=0,
        # Sem raciocínio: os tokens de "pensamento" consumiam o orçamento e a
        # chamada ToolSelectionResponse chegava sem o campo `tools`.
        reasoning_effort="none",
        max_tokens=800,
    )

    LLM = create_llm(
        MODEL,
        temperature=0.3,
        reasoning_effort="medium",
        max_tokens=1024,
    )

    MEMORY = InMemorySaver() if with_memory else None

    # HITL = HumanInTheLoopMiddleware(
    #     interrupt_on={
    #         "recipes_agent": {
    #             "allowed_decisions": ["respond"]
    #         },
    #     },
    #     interrupt_mode="per_call",
    # )

    SUMMARIZATION = SummarizationMiddleware(
        model=LLM,
        trigger=[
            ("tokens", 12000),
            ("messages", 10),
        ],
        keep=("messages", 6),
        summarizer=SUMARIZE_LLM,
        summary_prompt=SUMMARY_PROMPT
    )

    TOOLSELECTOR = LLMToolSelectorMiddleware(
        model=TOOL_SELECTION_LLM,
        # nutrition_facts_agent always runs after recipes_agent in the same turn,
        # but the selector only sees the user message and may leave it out.
        # It is safe to always offer: it refuses to run without a recipe in state.
        always_include=["nutrition_facts_agent", "recipes_agent"],
        system_prompt=TOOL_SELECTION_PROMPT
    )

    AGENT = create_agent(
        model=LLM,
        tools=tools,
        middleware=[SUMMARIZATION, TOOLSELECTOR],
        checkpointer=MEMORY,
        system_prompt=SYSTEM_PROMPT,
        context_schema=UserContext,
        state_schema=SupervisorState
    )

    return AGENT
