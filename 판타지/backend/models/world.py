from pydantic import BaseModel


class WorldSettingUpdate(BaseModel):
    name: str = ""
    geography: str = ""
    magic_system: str = ""
    races: str = ""
    politics: str = ""
    history: str = ""
    culture: str = ""
    extra: str = "{}"


class WorldSettingResponse(BaseModel):
    id: int
    project_id: int
    name: str
    geography: str
    magic_system: str
    races: str
    politics: str
    history: str
    culture: str
    extra: str
    created_at: str
    updated_at: str


class WorldGenerateRequest(BaseModel):
    theme: str = "중세 판타지"
    keywords: str = ""
