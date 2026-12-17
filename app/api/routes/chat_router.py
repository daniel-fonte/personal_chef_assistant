from typing import Any

from fastapi import APIRouter, HTTPException, Request
from langchain_core.messages import HumanMessage

from app.api.deps import CurrentUserDep
from app.api.dtos.chat_dto import ChatRequestDTO, ChatResponseDTO
from app.tools.tavily_tool import tavily_state
from app.core.state import SearchState
from app.core.context import UserContext

router = APIRouter(tags=["chat"])

def _message_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return str(content)


@router.post("/chat", response_model=ChatResponseDTO)
async def chat(
    payload: ChatRequestDTO, request: Request, current_user: CurrentUserDep
) -> ChatResponseDTO:
    """Send a message to the agent and return its final answer."""
    # Scope the conversation to the user so nobody can read another user's thread.
    thread_id = f"user:{current_user.id}:{payload.thread_id}"
    state = SearchState()
    token = tavily_state.set(state)
    try:
        result = await request.app.state.agent.ainvoke(
            {"messages": [HumanMessage(content=payload.message)]},
            config={"configurable": {"thread_id": thread_id}},
            context=UserContext(user_name=current_user.name, user_id=current_user.id),
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Falha ao processar a mensagem.") from exc
    finally:
        tavily_state.reset(token)

    messages = result.get("messages", [])
    answer = next(
        (
            _message_text(message.content)
            for message in reversed(messages)
            if getattr(message, "type", None) == "ai"
        ),
        "",
    )
    return ChatResponseDTO(response=answer, thread_id=payload.thread_id)
