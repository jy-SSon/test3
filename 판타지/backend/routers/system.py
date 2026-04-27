from fastapi import APIRouter
from backend.config import settings
from backend.services import dashboard_service

router = APIRouter()


@router.get("/info")
async def info():
    return {
        "system_name": settings.system_name,
        "version": "v3",
        "providers": {
            "anthropic": bool(settings.anthropic_api_key),
            "google": bool(settings.google_api_key),
            "openai": bool(settings.openai_api_key),
        },
        "models": {
            "claude": settings.claude_model,
            "gemini": settings.gemini_model,
            "openai": settings.openai_model,
        },
    }


@router.get("/stats")
async def stats():
    return await dashboard_service.get_system_stats()
