from pydantic import BaseModel


class PlotArcCreate(BaseModel):
    title: str
    structure_type: str = "3막 구조"
    description: str = ""


class PlotArcUpdate(BaseModel):
    title: str | None = None
    structure_type: str | None = None
    description: str | None = None


class PlotArcResponse(BaseModel):
    id: int
    project_id: int
    title: str
    structure_type: str
    description: str
    sort_order: int
    created_at: str


class PlotEventCreate(BaseModel):
    arc_id: int
    title: str
    description: str = ""
    event_type: str = "일반"
    target_chapter: int | None = None
    sort_order: int = 0


class PlotEventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    event_type: str | None = None
    target_chapter: int | None = None
    sort_order: int | None = None


class PlotEventResponse(BaseModel):
    id: int
    arc_id: int
    project_id: int
    title: str
    description: str
    event_type: str
    target_chapter: int | None
    sort_order: int
    created_at: str


class PlotGenerateRequest(BaseModel):
    structure_type: str = "3막 구조"
    num_chapters: int = 10
