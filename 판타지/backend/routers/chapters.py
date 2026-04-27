from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from backend.models.chapter import (
    ChapterCreate, ChapterUpdate, ChapterResponse,
    ChapterVersionResponse, ChapterGenerateRequest, ChapterRegenerateRequest,
)
from backend.services import chapter_service as svc
from backend.services import review_service as review_svc


class ChapterReviewRequest(BaseModel):
    apply_style: bool = False

router = APIRouter()


@router.get("", response_model=list[ChapterResponse])
async def list_chapters(project_id: int):
    return await svc.list_chapters(project_id)


@router.post("", response_model=ChapterResponse)
async def create_chapter(project_id: int, data: ChapterCreate):
    return await svc.create_chapter(project_id, data.chapter_number, data.title)


@router.post("/generate")
async def generate_chapter(project_id: int, data: ChapterGenerateRequest):
    async def event_stream():
        try:
            async for chunk in svc.generate_chapter_stream(
                project_id, data.chapter_number, data.title,
                data.instructions, data.target_length,
            ):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/{chapter_id}", response_model=ChapterResponse)
async def get_chapter(project_id: int, chapter_id: int):
    ch = await svc.get_chapter(chapter_id)
    if not ch:
        raise HTTPException(404, "챕터를 찾을 수 없습니다.")
    return ch


@router.put("/{chapter_id}", response_model=ChapterResponse)
async def update_chapter(project_id: int, chapter_id: int, data: ChapterUpdate):
    ch = await svc.update_chapter(chapter_id, **data.model_dump(exclude_none=True))
    if not ch:
        raise HTTPException(404, "챕터를 찾을 수 없습니다.")
    return ch


@router.delete("/{chapter_id}")
async def delete_chapter(project_id: int, chapter_id: int):
    await svc.delete_chapter(chapter_id)
    return {"ok": True}


@router.get("/{chapter_id}/versions", response_model=list[ChapterVersionResponse])
async def get_versions(project_id: int, chapter_id: int):
    return await svc.get_versions(chapter_id)


@router.post("/{chapter_id}/review")
async def review_chapter(project_id: int, chapter_id: int, data: ChapterReviewRequest):
    try:
        return await review_svc.review_chapter(chapter_id, apply_style=data.apply_style)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(503, str(e))


@router.post("/{chapter_id}/regenerate")
async def regenerate_chapter(project_id: int, chapter_id: int, data: ChapterRegenerateRequest):
    async def event_stream():
        try:
            async for chunk in svc.regenerate_chapter_stream(
                chapter_id, data.instructions, data.target_length,
            ):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
