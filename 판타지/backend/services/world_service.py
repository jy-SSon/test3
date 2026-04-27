import json
from backend.db import repositories as repo
from backend.ai.client import generate_text
from backend.ai.prompts import WORLD_SYSTEM, WORLD_USER


async def get_world(project_id: int):
    return await repo.get_world(project_id)


async def save_world(project_id: int, **kwargs):
    return await repo.upsert_world(project_id, **kwargs)


async def generate_world(project_id: int, theme: str = "중세 판타지", keywords: str = ""):
    prompt = WORLD_USER.format(theme=theme, keywords=keywords)
    result = await generate_text(WORLD_SYSTEM, prompt, max_tokens=2048)

    # Parse JSON from response
    try:
        # Handle potential markdown code blocks in response
        text = result.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]
        data = json.loads(text)
    except json.JSONDecodeError:
        # Try to extract JSON from the response
        start = result.find("{")
        end = result.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(result[start:end])
        else:
            raise ValueError("AI 응답을 파싱할 수 없습니다.")

    return await repo.upsert_world(project_id, **data)
