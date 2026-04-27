"""
에테르의 뿌리 25장 배치 생성 + 선택적 멀티 AI 교차감수.

흐름 (장당):
  1) Claude 로 본문 스트리밍 생성 (서사 역할)
  2) Claude 로 요약 생성
  3) (선택) Gemini 로 고증/일관성 검사 → 리포트 출력
  4) (선택) GPT 로 문체 퇴고 → 새 버전 저장, 본문 교체

사용법:
  python -m scripts.generate_all                    # 1~25장 전체, 고증만 (퇴고 OFF)
  python -m scripts.generate_all --from 1 --to 3   # 특정 범위
  python -m scripts.generate_all --apply-style      # 문체 퇴고까지 적용
  python -m scripts.generate_all --no-review        # 교차감수 생략 (본문만)
  python -m scripts.generate_all --length 9500      # 장당 목표 글자수 변경
  python -m scripts.generate_all --dry-run          # 실행 계획만 출력

주의: 매 장마다 Claude + (옵션으로) Gemini·GPT 호출이 발생합니다 — 실제 비용이 청구됩니다.
"""
import argparse
import asyncio
import sys
import time
from pathlib import Path

from backend.database import init_db
from backend.db import repositories as repo
from backend.services import chapter_service
from backend.services import review_service


TITLE = "에테르의 뿌리"


async def find_project_id() -> int:
    projects = await repo.get_projects()
    for p in projects:
        if p["title"] == TITLE:
            return p["id"]
    raise SystemExit(f"프로젝트 '{TITLE}' 가 없습니다. 먼저 `python -m scripts.seed_ether` 실행.")


async def generate_chapter(project_id: int, chapter_number: int, target_length: int, save_dir: Path | None, multipass: bool = False, max_passes: int = 4):
    chapter = await repo.get_chapter_by_number(project_id, chapter_number)
    title = chapter["title"] if chapter else ""
    print(f"\n┌─ Ch.{chapter_number:02d} {title}")
    mode = f"멀티패스 최대 {max_passes}회" if multipass else "단일 패스"
    print(f"│  [1/2] 서사 생성 중… (target ≈ {target_length}자, {mode})")
    t0 = time.time()

    instructions = (
        "이 장은 단행본 1권의 한 장으로 약 " + str(target_length) + "자 분량. "
        "한국어 문예적 리듬. 대화와 묘사를 섞어 호흡을 조절. "
        "설정집의 풍자 장치(녹슨 황금 동상, 금박 파편, '우리의 산소를 먼저', '평화의 불꽃' 등)를 "
        "자연스럽게 살리되 남발하지 말 것."
    )

    if multipass:
        gen = chapter_service.generate_chapter_multipass(
            project_id=project_id,
            chapter_number=chapter_number,
            title=title,
            instructions=instructions,
            target_length=target_length,
            max_passes=max_passes,
        )
    else:
        gen = chapter_service.generate_chapter_stream(
            project_id=project_id,
            chapter_number=chapter_number,
            title=title,
            instructions=instructions,
            target_length=target_length,
        )

    printed = 0
    async for chunk in gen:
        if chunk and not chunk.startswith("\n\n[SUMMARY_DONE]"):
            printed += len(chunk)
            sys.stdout.write(".")
            sys.stdout.flush()
    elapsed = time.time() - t0
    print(f"\n│  ✓ 생성 완료 — 약 {printed}자, {elapsed:.1f}s")

    ch = await repo.get_chapter_by_number(project_id, chapter_number)
    if save_dir and ch and ch.get("content"):
        save_dir.mkdir(parents=True, exist_ok=True)
        path = save_dir / f"ch{chapter_number:02d}_{ch['title'].replace(' ','_').replace('/','_')[:40]}.md"
        path.write_text(f"# 제{chapter_number}장  {ch['title']}\n\n{ch['content']}\n", encoding="utf-8")
        print(f"│  💾 {path}")
    return ch


async def review_chapter(project_id: int, chapter_id: int, apply_style: bool):
    print(f"│  [2/2] 교차감수 (Gemini 고증{' + GPT 퇴고' if apply_style else ''})…")
    try:
        result = await review_service.review_chapter(chapter_id, apply_style=apply_style)
    except Exception as e:
        print(f"│  ⚠ 감수 스킵: {type(e).__name__}: {e}")
        return
    c = result.get("consistency") or {}
    ok = c.get("ok", False)
    issues = c.get("issues") or []
    mark = "✓" if ok else "⚠"
    print(f"│  {mark} Gemini: {'문제 없음' if ok else str(len(issues)) + '건 지적'}")
    for iss in issues[:5]:
        print(f"│     · [{iss.get('severity','?')}] {iss.get('category','?')} — {iss.get('note','')[:80]}")
    if result.get("style_applied"):
        print(f"│  ✓ GPT 퇴고 적용 ({result.get('polished_length')}자), 원본은 버전 히스토리에 보관")


async def run(args):
    await init_db()
    project_id = await find_project_id()
    print(f"프로젝트: {TITLE} (id={project_id})")
    print(f"범위: 제{args.from_}장 ~ 제{args.to}장 / 장당 목표 {args.length}자")
    print(f"교차감수: {'OFF' if args.no_review else 'ON'}" + (" (+ 문체 퇴고)" if args.apply_style else ""))

    if args.dry_run:
        print("DRY-RUN — 실제 API 호출은 하지 않음.")
        return

    export_dir = Path("data/exports/에테르의_뿌리") if args.save_md else None

    total_t0 = time.time()
    for n in range(args.from_, args.to + 1):
        ch = await generate_chapter(
            project_id, n, args.length, export_dir,
            multipass=args.multipass, max_passes=args.max_passes,
        )
        if ch and not args.no_review:
            await review_chapter(project_id, ch["id"], apply_style=args.apply_style)
        print("└─ 완료\n")
        # 짧은 간격으로 rate-limit 여유
        await asyncio.sleep(args.delay)

    print(f"\n🎉 전체 완료 — 총 {time.time()-total_t0:.1f}s")


def parse_args():
    p = argparse.ArgumentParser(description="에테르의 뿌리 25장 배치 생성")
    p.add_argument("--from", dest="from_", type=int, default=1)
    p.add_argument("--to", type=int, default=25)
    p.add_argument("--length", type=int, default=9500, help="장당 목표 글자수 (기본 9500)")
    p.add_argument("--no-review", action="store_true", help="Gemini 고증 감수 스킵")
    p.add_argument("--apply-style", action="store_true", help="GPT 문체 퇴고까지 적용")
    p.add_argument("--save-md", action="store_true", help="각 장을 data/exports 에 .md 로도 저장")
    p.add_argument("--delay", type=float, default=2.0, help="장 간 대기 초 (rate-limit 여유)")
    p.add_argument("--multipass", action="store_true", help="장이 짧으면 이어쓰기로 목표 분량까지 확장")
    p.add_argument("--max-passes", type=int, default=4, help="멀티패스 최대 반복 수")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
