"""Image generation via Gemini + auto-save to output/images/{project_slug}/.

Saves PNG + sidecar JSON (prompt, model, project, created_at, size) so the
dashboard gallery can show the prompt and filter by project.

Primary model: gemini-2.5-flash-image
Fallbacks:     gemini-3.1-flash-image-preview, gemini-3-pro-image-preview
Opt-in paid:   imagen-4.0-generate-001 (if IMAGE_MODEL=imagen-*)
"""
import asyncio
import json
import os
import re
from datetime import datetime
from pathlib import Path

from backend.config import settings
from backend.ai.providers.gemini_provider import _get_client


OUTPUT_ROOT = Path(__file__).resolve().parent.parent.parent / "output" / "images"
DEFAULT_SLUG = "_unassigned"

_DEFAULT_MODEL = os.environ.get("IMAGE_MODEL", "gemini-2.5-flash-image")
_FALLBACK_CHAIN = [
    _DEFAULT_MODEL,
    "gemini-3.1-flash-image-preview",
    "gemini-3-pro-image-preview",
]


def _slugify(text: str, max_len: int = 40) -> str:
    text = re.sub(r"\s+", "-", text.strip())
    text = re.sub(r"[^\w가-힣\-]", "", text, flags=re.UNICODE)
    return text[:max_len] or "image"


def _safe_project_slug(s: str | None) -> str:
    if not s:
        return DEFAULT_SLUG
    clean = re.sub(r"[^\w\-]", "", s)
    return clean[:60] or DEFAULT_SLUG


def _project_dir(slug: str | None) -> Path:
    d = OUTPUT_ROOT / _safe_project_slug(slug)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _extract_image_bytes(response) -> bytes | None:
    candidates = getattr(response, "candidates", None) or []
    for cand in candidates:
        content = getattr(cand, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                return inline.data
    return None


async def generate_image(
    prompt: str,
    filename_hint: str = "",
    *,
    project_slug: str | None = None,
    model: str | None = None,
) -> dict:
    if not settings.google_api_key:
        raise RuntimeError("GOOGLE_API_KEY가 .env에 설정되어 있지 않습니다.")

    slug = _safe_project_slug(project_slug)
    out_dir = _project_dir(slug)
    client = _get_client()

    chain = [model] if model else list(_FALLBACK_CHAIN)
    last_exc: BaseException | None = None
    image_bytes: bytes | None = None
    used_model = ""

    for m in chain:
        try:
            def _call(mm=m):
                return client.models.generate_content(model=mm, contents=prompt)
            response = await asyncio.to_thread(_call)
            image_bytes = _extract_image_bytes(response)
            if image_bytes:
                used_model = m
                break
            last_exc = RuntimeError(f"{m}: 이미지가 응답에 없음 (text-only)")
        except Exception as e:
            last_exc = e
            msg = str(e)
            if "RESOURCE_EXHAUSTED" in msg or "429" in msg or "NOT_FOUND" in msg or "404" in msg:
                continue
            raise

    if not image_bytes:
        raise RuntimeError(f"이미지 생성 실패: {last_exc}")

    ts = _timestamp()
    s = _slugify(filename_hint or prompt)
    filename = f"{ts}__{s}.png"
    png_path = out_dir / filename
    meta_path = out_dir / f"{filename}.json"

    png_path.write_bytes(image_bytes)
    meta = {
        "filename": filename,
        "project": slug,
        "prompt": prompt,
        "model": used_model,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "size_bytes": len(image_bytes),
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def list_images(project_slug: str | None = None) -> list[dict]:
    """If project_slug is given, list only that project's images;
    otherwise walk every project subdirectory.
    """
    if not OUTPUT_ROOT.exists():
        return []
    scan_dirs: list[Path] = []
    if project_slug:
        d = OUTPUT_ROOT / _safe_project_slug(project_slug)
        if d.exists():
            scan_dirs = [d]
    else:
        scan_dirs = [d for d in OUTPUT_ROOT.iterdir() if d.is_dir()]

    records: list[dict] = []
    for d in scan_dirs:
        slug = d.name
        for png in d.glob("*.png"):
            meta_path = d / f"{png.name}.json"
            if meta_path.exists():
                try:
                    rec = json.loads(meta_path.read_text(encoding="utf-8"))
                except Exception:
                    rec = {}
            else:
                rec = {}
            rec.setdefault("filename", png.name)
            rec.setdefault("project", slug)
            rec.setdefault("prompt", "")
            rec.setdefault("model", "")
            rec.setdefault("size_bytes", png.stat().st_size)
            rec.setdefault(
                "created_at",
                datetime.fromtimestamp(png.stat().st_mtime).isoformat(timespec="seconds"),
            )
            records.append(rec)
    records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return records


def delete_image(filename: str, project_slug: str | None = None) -> bool:
    if "/" in filename or "\\" in filename or ".." in filename:
        return False
    candidates: list[Path] = []
    if project_slug:
        candidates = [OUTPUT_ROOT / _safe_project_slug(project_slug) / filename]
    else:
        candidates = [d / filename for d in OUTPUT_ROOT.iterdir() if d.is_dir()]
    for png in candidates:
        if png.exists() and png.suffix.lower() == ".png":
            meta = png.parent / f"{png.name}.json"
            png.unlink()
            if meta.exists():
                meta.unlink()
            return True
    return False
