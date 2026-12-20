from fastapi import APIRouter, FastAPI

from routes.auth import router as auth_router
from routes.specimens import router as specimens_router
from routes.agent import agent_router

app = FastAPI()
api_v1 = APIRouter(prefix="/api/v1")

api_v1.include_router(auth_router)
api_v1.include_router(specimens_router)
api_v1.include_router(agent_router)

app.include_router(api_v1)

@api_v1.get("/")
def root():
    return {"message": "Welcome to the SIGAP-TB API v1"}
