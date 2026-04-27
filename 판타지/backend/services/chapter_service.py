import asyncio
import os

from backend.db import repositories as repo
from backend.ai.client import generate_text, generate_text_stream
from backend.ai.prompts import (
    CHAPTER_SYSTEM,
    CHAPTER_USER_STATIC,
    CHAPTER_USER_DYNAMIC,
    SUMMARY_SYSTEM,
    SUMMARY_USER,
)
from backend.ai import context_manager as ctx
from backend.config import settings


async def list_chapters(project_id: int):
    return await repo.get_chapters(project_id)


async def get_chapter(chapter_id: int):
    return await repo.get_chapter(chapter_id)


async def create_chapter(project_id: int, chapter_number: int, title: str = ""):
    return await repo.create_chapter(project_id, chapter_number, title)


async def update_chapter(chapter_id: int, **kwargs):
    return await repo.update_chapter(chapter_id, **kwargs)


async def delete_chapter(chapter_id: int):
    await repo.delete_chapter(chapter_id)


async def get_versions(chapter_id: int):
    return await repo.get_chapter_versions(chapter_id)


async def _build_chapter_prompt(project_id: int, chapter_number: int, title: str, instructions: str, target_length: int):
    """Cache-optimized split.

    returns (system, cacheable_prefix, dynamic_suffix)
    - cacheable_prefix: 세계관·캐릭터·플롯 (장마다 거의 동일 → 캐시 대상)
    - dynamic_suffix:   관련 과거 기록·최근 본문·이번 장 지시 (매번 변경)
    """
    world_context = await ctx.build_world_context(project_id)
    character_context = await ctx.build_character_context(project_id)
    plot_context = await ctx.build_plot_context(project_id)
    chapter_events = await ctx.build_chapter_events(project_id, chapter_number)
    previous_summaries = await ctx.build_previous_summaries(project_id, chapter_number)
    recent_chapters = await ctx.build_recent_chapters(project_id, chapter_number)

    cacheable_prefix = CHAPTER_USER_STATIC.format(
        world_context=world_context,
        character_context=character_context,
        plot_context=plot_context,
    )
    dynamic_suffix = CHAPTER_USER_DYNAMIC.format(
        chapter_number=chapter_number,
        chapter_title=title or f"제{chapter_number}장",
        chapter_events=chapter_events,
        previous_summaries=previous_summaries,
        recent_chapters=recent_chapters,
        instructions=instructions or "없음",
        target_length=target_length,
    )
    return CHAPTER_SYSTEM, cacheable_prefix, dynamic_suffix


def _auto_extract_enabled() -> bool:
    return os.environ.get("AUTO_EXTRACT_FACTS", "1").lower() in ("1", "true", "yes")


async def _run_fact_extraction(project_id: int, chapter_id: int):
    """장 저장 후 백그라운드 fact 추출. 실패해도 조용히 넘어감."""
    if not _auto_extract_enabled():
        return
    try:
        from backend.ai.memory_extractor import extract_facts_from_chapter
        ch = await repo.get_chapter(chapter_id)
        if not ch or not ch.get("content"):
            return
        facts = await extract_facts_from_chapter(project_id, ch)
        print(f"  🧠 제{ch['chapter_number']}장 → {len(facts)}개 fact 저장")
    except Exception as e:
        print(f"  ⚠ fact 자동 추출 실패 ({type(e).__name__}: {str(e)[:120]})")


async def generate_chapter_stream(project_id: int, chapter_number: int, title: str = "", instructions: str = "", target_length: int = 3000):
    system_prompt, cacheable_prefix, dynamic_suffix = await _build_chapter_prompt(
        project_id, chapter_number, title, instructions, target_length
    )

    # Create or get chapter record
    existing = await repo.get_chapter_by_number(project_id, chapter_number)
    if existing:
        chapter = existing
        if existing["content"]:
            await repo.create_chapter_version(existing["id"], existing["content"], existing["summary"])
    else:
        chapter = await repo.create_chapter(project_id, chapter_number, title)

    full_text = ""
    async for chunk in generate_text_stream(
        system_prompt, dynamic_suffix,
        max_tokens=settings.max_tokens_chapter,
        role="narrative",
        cacheable_prefix=cacheable_prefix,
    ):
        full_text += chunk
        yield chunk

    await repo.update_chapter(chapter["id"], content=full_text, title=title, status="draft")

    # Summary (fallback chain: gemini-flash-lite → gemma → claude)
    summary = await generate_text(
        SUMMARY_SYSTEM,
        SUMMARY_USER.format(content=full_text),
        max_tokens=settings.max_tokens_summary,
        role="summary",
    )
    await repo.update_chapter(chapter["id"], summary=summary)

    # 자동 fact 추출 (백그라운드, 비동기 fire-and-forget 이지만 로그 남김)
    await _run_fact_extraction(project_id, chapter["id"])

    yield "\n\n[SUMMARY_DONE]"


CONTINUATION_SYSTEM = """당신은 한국어 판타지 소설 전문 작가입니다.
이미 작성된 챕터의 앞부분을 자연스럽게 이어받아 결말까지 완성합니다.

원칙:
1. 앞부분의 문체·어조·시점·리듬을 그대로 유지하세요.
2. 같은 문장을 반복하거나 요약하지 마세요. 바로 다음 장면으로 자연스럽게 이어갑니다.
3. 캐릭터의 말투·성격을 일관되게 유지하세요.
4. 장의 결말에 여운이 남도록 끝맺음을 다듬으세요.
5. 순수한 소설 본문만 작성하세요. 메타 설명·주석·요약 금지.
6. "(이어서)" 같은 표시도 쓰지 마세요 — 본문 바로 이어서 시작하세요."""


async def generate_chapter_multipass(
    project_id: int,
    chapter_number: int,
    title: str = "",
    instructions: str = "",
    target_length: int = 9500,
    max_passes: int = 4,
    pass_delay: float = 2.5,
):
    """장을 한 번에 못 채울 경우 여러 패스로 이어쓰며 목표 분량에 수렴."""
    system_prompt, cacheable_prefix, dynamic_suffix = await _build_chapter_prompt(
        project_id, chapter_number, title, instructions, target_length
    )

    existing = await repo.get_chapter_by_number(project_id, chapter_number)
    if existing:
        chapter = existing
        if existing["content"]:
            await repo.create_chapter_version(existing["id"], existing["content"], existing["summary"])
    else:
        chapter = await repo.create_chapter(project_id, chapter_number, title)

    accumulated = ""
    # Pass 1 — main generation (cache 적용)
    async for chunk in generate_text_stream(
        system_prompt, dynamic_suffix,
        max_tokens=settings.max_tokens_chapter,
        role="narrative",
        cacheable_prefix=cacheable_prefix,
    ):
        accumulated += chunk
        yield chunk

    # Continuation passes — cacheable_prefix 재사용 (캐시 hit 기대)
    for pass_no in range(2, max_passes + 1):
        if len(accumulated) >= int(target_length * 0.9):
            break
        remaining = target_length - len(accumulated)
        tail = accumulated[-2500:]
        cont_user = (
            f"다음은 제{chapter_number}장의 앞부분입니다. 이 글을 자연스럽게 이어받아 "
            f"약 {remaining}자 더 써서 장을 완결해주세요. "
            f"반복·요약·재시작 없이 본문 바로 이어서 시작하세요.\n\n"
            f"─── 앞부분 ───\n{tail}\n─── 여기서 이어서 ───\n"
        )
        await asyncio.sleep(pass_delay)
        async for chunk in generate_text_stream(
            CONTINUATION_SYSTEM, cont_user,
            max_tokens=settings.max_tokens_chapter,
            role="narrative",
            cacheable_prefix=cacheable_prefix,
        ):
            accumulated += chunk
            yield chunk

    await repo.update_chapter(chapter["id"], content=accumulated, title=title, status="draft")

    summary = await generate_text(
        SUMMARY_SYSTEM,
        SUMMARY_USER.format(content=accumulated),
        max_tokens=settings.max_tokens_summary,
        role="summary",
    )
    await repo.update_chapter(chapter["id"], summary=summary)

    await _run_fact_extraction(project_id, chapter["id"])

    yield "\n\n[SUMMARY_DONE]"


async def regenerate_chapter_stream(chapter_id: int, instructions: str = "", target_length: int = 3000):
    chapter = await repo.get_chapter(chapter_id)
    if not chapter:
        raise ValueError("챕터를 찾을 수 없습니다.")

    if chapter["content"]:
        await repo.create_chapter_version(chapter_id, chapter["content"], chapter["summary"])

    async for chunk in generate_chapter_stream(
        chapter["project_id"],
        chapter["chapter_number"],
        chapter["title"],
        instructions,
        target_length,
    ):
        yield chunk
