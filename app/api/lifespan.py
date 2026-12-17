from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.models.user_model import User  # noqa: F401  registers the table for create_all
from app.api.providers.database_provider import DatabaseProvider
from app.agents.factory import mount_agents

@asynccontextmanager
async def lifespan(app: FastAPI):
    DatabaseProvider().initialize()
    app.state.database = DatabaseProvider()

    try:
        DatabaseProvider().create_db_and_tables()

        # The agent's MCP tools stay open for as long as the app is running.
        async with mount_agents() as agent:
            app.state.agent = agent
            try:
                yield
            finally:
                del app.state.agent

    finally:
        DatabaseProvider().close()
        del app.state.database
