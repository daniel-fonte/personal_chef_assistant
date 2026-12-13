import asyncio

from dotenv import load_dotenv

load_dotenv()

from langchain.messages import AIMessageChunk, ToolMessage
from langchain_core.messages import HumanMessage

from app.agents.supervisor.agent import initialize_agent as initialize_supervisor_agent
from app.agents.recipes.agent import initialize_agent as initialize_recipes_agent
from app.agents.nutrition_facts.agent import initialize_agent as initialize_nutrition_facts_agent

from app.agents.recipes.tool_wrapper import create_recipes_tool_wrapper
from app.agents.nutrition_facts.tool_wraper import create_nutrition_facts_tool_wrapper

from app.core.state import SearchState
from app.core.context import UserContext
from app.tools.tavily_tool import tavily_state
from app.tools.tool_registry import mount_tools

async def main():
    # The MCP tools only work while this context is open, so the whole agent
    # run stays inside it.
    async with mount_tools(verbose=False) as tools:
        recipes_agent = await initialize_recipes_agent(tools["recipes_tools"])
        nutrition_facts_agent = await initialize_nutrition_facts_agent(tools["nutrition_facts"])

        recipe_agent_wrapper = create_recipes_tool_wrapper(recipes_agent)
        nutrition_facts_wrapper = create_nutrition_facts_tool_wrapper(nutrition_facts_agent)

        subagents = [recipe_agent_wrapper, nutrition_facts_wrapper]

        supervisor = await initialize_supervisor_agent(tools["user_tools"] + subagents + tools["supervisor_tools"])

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
