import asyncio

from dotenv import load_dotenv

load_dotenv()

from langchain.messages import AIMessageChunk, ToolMessage
from langchain_core.messages import HumanMessage

from app.agents.factory import mount_agents
from app.core.state import SearchState
from app.core.context import UserContext
from app.tools.tavily_tool import tavily_state

async def main():
    # The MCP tools only work while this context is open, so the whole agent
    # run stays inside it.
    async with mount_agents() as supervisor:
        thread_config = {"configurable": {"thread_id": "1"}}

        user_context = UserContext(user_name="Terminal", user_id=0)

        question = HumanMessage(
            content="""
                Tenho interesse em preparar uma lasanha à bolonhesa para 5 pessoas. Não tenho nenhuma restrição alimentar e alergia
            """
        )

        full_message = None

        # The Tavily wrapper refuses to run without a per-execution search state.
        token = tavily_state.set(SearchState())
        
        try:
            async for chunk in supervisor.astream(
                {"messages": question},
                stream_mode=["messages", "updates"],
                version="v2",
                config=thread_config,
                context=user_context,
            ):
                if chunk["type"] == "messages":
                    message_chunk, _ = chunk["data"]
                    if isinstance(message_chunk, AIMessageChunk):
                        print(message_chunk.content, end="", flush=True)
                        full_message = (
                            message_chunk
                            if full_message is None
                            else full_message + message_chunk
                        )
                        if message_chunk.chunk_position == "last":
                            if full_message.tool_calls:
                                print(f"Tool calls: {full_message.tool_calls}")
                            full_message = None
                elif chunk["type"] == "updates":
                    for source, update in chunk["data"].items():
                        if source == "tools":
                            if isinstance(update["messages"][-1], ToolMessage):
                                print(f"Tool response: {update['messages'][-1].content_blocks}")
        finally:
            tavily_state.reset(token)


if __name__ == "__main__":
    asyncio.run(main())
