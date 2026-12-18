from fastapi import FastAPI

from app.routes.auth import router as auth_router
from app.routes.specimens import router as specimens_router

app = FastAPI()

app.include_router(auth_router)
app.include_router(specimens_router)
