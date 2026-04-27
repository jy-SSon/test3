import json
from datetime import datetime
from backend.database import get_db


def _row_to_dict(row):
    if row is None:
        return None
    return dict(row)


def _rows_to_list(rows):
    return [dict(r) for r in rows]


# ─── Projects ───

async def create_project(
    title: str,
    genre: str = "판타지",
    description: str = "",
    slug: str | None = None,
    target_chapters: int = 0,
    target_length: int = 0,
):
    from backend.database import _autoslug  # avoid top-level circular
    db = await get_db()
    try:
        final_slug = slug or _autoslug(title) or ""
        # ensure uniqueness — append _2, _3, ... on collision
        if final_slug:
            base = final_slug
            n = 2
            while True:
                cur = await db.execute("SELECT id FROM projects WHERE slug = ?", (final_slug,))
                if not await cur.fetchone():
                    break
                final_slug = f"{base}_{n}"
                n += 1
        cursor = await db.execute(
            "INSERT INTO projects (title, genre, description, slug, target_chapters, target_length) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (title, genre, description, final_slug or None, target_chapters, target_length),
        )
        await db.commit()
        row = await db.execute("SELECT * FROM projects WHERE id = ?", (cursor.lastrowid,))
        return _row_to_dict(await row.fetchone())
    finally:
        await db.close()


async def get_project_by_slug(slug: str):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM projects WHERE slug = ?", (slug,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def get_projects():
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM projects ORDER BY updated_at DESC")
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


async def get_project(project_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def update_project(project_id: int, **kwargs):
    db = await get_db()
    try:
        fields = {k: v for k, v in kwargs.items() if v is not None}
        if not fields:
            return await get_project(project_id)
        fields["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [project_id]
        await db.execute(f"UPDATE projects SET {set_clause} WHERE id = ?", values)
        await db.commit()
        cursor = await db.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def delete_project(project_id: int):
    db = await get_db()
    try:
        await db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        await db.commit()
    finally:
        await db.close()


# ─── World Settings ───

async def get_world(project_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM world_settings WHERE project_id = ?", (project_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def upsert_world(project_id: int, **kwargs):
    db = await get_db()
    try:
        existing = await get_world(project_id)
        now = datetime.now().isoformat()
        if existing:
            fields = {k: v for k, v in kwargs.items() if v is not None}
            fields["updated_at"] = now
            set_clause = ", ".join(f"{k} = ?" for k in fields)
            values = list(fields.values()) + [project_id]
            await db.execute(f"UPDATE world_settings SET {set_clause} WHERE project_id = ?", values)
        else:
            kwargs["project_id"] = project_id
            kwargs["created_at"] = now
            kwargs["updated_at"] = now
            cols = ", ".join(kwargs.keys())
            placeholders = ", ".join("?" for _ in kwargs)
            await db.execute(f"INSERT INTO world_settings ({cols}) VALUES ({placeholders})", list(kwargs.values()))
        await db.commit()
        return await get_world(project_id)
    finally:
        await db.close()


# ─── Characters ───

async def create_character(project_id: int, **kwargs):
    db = await get_db()
    try:
        kwargs["project_id"] = project_id
        cols = ", ".join(kwargs.keys())
        placeholders = ", ".join("?" for _ in kwargs)
        cursor = await db.execute(f"INSERT INTO characters ({cols}) VALUES ({placeholders})", list(kwargs.values()))
        await db.commit()
        row = await db.execute("SELECT * FROM characters WHERE id = ?", (cursor.lastrowid,))
        return _row_to_dict(await row.fetchone())
    finally:
        await db.close()


async def get_characters(project_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM characters WHERE project_id = ? ORDER BY id", (project_id,))
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


async def get_character(character_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM characters WHERE id = ?", (character_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def update_character(character_id: int, **kwargs):
    db = await get_db()
    try:
        fields = {k: v for k, v in kwargs.items() if v is not None}
        if not fields:
            return await get_character(character_id)
        fields["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [character_id]
        await db.execute(f"UPDATE characters SET {set_clause} WHERE id = ?", values)
        await db.commit()
        cursor = await db.execute("SELECT * FROM characters WHERE id = ?", (character_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def delete_character(character_id: int):
    db = await get_db()
    try:
        await db.execute("DELETE FROM characters WHERE id = ?", (character_id,))
        await db.commit()
    finally:
        await db.close()


# ─── Character Relationships ───

async def create_relationship(project_id: int, character_id_1: int, character_id_2: int, relationship_type: str, description: str = ""):
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO character_relationships (project_id, character_id_1, character_id_2, relationship_type, description) VALUES (?, ?, ?, ?, ?)",
            (project_id, character_id_1, character_id_2, relationship_type, description),
        )
        await db.commit()
        row = await db.execute("SELECT * FROM character_relationships WHERE id = ?", (cursor.lastrowid,))
        return _row_to_dict(await row.fetchone())
    finally:
        await db.close()


async def get_relationships(project_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM character_relationships WHERE project_id = ?", (project_id,))
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


async def delete_relationship(relationship_id: int):
    db = await get_db()
    try:
        await db.execute("DELETE FROM character_relationships WHERE id = ?", (relationship_id,))
        await db.commit()
    finally:
        await db.close()


# ─── Plot Arcs ───

async def create_plot_arc(project_id: int, title: str, structure_type: str = "3막 구조", description: str = ""):
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO plot_arcs (project_id, title, structure_type, description) VALUES (?, ?, ?, ?)",
            (project_id, title, structure_type, description),
        )
        await db.commit()
        row = await db.execute("SELECT * FROM plot_arcs WHERE id = ?", (cursor.lastrowid,))
        return _row_to_dict(await row.fetchone())
    finally:
        await db.close()


async def get_plot_arcs(project_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM plot_arcs WHERE project_id = ? ORDER BY sort_order", (project_id,))
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


async def update_plot_arc(arc_id: int, **kwargs):
    db = await get_db()
    try:
        fields = {k: v for k, v in kwargs.items() if v is not None}
        if not fields:
            cursor = await db.execute("SELECT * FROM plot_arcs WHERE id = ?", (arc_id,))
            return _row_to_dict(await cursor.fetchone())
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [arc_id]
        await db.execute(f"UPDATE plot_arcs SET {set_clause} WHERE id = ?", values)
        await db.commit()
        cursor = await db.execute("SELECT * FROM plot_arcs WHERE id = ?", (arc_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def delete_plot_arc(arc_id: int):
    db = await get_db()
    try:
        await db.execute("DELETE FROM plot_arcs WHERE id = ?", (arc_id,))
        await db.commit()
    finally:
        await db.close()


# ─── Plot Events ───

async def create_plot_event(project_id: int, arc_id: int, title: str, **kwargs):
    db = await get_db()
    try:
        kwargs["project_id"] = project_id
        kwargs["arc_id"] = arc_id
        kwargs["title"] = title
        cols = ", ".join(kwargs.keys())
        placeholders = ", ".join("?" for _ in kwargs)
        cursor = await db.execute(f"INSERT INTO plot_events ({cols}) VALUES ({placeholders})", list(kwargs.values()))
        await db.commit()
        row = await db.execute("SELECT * FROM plot_events WHERE id = ?", (cursor.lastrowid,))
        return _row_to_dict(await row.fetchone())
    finally:
        await db.close()


async def get_plot_events(project_id: int, arc_id: int | None = None):
    db = await get_db()
    try:
        if arc_id:
            cursor = await db.execute(
                "SELECT * FROM plot_events WHERE project_id = ? AND arc_id = ? ORDER BY sort_order",
                (project_id, arc_id),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM plot_events WHERE project_id = ? ORDER BY sort_order",
                (project_id,),
            )
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


async def update_plot_event(event_id: int, **kwargs):
    db = await get_db()
    try:
        fields = {k: v for k, v in kwargs.items() if v is not None}
        if not fields:
            cursor = await db.execute("SELECT * FROM plot_events WHERE id = ?", (event_id,))
            return _row_to_dict(await cursor.fetchone())
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [event_id]
        await db.execute(f"UPDATE plot_events SET {set_clause} WHERE id = ?", values)
        await db.commit()
        cursor = await db.execute("SELECT * FROM plot_events WHERE id = ?", (event_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def delete_plot_event(event_id: int):
    db = await get_db()
    try:
        await db.execute("DELETE FROM plot_events WHERE id = ?", (event_id,))
        await db.commit()
    finally:
        await db.close()


# ─── Chapters ───

async def create_chapter(project_id: int, chapter_number: int, title: str = ""):
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO chapters (project_id, chapter_number, title) VALUES (?, ?, ?)",
            (project_id, chapter_number, title),
        )
        await db.commit()
        row = await db.execute("SELECT * FROM chapters WHERE id = ?", (cursor.lastrowid,))
        return _row_to_dict(await row.fetchone())
    finally:
        await db.close()


async def get_chapters(project_id: int):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM chapters WHERE project_id = ? ORDER BY chapter_number",
            (project_id,),
        )
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


async def get_chapter(chapter_id: int):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM chapters WHERE id = ?", (chapter_id,))
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def get_chapter_by_number(project_id: int, chapter_number: int):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM chapters WHERE project_id = ? AND chapter_number = ?",
            (project_id, chapter_number),
        )
        return _row_to_dict(await cursor.fetchone())
    finally:
        await db.close()


async def update_chapter(chapter_id: int, **kwargs):
    db = await get_db()
    try:
        fields = {k: v for k, v in kwargs.items() if v is not None}
        if not fields:
            return await get_chapter(chapter_id)
        if "content" in fields:
            fields["word_count"] = len(fields["content"])
        fields["updated_at"] = datetime.now().isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [chapter_id]
        await db.execute(f"UPDATE chapters SET {set_clause} WHERE id = ?", values)
        await db.commit()
        return await get_chapter(chapter_id)
    finally:
        await db.close()


async def delete_chapter(chapter_id: int):
    db = await get_db()
    try:
        await db.execute("DELETE FROM chapters WHERE id = ?", (chapter_id,))
        await db.commit()
    finally:
        await db.close()


# ─── Chapter Versions ───

async def create_chapter_version(chapter_id: int, content: str, summary: str = ""):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT COALESCE(MAX(version_number), 0) + 1 as next_ver FROM chapter_versions WHERE chapter_id = ?",
            (chapter_id,),
        )
        row = await cursor.fetchone()
        next_ver = row["next_ver"]
        cursor = await db.execute(
            "INSERT INTO chapter_versions (chapter_id, version_number, content, summary) VALUES (?, ?, ?, ?)",
            (chapter_id, next_ver, content, summary),
        )
        await db.commit()
        row = await db.execute("SELECT * FROM chapter_versions WHERE id = ?", (cursor.lastrowid,))
        return _row_to_dict(await row.fetchone())
    finally:
        await db.close()


async def get_chapter_versions(chapter_id: int):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM chapter_versions WHERE chapter_id = ? ORDER BY version_number DESC",
            (chapter_id,),
        )
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


# ─── Memory Facts (vector retrieval) ───

async def create_memory_fact(
    project_id: int,
    source_chapter: int,
    fact_type: str,
    subject: str,
    content: str,
    embedding: bytes | None = None,
):
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO memory_facts (project_id, source_chapter, fact_type, subject, content, embedding) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (project_id, source_chapter, fact_type, subject, content, embedding),
        )
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def get_memory_facts(project_id: int, before_chapter: int | None = None):
    db = await get_db()
    try:
        if before_chapter is not None:
            cursor = await db.execute(
                "SELECT * FROM memory_facts WHERE project_id = ? AND source_chapter < ? ORDER BY source_chapter, id",
                (project_id, before_chapter),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM memory_facts WHERE project_id = ? ORDER BY source_chapter, id",
                (project_id,),
            )
        return _rows_to_list(await cursor.fetchall())
    finally:
        await db.close()


async def delete_memory_facts_for_chapter(project_id: int, source_chapter: int):
    db = await get_db()
    try:
        await db.execute(
            "DELETE FROM memory_facts WHERE project_id = ? AND source_chapter = ?",
            (project_id, source_chapter),
        )
        await db.commit()
    finally:
        await db.close()
