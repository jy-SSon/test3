from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from backend.ai import image_generator

router = APIRouter()


class GenerateRequest(BaseModel):
    prompt: str
    filename_hint: str | None = ""
    model: str | None = None
    project: str | None = None  # project slug; None → _unassigned


@router.get("")
async def list_images(project: str | None = Query(None)):
    return {"images": image_generator.list_images(project_slug=project)}


@router.post("/generate")
async def generate(req: GenerateRequest):
    if not req.prompt or not req.prompt.strip():
        raise HTTPException(400, "프롬프트가 비어 있습니다.")
    try:
        rec = await image_generator.generate_image(
            req.prompt,
            filename_hint=req.filename_hint or "",
            project_slug=req.project,
            model=req.model,
        )
    except Exception as e:
        raise HTTPException(502, f"이미지 생성 실패: {type(e).__name__}: {str(e)[:200]}")
    return rec


@router.delete("/{filename}")
async def delete(filename: str, project: str | None = Query(None)):
    ok = image_generator.delete_image(filename, project_slug=project)
    if not ok:
        raise HTTPException(404, "이미지를 찾을 수 없습니다.")
    return {"ok": True, "filename": filename}
