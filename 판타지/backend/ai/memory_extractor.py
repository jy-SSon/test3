"""장 본문에서 구조화된 기억(fact)을 추출하고 임베딩해 DB에 저장.

fact_type 종류:
  - character  : 캐릭터 상태·감정·지식 변화
  - event      : 주요 사건·장면
  - loose_end  : 미해결 복선·떡밥
  - revelation : 드러난 진실·정보
  - setting    : 세계관·장소·오브제 상태 변화
"""
import json
import struct
import numpy as np

from backend.ai.providers import gemini_provider
from backend.ai.client import generate_text
from backend.db import repositories as repo


EXTRACT_SYSTEM = """당신은 소설 장편의 연속성을 관리하는 편집자입니다.
한 장(chapter)을 읽고, 이후 장에서 반드시 기억해야 할 사실을 JSON 배열로 추출합니다.

각 항목은 다음 형식:
{
  "fact_type": "character | event | loose_end | revelation | setting",
  "subject": "관련 캐릭터 이름 또는 오브젝트/장소 (없으면 빈 문자열)",
  "content": "한 문장 요약 — 미래의 작가가 이 장을 다시 읽지 않고도 활용할 만큼 구체적으로"
}

원칙:
- 이 장에서 **새로 등장하거나 바뀐 것**만 기록. 이전부터 알려진 설정 중복 금지.
- 8~15개. 너무 많지도 적지도 않게.
- content 는 한국어, 명료하고 사실적으로.
- 결론적 해석 금지. 관찰 가능한 사실만.
- 반드시 순수 JSON 배열만 출력 (```json 블록도 금지)."""

EXTRACT_USER_TMPL = """── 제{chapter_number}장: {title} ──

{content}

위 장에서 추출할 fact 리스트를 JSON 배열로만 출력."""


def _pack_vec(v: list[float]) -> bytes:
    arr = np.asarray(v, dtype=np.float32)
    return arr.tobytes()


def _unpack_vec(b: bytes) -> np.ndarray:
    return np.frombuffer(b, dtype=np.float32)


async def extract_facts_from_chapter(project_id: int, chapter: dict) -> list[dict]:
    """장 하나에서 fact 리스트 추출. 임베딩 포함해 DB에 저장."""
    content = chapter.get("content") or ""
    if not content.strip():
        return []

    # 1) LLM으로 fact JSON 추출
    user_prompt = EXTRACT_USER_TMPL.format(
        chapter_number=chapter["chapter_number"],
        title=chapter.get("title") or "",
        content=content[:18000],  # 안전 컷
    )
    # Flash-Lite/Gemma 는 thinking 토큰이 없어 출력 잠식이 적음
    import os
    extract_model = os.environ.get("MEMORY_EXTRACT_MODEL", "gemini-2.5-flash-lite")
    raw = await gemini_provider.generate(
        EXTRACT_SYSTEM, user_prompt,
        max_tokens=4096,
        model=extract_model,
    )

    # JSON 파싱 — 모델이 fenced block을 붙이면 벗겨냄
    txt = raw.strip()
    if txt.startswith("```"):
        txt = txt.strip("`")
        if txt.lower().startswith("json"):
            txt = txt[4:]
        txt = txt.strip()
    try:
        facts = json.loads(txt)
    except json.JSONDecodeError:
        # 첫 [ 와 마지막 ] 사이 재시도
        s, e = txt.find("["), txt.rfind("]")
        if s >= 0 and e > s:
            facts = json.loads(txt[s:e+1])
        else:
            print(f"  ⚠ fact JSON 파싱 실패 — 스킵 (제{chapter['chapter_number']}장)")
            return []

    if not isinstance(facts, list):
        return []

    # 2) 임베딩 (배치)
    texts = [
        f"[{f.get('fact_type','')}] {f.get('subject','')}: {f.get('content','')}"
        for f in facts
    ]
    embeddings = await gemini_provider.embed(texts)

    # 3) 기존 같은 장의 fact 삭제 후 재저장 (멱등)
    await repo.delete_memory_facts_for_chapter(project_id, chapter["chapter_number"])

    saved = []
    for f, vec in zip(facts, embeddings):
        fact_type = str(f.get("fact_type", "event"))[:32]
        subject = str(f.get("subject", ""))[:128]
        text = str(f.get("content", "")).strip()
        if not text:
            continue
        await repo.create_memory_fact(
            project_id=project_id,
            source_chapter=chapter["chapter_number"],
            fact_type=fact_type,
            subject=subject,
            content=text,
            embedding=_pack_vec(vec),
        )
        saved.append({"fact_type": fact_type, "subject": subject, "content": text})
    return saved
