from fastapi import APIRouter

from app.api.v1.auth import auth
from app.api.v1.health import health
from app.api.v1.todos import todo

api_router = APIRouter()

# including heath routers in router module
api_router.include_router(health)

# include auth routes in router model
api_router.include_router(auth)

# include todos route in the router model
api_router.include_router(todo)