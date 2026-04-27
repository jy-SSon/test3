from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from backend.services import export_service as svc

router = APIRouter()


@router.get("/txt")
async def export_txt(project_id: int):
    try:
        filepath = await svc.export_txt(project_id)
        return FileResponse(
            filepath,
            media_type="text/plain; charset=utf-8",
            filename=filepath.split("/")[-1].split("\\")[-1],
        )
    except Exception as e:
        raise HTTPException(500, f"내보내기 실패: {str(e)}")


@router.get("/json")
async def export_json(project_id: int):
    try:
        filepath = await svc.export_json(project_id)
        return FileResponse(
            filepath,
            media_type="application/json; charset=utf-8",
            filename=filepath.split("/")[-1].split("\\")[-1],
        )
    except Exception as e:
        raise HTTPException(500, f"내보내기 실패: {str(e)}")
