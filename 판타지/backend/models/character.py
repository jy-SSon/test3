from pydantic import BaseModel


class CharacterCreate(BaseModel):
    name: str
    role: str = "조연"
    age: str = ""
    appearance: str = ""
    personality: str = ""
    background: str = ""
    abilities: str = ""
    speech_style: str = ""
    motivation: str = ""
    extra: str = "{}"


class CharacterUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    age: str | None = None
    appearance: str | None = None
    personality: str | None = None
    background: str | None = None
    abilities: str | None = None
    speech_style: str | None = None
    motivation: str | None = None
    extra: str | None = None


class CharacterResponse(BaseModel):
    id: int
    project_id: int
    name: str
    role: str
    age: str
    appearance: str
    personality: str
    background: str
    abilities: str
    speech_style: str
    motivation: str
    extra: str
    created_at: str
    updated_at: str


class RelationshipCreate(BaseModel):
    character_id_1: int
    character_id_2: int
    relationship_type: str
    description: str = ""


class RelationshipResponse(BaseModel):
    id: int
    project_id: int
    character_id_1: int
    character_id_2: int
    relationship_type: str
    description: str


class CharacterGenerateRequest(BaseModel):
    role: str = "주인공"
    keywords: str = ""
