import os
import httpx2
from fastmcp.client import Client
from fastmcp.client.group import ClientGroup
from fastmcp.client.transports import StreamableHttpTransport
from langchain.mcp import MCPAdapter
from pathlib import Path
from cryptography.fernet import Fernet
from fastmcp.client import Client
from fastmcp import ClientGroup
from fastmcp.client.auth import OAuth
from key_value.aio.stores.filetree import (
    FileTreeStore,
    FileTreeV1CollectionSanitizationStrategy,
    FileTreeV1KeySanitizationStrategy,
)
from key_value.aio.wrappers.encryption import FernetEncryptionWrapper
from app.mcp.connection_pool import client_factory
from config import required_env

TOKEN_DIRECTORY = Path(__file__).resolve().parents[2] / "data" / "mcp-oauth"

# Fixed because the redirect URI is registered together with the saved client:
# a random port would not match it when a new login is needed.
OAUTH_CALLBACK_PORT = 8765

def create_token_storage() -> FernetEncryptionWrapper | None:
    """Return the encrypted token store, or None to keep tokens in memory."""
    encryption_key = os.getenv("MCP_TOKEN_ENCRYPTION_KEY")

    if not encryption_key:
        return None

    TOKEN_DIRECTORY.mkdir(parents=True, exist_ok=True)

    return FernetEncryptionWrapper(
        key_value=FileTreeStore(
            data_directory=TOKEN_DIRECTORY,
            # Keys contain the server URL, which is not a valid file name.
            key_sanitization_strategy=FileTreeV1KeySanitizationStrategy(TOKEN_DIRECTORY),
            collection_sanitization_strategy=FileTreeV1CollectionSanitizationStrategy(TOKEN_DIRECTORY),
        ),
        fernet=Fernet(encryption_key),
        # After a key change, old tokens are ignored and a new login is requested.
        raise_on_decryption_error=False,
    )

def create_mcp_group() -> ClientGroup:
    return ClientGroup({
        "tinyFish": Client(
            StreamableHttpTransport(
                "https://agent.tinyfish.ai/mcp",
                httpx_client_factory=client_factory
            ),
            auth=OAuth(
                token_storage=create_token_storage(),
                callback_port=OAUTH_CALLBACK_PORT,
            ),
            cache=True
        ),
        "tavily": Client(
            StreamableHttpTransport(
                f"https://mcp.tavily.com/mcp/?tavilyApiKey={required_env('TAVILY_API_KEY')}",
                httpx_client_factory=client_factory
            ),
            cache=True
        ),
    })
