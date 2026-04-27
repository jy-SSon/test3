"""Dashboard aggregation — reads current DB state and returns snapshots
for Home (system-wide), project-detail, and facts-detail views.
"""
import os
from backend.db import repositories as repo


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


async def _resolve_project_ref(ref: str | int | None) -> dict | None:
    """Resolve a project by (int id | slug | None=first available)."""
    if ref is None:
        projects = await repo.get_projects()
        return projects[0] if projects else None
    if isinstance(ref, int):
        return await repo.get_project(ref)
    if isinstance(ref, str):
        if ref.isdigit():
            p = await repo.get_project(int(ref))
            if p:
                return p
        return await repo.get_project_by_slug(ref)
    return None


async def _project_snapshot(project: dict) -> dict:
    pid = project["id"]
    chapters_raw = await repo.get_chapters(pid)
    facts_raw = await repo.get_memory_facts(pid)
    chars_raw = await repo.get_characters(pid)
    arcs_raw = await repo.get_plot_arcs(pid)
    events_raw = await repo.get_plot_events(pid)
    rels_raw = await repo.get_relationships(pid)

    chapters = [
        {
            "n": c["chapter_number"],
            "title": c.get("title") or f"제{c['chapter_number']}장",
            "len": len(c.get("content") or ""),
            "facts": sum(1 for f in facts_raw if f["source_chapter"] == c["chapter_number"]),
            "status": c.get("status") or "draft",
            "created_at": c.get("created_at") or "",
            "updated_at": c.get("updated_at") or "",
        }
        for c in chapters_raw
    ]

    by_type: dict[str, int] = {}
    for f in facts_raw:
        t = f.get("fact_type") or "unknown"
        by_type[t] = by_type.get(t, 0) + 1

    characters = [
        {"id": ch.get("id"), "name": ch.get("name") or "?", "role": ch.get("role") or ""}
        for ch in chars_raw
    ]

    # Plot arcs with their events
    plot_arcs = []
    for arc in arcs_raw:
        arc_events = [
            {
                "id": e.get("id"),
                "title": e.get("title") or "",
                "description": e.get("description") or "",
                "event_type": e.get("event_type") or "일반",
                "target_chapter": e.get("target_chapter"),
                "sort_order": e.get("sort_order", 0),
            }
            for e in events_raw
            if e.get("arc_id") == arc.get("id")
        ]
        plot_arcs.append({
            "id": arc.get("id"),
            "title": arc.get("title") or "",
            "structure_type": arc.get("structure_type") or "",
            "events": arc_events,
        })

    # Character relationships
    relationships = [
        {
            "id": r.get("id"),
            "character_id_1": r.get("character_id_1"),
            "character_id_2": r.get("character_id_2"),
            "relationship_type": r.get("relationship_type") or "",
            "description": r.get("description") or "",
        }
        for r in rels_raw
    ]

    # Average chapter length
    total_len = sum(c["len"] for c in chapters)
    chapter_avg_len = round(total_len / len(chapters)) if chapters else 0

    max_ch = max((c["n"] for c in chapters), default=0)
    target_chapters = project.get("target_chapters") or _env_int("DASHBOARD_TARGET_CHAPTERS", max_ch)
    target_length = project.get("target_length") or _env_int("DASHBOARD_TARGET_LENGTH", 9500)

    return {
        "project": {
            "id": pid,
            "slug": project.get("slug") or str(pid),
            "title": project.get("title") or "(untitled)",
            "target_chapters": target_chapters,
            "target_length": target_length,
            "genre": project.get("genre") or "",
            "updated_at": project.get("updated_at"),
        },
        "chapters": chapters,
        "facts": {"total": len(facts_raw), "by_type": by_type},
        "characters": characters,
        "plot_arcs": plot_arcs,
        "relationships": relationships,
        "chapter_avg_len": chapter_avg_len,
    }


async def get_snapshot(project_ref: str | int | None = None) -> dict:
    project = await _resolve_project_ref(project_ref)
    if not project:
        return {
            "project": {"title": "(no project)", "target_chapters": 0, "target_length": 0, "slug": ""},
            "chapters": [], "facts": {"total": 0, "by_type": {}}, "characters": [],
            "plot_arcs": [], "relationships": [], "chapter_avg_len": 0,
        }
    return await _project_snapshot(project)


async def get_facts(project_ref: str | int | None = None) -> dict:
    project = await _resolve_project_ref(project_ref)
    if not project:
        return {"project_id": None, "project_slug": None, "facts": []}
    pid = project["id"]
    facts_raw = await repo.get_memory_facts(pid)
    facts = [
        {
            "id": f["id"],
            "source_chapter": f["source_chapter"],
            "fact_type": f.get("fact_type") or "unknown",
            "subject": f.get("subject") or "",
            "content": f.get("content") or "",
        }
        for f in facts_raw
    ]
    return {"project_id": pid, "project_slug": project.get("slug"), "facts": facts}


# ─── System-wide stats (Home) ───

async def get_system_stats() -> dict:
    """Aggregate across all projects + external assets (images)."""
    from backend.ai import image_generator
    projects = await repo.get_projects()

    project_summaries = []
    total_chapters = 0
    total_chars = 0
    total_facts = 0

    for p in projects:
        pid = p["id"]
        chapters = await repo.get_chapters(pid)
        facts = await repo.get_memory_facts(pid)
        chars = sum(len(c.get("content") or "") for c in chapters)
        project_summaries.append({
            "id": pid,
            "slug": p.get("slug") or str(pid),
            "title": p.get("title") or "(untitled)",
            "genre": p.get("genre") or "",
            "chapters": len(chapters),
            "target_chapters": p.get("target_chapters") or 0,
            "total_chars": chars,
            "target_length": p.get("target_length") or 0,
            "facts": len(facts),
            "updated_at": p.get("updated_at"),
            "created_at": p.get("created_at"),
        })
        total_chapters += len(chapters)
        total_chars += chars
        total_facts += len(facts)

    images_all = image_generator.list_images()
    total_images = len(images_all)
    images_by_project: dict[str, int] = {}
    for img in images_all:
        slug = img.get("project") or "_unassigned"
        images_by_project[slug] = images_by_project.get(slug, 0) + 1

    # telemetry summary (may be zero if never logged)
    gen_stats = await _generation_stats()

    return {
        "system": {
            "project_count": len(projects),
            "total_chapters": total_chapters,
            "total_chars": total_chars,
            "total_facts": total_facts,
            "total_images": total_images,
            "generations": gen_stats["count"],
            "tokens_total": gen_stats["tokens_total"],
            "cost_usd_total": gen_stats["cost_usd_total"],
        },
        "projects": project_summaries,
        "images_by_project": images_by_project,
    }


async def _generation_stats() -> dict:
    from backend.database import get_db
    db = await get_db()
    try:
        cur = await db.execute(
            "SELECT COUNT(*) c, COALESCE(SUM(tokens_in+tokens_out),0) t, COALESCE(SUM(cost_usd),0) u FROM generation_log"
        )
        row = await cur.fetchone()
        return {
            "count": row["c"] if row else 0,
            "tokens_total": row["t"] if row else 0,
            "cost_usd_total": float(row["u"]) if row else 0.0,
        }
    finally:
        await db.close()
