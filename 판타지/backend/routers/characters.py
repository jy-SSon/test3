from fastapi import APIRouter, HTTPException
from backend.models.character import (
    CharacterCreate, CharacterUpdate, CharacterResponse,
    RelationshipCreate, RelationshipResponse, CharacterGenerateRequest,
)
from backend.services import character_service as svc

router = APIRouter()


@router.get("", response_model=list[CharacterResponse])
async def list_characters(project_id: int):
    return await svc.list_characters(project_id)


@router.post("", response_model=CharacterResponse)
async def create_character(project_id: int, data: CharacterCreate):
    return await svc.create_character(project_id, **data.model_dump())


@router.post("/generate", response_model=CharacterResponse)
async def generate_character(project_id: int, data: CharacterGenerateRequest):
    try:
        return await svc.generate_character(project_id, data.role, data.keywords)
    except Exception as e:
        raise HTTPException(500, f"캐릭터 생성 실패: {str(e)}")


# ─── Relationships (before /{character_id} to avoid path conflicts) ───

@router.get("/relationships/all", response_model=list[RelationshipResponse])
async def list_relationships(project_id: int):
    return await svc.list_relationships(project_id)


@router.post("/relationships", response_model=RelationshipResponse)
async def create_relationship(project_id: int, data: RelationshipCreate):
    return await svc.create_relationship(
        project_id, data.character_id_1, data.character_id_2,
        data.relationship_type, data.description,
    )


@router.delete("/relationships/{relationship_id}")
async def delete_relationship(project_id: int, relationship_id: int):
    await svc.delete_relationship(relationship_id)
    return {"ok": True}


# ─── Individual character routes ───

@router.get("/{character_id}", response_model=CharacterResponse)
async def get_character(project_id: int, character_id: int):
    char = await svc.get_character(character_id)
    if not char:
        raise HTTPException(404, "캐릭터를 찾을 수 없습니다.")
    return char


@router.put("/{character_id}", response_model=CharacterResponse)
async def update_character(project_id: int, character_id: int, data: CharacterUpdate):
    char = await svc.update_character(character_id, **data.model_dump(exclude_none=True))
    if not char:
        raise HTTPException(404, "캐릭터를 찾을 수 없습니다.")
    return char


@router.delete("/{character_id}")
async def delete_character(project_id: int, character_id: int):
    await svc.delete_character(character_id)
    return {"ok": True}
