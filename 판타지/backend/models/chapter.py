from pydantic import BaseModel


class ChapterCreate(BaseModel):
    chapter_number: int
    title: str = ""


class ChapterUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    summary: str | None = None
    status: str | None = None


class ChapterResponse(BaseModel):
    id: int
    project_id: int
    chapter_number: int
    title: str
    content: str
    summary: str
    word_count: int
    status: str
    created_at: str
    updated_at: str


class ChapterVersionResponse(BaseModel):
    id: int
    chapter_id: int
    version_number: int
    content: str
    summary: str
    created_at: str


class ChapterGenerateRequest(BaseModel):
    chapter_number: int
    title: str = ""
    instructions: str = ""
    target_length: int = 3000


class ChapterRegenerateRequest(BaseModel):
    instructions: str = ""
    target_length: int = 3000
