"""멀티 AI 교차 감수 서비스.

Gemini: 세계관/캐릭터/타임라인 일관성 검증 (JSON 리포트)
OpenAI: 문체 퇴고 (교정본 전체)
"""
import json
import asyncio

from backend.db import repositories as repo
from backend.ai.client import generate_text
from backend.ai.review_prompts import (
    CONSISTENCY_SYSTEM, CONSISTENCY_USER,
    STYLE_SYSTEM, STYLE_USER,
)
from backend.ai import context_manager as ctx
from backend.config import settings


async def _consistency_check(project_id: int, chapter: dict) -> dict:
    world_context = await ctx.build_world_context(project_id)
    character_context = await ctx.build_character_context(project_id)
    previous_summaries = await ctx.build_previous_summaries(project_id, chapter["chapter_number"])

    user_prompt = CONSISTENCY_USER.format(
        world_context=world_context,
        character_context=character_context,
        previous_summaries=previous_summaries,
        chapter_number=chapter["chapter_number"],
        chapter_title=chapter.get("title") or f"제{chapter['chapter_number']}장",
        content=chapter["content"],
    )
    raw = await generate_text(
        CONSISTENCY_SYSTEM,
        user_prompt,
        max_tokens=settings.max_tokens_review,
        role="consistency",
    )
    try:
        return json.loads(raw.strip().strip("`").lstrip("json").strip())
    except json.JSONDecodeError:
        return {"ok": False, "issues": [], "verdict": raw[:500], "_raw": True}


async def _style_polish(chapter: dict) -> str:
    user_prompt = STYLE_USER.format(
        chapter_number=chapter["chapter_number"],
        content=chapter["content"],
    )
    return await generate_text(
        STYLE_SYSTEM,
        user_prompt,
        max_tokens=settings.max_tokens_chapter,
        role="style",
    )


async def review_chapter(chapter_id: int, apply_style: bool = False) -> dict:
    """챕터를 Gemini(고증)+GPT(문체)로 교차 감수.

    apply_style=True 면 문체 교정본을 새 버전으로 저장하고 본문을 교체.
    """
    chapter = await repo.get_chapter(chapter_id)
    if not chapter:
        raise ValueError("챕터를 찾을 수 없습니다.")
    if not chapter.get("content"):
        raise ValueError("본문이 비어있는 챕터는 감수할 수 없습니다.")

    consistency_task = _consistency_check(chapter["project_id"], chapter)
    style_task = _style_polish(chapter) if apply_style else None

    if style_task is not None:
        consistency_report, polished = await asyncio.gather(consistency_task, style_task)
    else:
        consistency_report = await consistency_task
        polished = None

    result = {
        "chapter_id": chapter_id,
        "chapter_number": chapter["chapter_number"],
        "consistency": consistency_report,
        "style_applied": False,
    }

    if polished:
        await repo.create_chapter_version(chapter_id, chapter["content"], chapter.get("summary") or "")
        await repo.update_chapter(chapter_id, content=polished)
        result["style_applied"] = True
        result["polished_length"] = len(polished)

    return result
