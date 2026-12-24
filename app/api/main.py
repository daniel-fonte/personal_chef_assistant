from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI

import uvicorn

from app.api.lifespan import lifespan
from app.api.routes.auth_router import router as auth_router
from app.api.routes.chat_router import router as chat_router
from app.api.routes.users_router import router as users_router

app = FastAPI(title="Personal Chef API", version="1.0.0", lifespan=lifespan)

for router in auth_router, chat_router, users_router:
    app.include_router(router)

if __name__ == "__main__":
    uvicorn.run("app.api.main:app", host="127.0.0.1", port=5000, log_level="info")
