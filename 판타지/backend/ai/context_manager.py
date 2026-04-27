from backend.db import repositories as repo


async def build_world_context(project_id: int) -> str:
    world = await repo.get_world(project_id)
    if not world:
        return "세계관이 아직 설정되지 않았습니다."
    parts = []
    if world["name"]:
        parts.append(f"세계 이름: {world['name']}")
    if world["geography"]:
        parts.append(f"지리: {world['geography']}")
    if world["magic_system"]:
        parts.append(f"마법 체계: {world['magic_system']}")
    if world["races"]:
        parts.append(f"종족: {world['races']}")
    if world["politics"]:
        parts.append(f"정치: {world['politics']}")
    if world["history"]:
        parts.append(f"역사: {world['history']}")
    if world["culture"]:
        parts.append(f"문화: {world['culture']}")
    return "\n".join(parts) if parts else "세계관이 아직 설정되지 않았습니다."


async def build_character_context(project_id: int) -> str:
    characters = await repo.get_characters(project_id)
    if not characters:
        return "등록된 캐릭터가 없습니다."
    parts = []
    for c in characters:
        lines = [f"[{c['name']}] ({c['role']})"]
        if c["appearance"]:
            lines.append(f"  외모: {c['appearance']}")
        if c["personality"]:
            lines.append(f"  성격: {c['personality']}")
        if c["abilities"]:
            lines.append(f"  능력: {c['abilities']}")
        if c["speech_style"]:
            lines.append(f"  말투: {c['speech_style']}")
        if c["motivation"]:
            lines.append(f"  동기: {c['motivation']}")
        parts.append("\n".join(lines))

    relationships = await repo.get_relationships(project_id)
    if relationships:
        char_map = {c["id"]: c["name"] for c in characters}
        rel_lines = ["관계:"]
        for r in relationships:
            n1 = char_map.get(r["character_id_1"], "?")
            n2 = char_map.get(r["character_id_2"], "?")
            rel_lines.append(f"  {n1} ↔ {n2}: {r['relationship_type']} ({r['description']})")
        parts.append("\n".join(rel_lines))

    return "\n\n".join(parts)


async def build_plot_context(project_id: int) -> str:
    arcs = await repo.get_plot_arcs(project_id)
    if not arcs:
        return "플롯이 아직 설정되지 않았습니다."
    parts = []
    for arc in arcs:
        lines = [f"[{arc['title']}] ({arc['structure_type']})"]
        if arc["description"]:
            lines.append(f"  {arc['description']}")
        events = await repo.get_plot_events(project_id, arc["id"])
        for ev in events:
            ch = f" → 제{ev['target_chapter']}장" if ev["target_chapter"] else ""
            lines.append(f"  - [{ev['event_type']}] {ev['title']}{ch}: {ev['description']}")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


async def build_chapter_events(project_id: int, chapter_number: int) -> str:
    events = await repo.get_plot_events(project_id)
    matched = [e for e in events if e["target_chapter"] == chapter_number]
    if not matched:
        return "이번 챕터에 배정된 특정 이벤트가 없습니다. 자연스럽게 이야기를 전개하세요."
    return "\n".join(f"- [{e['event_type']}] {e['title']}: {e['description']}" for e in matched)


async def build_previous_summaries(project_id: int, current_chapter: int) -> str:
    """이전 장 요약 빌드.

    memory_facts 테이블에 데이터가 있으면 벡터 검색 기반 top-k 선별 주입.
    없으면 종전처럼 요약 전체를 나열 (fallback).
    """
    chapters = await repo.get_chapters(project_id)
    prev = [c for c in chapters if c["chapter_number"] < current_chapter and c["summary"]]
    if not prev:
        return "이전 챕터가 없습니다. (첫 번째 챕터)"

    # Try vector retrieval first
    try:
        facts = await repo.get_memory_facts(project_id, before_chapter=current_chapter)
    except Exception:
        facts = []

    if facts:
        from backend.ai.memory_retriever import retrieve_relevant_facts, format_facts_as_context
        # Build query from current chapter title + scheduled events
        current = await repo.get_chapter_by_number(project_id, current_chapter)
        title = (current or {}).get("title") or f"제{current_chapter}장"
        events = await repo.get_plot_events(project_id)
        ev_lines = [f"{e['title']}: {e['description']}" for e in events if e["target_chapter"] == current_chapter]
        query = f"{title}\n" + "\n".join(ev_lines)
        try:
            retrieved = await retrieve_relevant_facts(
                project_id, current_chapter, query,
                top_k=20, min_recent_window=3,
            )
            return format_facts_as_context(retrieved)
        except Exception as e:
            print(f"  ⚠ fact 검색 실패 ({type(e).__name__}) — 전체 요약 fallback")

    # Fallback: 기존 방식
    older = prev[:-2] if len(prev) > 2 else []
    if not older:
        return "이전 요약 없음 (초반부 챕터)"
    lines = []
    for c in older:
        lines.append(f"제{c['chapter_number']}장 ({c['title']}): {c['summary']}")
    return "\n\n".join(lines)


async def build_recent_chapters(project_id: int, current_chapter: int) -> str:
    chapters = await repo.get_chapters(project_id)
    prev = [c for c in chapters if c["chapter_number"] < current_chapter and c["content"]]
    recent = prev[-2:] if len(prev) >= 2 else prev
    if not recent:
        return "이전 챕터 본문이 없습니다. (첫 번째 챕터)"
    parts = []
    for c in recent:
        content = c["content"]
        # Limit each chapter to ~6000 chars to stay within context budget
        if len(content) > 6000:
            content = content[:6000] + "\n... (이하 생략)"
        parts.append(f"── 제{c['chapter_number']}장: {c['title']} ──\n{content}")
    return "\n\n".join(parts)
