from fastapi import APIRouter
from backend.services import dashboard_service

router = APIRouter()


@router.get("")
async def get_dashboard():
    return await dashboard_service.get_snapshot(None)


@router.get("/facts")
async def get_facts():
    return await dashboard_service.get_facts(None)


@router.get("/facts/{project_ref}")
async def get_facts_for(project_ref: str):
    return await dashboard_service.get_facts(project_ref)


@router.get("/{project_ref}")
async def get_dashboard_for(project_ref: str):
    # project_ref can be integer id OR slug
    return await dashboard_service.get_snapshot(project_ref)
