from fastapi import APIRouter

from app.api.routes_auth import router as auth_router

api_router = APIRouter()
api_router.include_router(auth_router)


def get_api_router() -> APIRouter:
    return api_router
