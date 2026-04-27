import json
from backend.db import repositories as repo
from backend.ai.client import generate_text
from backend.ai.context_manager import build_world_context
from backend.ai.prompts import CHARACTER_SYSTEM, CHARACTER_USER


async def list_characters(project_id: int):
    return await repo.get_characters(project_id)


async def get_character(character_id: int):
    return await repo.get_character(character_id)


async def create_character(project_id: int, **kwargs):
    return await repo.create_character(project_id, **kwargs)


async def update_character(character_id: int, **kwargs):
    return await repo.update_character(character_id, **kwargs)


async def delete_character(character_id: int):
    await repo.delete_character(character_id)


async def generate_character(project_id: int, role: str = "주인공", keywords: str = ""):
    world_summary = await build_world_context(project_id)
    prompt = CHARACTER_USER.format(world_summary=world_summary, role=role, keywords=keywords)
    result = await generate_text(CHARACTER_SYSTEM, prompt, max_tokens=1024)

    try:
        text = result.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]
        data = json.loads(text)
    except json.JSONDecodeError:
        start = result.find("{")
        end = result.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(result[start:end])
        else:
            raise ValueError("AI 응답을 파싱할 수 없습니다.")

    return await repo.create_character(project_id, **data)


# ─── Relationships ───

async def list_relationships(project_id: int):
    return await repo.get_relationships(project_id)


async def create_relationship(project_id: int, character_id_1: int, character_id_2: int, relationship_type: str, description: str = ""):
    return await repo.create_relationship(project_id, character_id_1, character_id_2, relationship_type, description)


async def delete_relationship(relationship_id: int):
    await repo.delete_relationship(relationship_id)
