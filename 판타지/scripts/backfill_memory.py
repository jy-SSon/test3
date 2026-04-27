"""기존 생성된 장에서 memory_facts 를 소급 추출·임베딩.

사용법:
  python -m scripts.backfill_memory                      # 전체 프로젝트
  python -m scripts.backfill_memory --title "에테르의 뿌리"
  python -m scripts.backfill_memory --from 1 --to 25
"""
import argparse
import asyncio
import time

from backend.database import init_db
from backend.db import repositories as repo
from backend.ai.memory_extractor import extract_facts_from_chapter


async def run(args):
    await init_db()
    projects = await repo.get_projects()
    target = [p for p in projects if not args.title or p["title"] == args.title]
    if not target:
        raise SystemExit(f"프로젝트를 찾을 수 없습니다: {args.title}")

    for p in target:
        chapters = await repo.get_chapters(p["id"])
        chapters = [c for c in chapters if c.get("content")]
        if args.from_ is not None:
            chapters = [c for c in chapters if c["chapter_number"] >= args.from_]
        if args.to is not None:
            chapters = [c for c in chapters if c["chapter_number"] <= args.to]

        print(f"\n▣ {p['title']} — {len(chapters)}개 장 처리")
        t0 = time.time()
        total_facts = 0
        for ch in chapters:
            print(f"  · 제{ch['chapter_number']:02d}장 처리 중…", end=" ", flush=True)
            try:
                facts = await extract_facts_from_chapter(p["id"], ch)
                total_facts += len(facts)
                print(f"{len(facts)}개 fact 저장")
            except Exception as e:
                print(f"실패: {type(e).__name__}: {str(e)[:100]}")
            await asyncio.sleep(args.delay)
        print(f"  ✓ 완료 — 총 {total_facts}개 fact, {time.time()-t0:.1f}s")


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default=None)
    ap.add_argument("--from", dest="from_", type=int, default=None)
    ap.add_argument("--to", type=int, default=None)
    ap.add_argument("--delay", type=float, default=2.0)
    return ap.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
