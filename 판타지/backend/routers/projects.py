from fastapi import APIRouter, HTTPException
from backend.models.project import ProjectCreate, ProjectUpdate, ProjectResponse
from backend.services import project_service as svc

router = APIRouter()


@router.get("", response_model=list[ProjectResponse])
async def list_projects():
    return await svc.list_projects()


@router.post("", response_model=ProjectResponse)
async def create_project(data: ProjectCreate):
    return await svc.create_project(
        data.title, data.genre, data.description,
        slug=data.slug, target_chapters=data.target_chapters, target_length=data.target_length,
    )


@router.get("/by-slug/{slug}", response_model=ProjectResponse)
async def get_by_slug(slug: str):
    project = await svc.get_project_by_slug(slug)
    if not project:
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    return project


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: int):
    project = await svc.get_project(project_id)
    if not project:
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: int, data: ProjectUpdate):
    project = await svc.update_project(project_id, **data.model_dump(exclude_none=True))
    if not project:
        raise HTTPException(404, "프로젝트를 찾을 수 없습니다.")
    return project


@router.delete("/{project_id}")
async def delete_project(project_id: int):
    await svc.delete_project(project_id)
    return {"ok": True}
