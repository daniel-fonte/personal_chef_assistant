import json
from contextvars import ContextVar

from langchain.tools import tool
from langchain_core.tools import BaseTool

from app.core.state import SearchState

tavily_state: ContextVar[SearchState | None] = ContextVar("tavily_state", default=None)


def create_controlled_tavily_tool(
    mcp_tool: BaseTool,
    max_calls: int = 1,
    fallback_state: SearchState | None = None,
) -> list[BaseTool]:
    """Wrap the Tavily tool with a search limit per execution.

    `fallback_state` is used when the caller did not set `tavily_state`. Pass it
    only when the tool is built for a single execution, otherwise every
    execution would share the same counter.
    """

    @tool("tavily_search")
    async def controlled_tavily_search(query: str) -> str:
        """Pesquisa na internet usando Tavily."""

        if not query.strip():
            return "Erro: a pesquisa não pode estar vazia."

        state = tavily_state.get() or fallback_state

        if state is None:
            raise RuntimeError(
                "Tavily executado fora de uma execução controlada."
            )

        async with state.lock:
            if state.count >= max_calls:
                return (
                    f"Limite de {max_calls} pesquisas Tavily "
                    "atingido nesta execução."
                )

            state.count += 1
            current_count = state.count

        print(f"Tavily calls: {current_count}/{max_calls}")

        arguments = {
            "query": query,
            "max_results": 3,
            "search_depth": "basic",
            "time_range": "year"
        }

        try:
            result = await mcp_tool.ainvoke(arguments)
        except Exception as exc:
            return f"Erro ao pesquisar no Tavily: {exc}"

        try:
            # Extrai o texto retornado pelo MCP
            text_content = result[0]["text"]
            data = json.loads(text_content)
        except (IndexError, KeyError, TypeError, json.JSONDecodeError) as exc:
            return f"Erro ao interpretar a resposta do Tavily: {exc}"

        # Aceita tanto uma lista quanto um objeto com results
        items = data if isinstance(data, list) else data.get("results", [])

        results = [
            {
                "title": item.get("title"),
                "url": item.get("url")
            }
            for item in items
            if isinstance(item, dict)
        ]

        return json.dumps(results, ensure_ascii=False)

    return [controlled_tavily_search]
