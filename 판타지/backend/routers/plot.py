from fastapi import APIRouter, HTTPException
from backend.models.plot import (
    PlotArcCreate, PlotArcUpdate, PlotArcResponse,
    PlotEventCreate, PlotEventUpdate, PlotEventResponse,
    PlotGenerateRequest,
)
from backend.services import plot_service as svc

router = APIRouter()


# ─── Arcs ───

@router.get("/arcs", response_model=list[PlotArcResponse])
async def list_arcs(project_id: int):
    return await svc.list_arcs(project_id)


@router.post("/arcs", response_model=PlotArcResponse)
async def create_arc(project_id: int, data: PlotArcCreate):
    return await svc.create_arc(project_id, data.title, data.structure_type, data.description)


@router.put("/arcs/{arc_id}", response_model=PlotArcResponse)
async def update_arc(project_id: int, arc_id: int, data: PlotArcUpdate):
    return await svc.update_arc(arc_id, **data.model_dump(exclude_none=True))


@router.delete("/arcs/{arc_id}")
async def delete_arc(project_id: int, arc_id: int):
    await svc.delete_arc(arc_id)
    return {"ok": True}


# ─── Events ───

@router.get("/events", response_model=list[PlotEventResponse])
async def list_events(project_id: int, arc_id: int | None = None):
    return await svc.list_events(project_id, arc_id)


@router.post("/events", response_model=PlotEventResponse)
async def create_event(project_id: int, data: PlotEventCreate):
    return await svc.create_event(
        project_id, data.arc_id, data.title,
        description=data.description, event_type=data.event_type,
        target_chapter=data.target_chapter, sort_order=data.sort_order,
    )


@router.put("/events/{event_id}", response_model=PlotEventResponse)
async def update_event(project_id: int, event_id: int, data: PlotEventUpdate):
    return await svc.update_event(event_id, **data.model_dump(exclude_none=True))


@router.delete("/events/{event_id}")
async def delete_event(project_id: int, event_id: int):
    await svc.delete_event(event_id)
    return {"ok": True}


# ─── Generate ───

@router.post("/generate")
async def generate_plot(project_id: int, data: PlotGenerateRequest):
    try:
        arcs = await svc.generate_plot(project_id, data.structure_type, data.num_chapters)
        return {"arcs": arcs}
    except Exception as e:
        raise HTTPException(500, f"플롯 생성 실패: {str(e)}")
