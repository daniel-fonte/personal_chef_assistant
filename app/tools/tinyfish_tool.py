from langchain.tools import tool
from langchain_core.tools import BaseTool

def create_controlled_tinifish(mcp_tool) -> list[BaseTool]:

    @tool('tinyFish_fetch_content')
    async def controlled_tinifish_fetch_content(purpose: str, urls: list[str]):
        """Extract web content from web page"""

        if not purpose.strip():
            return "Erro: a pesquisa não pode estar vazia."

        arguments = {
            "purpose": purpose,
            "format": "json",
            "urls": urls
        }

        return await mcp_tool.ainvoke(arguments)

    return [controlled_tinifish_fetch_content]
