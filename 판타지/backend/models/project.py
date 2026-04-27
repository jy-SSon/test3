from pydantic import BaseModel
from datetime import datetime


class ProjectCreate(BaseModel):
    title: str
    genre: str = "판타지"
    description: str = ""
    slug: str | None = None
    target_chapters: int = 0
    target_length: int = 0


class ProjectUpdate(BaseModel):
    title: str | None = None
    genre: str | None = None
    description: str | None = None
    slug: str | None = None
    target_chapters: int | None = None
    target_length: int | None = None


class ProjectResponse(BaseModel):
    id: int
    title: str
    genre: str
    description: str
    slug: str | None = None
    target_chapters: int | None = 0
    target_length: int | None = 0
    created_at: str
    updated_at: str
