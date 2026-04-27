"""장 생성 시 관련 fact 를 top-k 검색."""
import numpy as np

from backend.ai.providers import gemini_provider
from backend.db import repositories as repo
from backend.ai.memory_extractor import _unpack_vec


def _cosine(q: np.ndarray, m: np.ndarray) -> np.ndarray:
    qn = q / (np.linalg.norm(q) + 1e-8)
    mn = m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-8)
    return mn @ qn


async def retrieve_relevant_facts(
    project_id: int,
    current_chapter: int,
    query_text: str,
    top_k: int = 20,
    min_recent_window: int = 3,
) -> list[dict]:
    """현재 장의 쿼리(제목·이벤트·인스트럭션 합본)에 가장 관련 높은 fact top-k 반환.

    - min_recent_window: 최근 N개 장의 fact 는 무조건 포함 (fallback).
    - top_k: 벡터 유사도 기준 상위 K.
    """
    facts = await repo.get_memory_facts(project_id, before_chapter=current_chapter)
    if not facts:
        return []

    # 최근 N장 fact (무조건 포함)
    recent_cutoff = max(0, current_chapter - min_recent_window)
    forced = [f for f in facts if f["source_chapter"] > recent_cutoff]
    forced_ids = {f["id"] for f in forced}

    # 나머지 중 임베딩 있는 것만 유사도 검색
    searchable = [f for f in facts if f["id"] not in forced_ids and f["embedding"]]
    ranked: list[dict] = []
    if searchable and query_text.strip():
        [qvec] = await gemini_provider.embed([query_text])
        q = np.asarray(qvec, dtype=np.float32)
        M = np.stack([_unpack_vec(f["embedding"]) for f in searchable])
        sims = _cosine(q, M)
        order = np.argsort(-sims)[:top_k]
        ranked = [dict(searchable[i], _score=float(sims[i])) for i in order]

    # 장 번호순 정렬로 반환
    combined = sorted(forced + ranked, key=lambda f: (f["source_chapter"], f["id"]))
    return combined


def format_facts_as_context(facts: list[dict]) -> str:
    if not facts:
        return "이전 기록 없음."
    by_chapter: dict[int, list[dict]] = {}
    for f in facts:
        by_chapter.setdefault(f["source_chapter"], []).append(f)
    lines = []
    for ch in sorted(by_chapter):
        lines.append(f"[제{ch}장에서]")
        for f in by_chapter[ch]:
            tag = f["fact_type"]
            subj = f"{f['subject']}: " if f["subject"] else ""
            lines.append(f"  · ({tag}) {subj}{f['content']}")
    return "\n".join(lines)
