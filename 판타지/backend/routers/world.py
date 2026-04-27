from fastapi import APIRouter, HTTPException
from backend.models.world import WorldSettingUpdate, WorldSettingResponse, WorldGenerateRequest
from backend.services import world_service as svc

router = APIRouter()


@router.get("", response_model=WorldSettingResponse | None)
async def get_world(project_id: int):
    return await svc.get_world(project_id)


@router.put("")
async def save_world(project_id: int, data: WorldSettingUpdate):
    result = await svc.save_world(project_id, **data.model_dump())
    return result


@router.post("/generate")
async def generate_world(project_id: int, data: WorldGenerateRequest):
    try:
        result = await svc.generate_world(project_id, data.theme, data.keywords)
        return result
    except Exception as e:
        raise HTTPException(500, f"세계관 생성 실패: {str(e)}")
