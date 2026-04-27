import aiosqlite
from pathlib import Path
from backend.config import settings

DB_PATH = settings.database_url

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    genre TEXT DEFAULT '판타지',
    description TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS world_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL UNIQUE,
    name TEXT DEFAULT '',
    geography TEXT DEFAULT '',
    magic_system TEXT DEFAULT '',
    races TEXT DEFAULT '',
    politics TEXT DEFAULT '',
    history TEXT DEFAULT '',
    culture TEXT DEFAULT '',
    extra TEXT DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    role TEXT DEFAULT '조연',
    age TEXT DEFAULT '',
    appearance TEXT DEFAULT '',
    personality TEXT DEFAULT '',
    background TEXT DEFAULT '',
    abilities TEXT DEFAULT '',
    speech_style TEXT DEFAULT '',
    motivation TEXT DEFAULT '',
    extra TEXT DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS character_relationships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    character_id_1 INTEGER NOT NULL,
    character_id_2 INTEGER NOT NULL,
    relationship_type TEXT NOT NULL,
    description TEXT DEFAULT '',
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (character_id_1) REFERENCES characters(id) ON DELETE CASCADE,
    FOREIGN KEY (character_id_2) REFERENCES characters(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS plot_arcs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    structure_type TEXT DEFAULT '3막 구조',
    description TEXT DEFAULT '',
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS plot_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    arc_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    event_type TEXT DEFAULT '일반',
    target_chapter INTEGER,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (arc_id) REFERENCES plot_arcs(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    chapter_number INTEGER NOT NULL,
    title TEXT DEFAULT '',
    content TEXT DEFAULT '',
    summary TEXT DEFAULT '',
    word_count INTEGER DEFAULT 0,
    status TEXT DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chapter_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id INTEGER NOT NULL,
    version_number INTEGER NOT NULL,
    content TEXT DEFAULT '',
    summary TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS memory_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    source_chapter INTEGER NOT NULL,
    fact_type TEXT NOT NULL,
    subject TEXT DEFAULT '',
    content TEXT NOT NULL,
    embedding BLOB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_memory_facts_project_chapter
    ON memory_facts(project_id, source_chapter);

CREATE TABLE IF NOT EXISTS generation_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    role TEXT DEFAULT '',
    provider TEXT DEFAULT '',
    model TEXT DEFAULT '',
    tokens_in INTEGER DEFAULT 0,
    tokens_out INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0,
    latency_ms INTEGER DEFAULT 0,
    status TEXT DEFAULT 'ok',
    error TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_gen_log_project_time
    ON generation_log(project_id, created_at);
"""


# v3 additive migrations — SQLite doesn't support "ADD COLUMN IF NOT EXISTS",
# so we inspect PRAGMA table_info and issue ALTER only for missing columns.
_V3_ADDITIONS = {
    "projects": [
        ("slug", "TEXT"),
        ("target_chapters", "INTEGER DEFAULT 0"),
        ("target_length", "INTEGER DEFAULT 0"),
        ("system_prompt_prefix", "TEXT DEFAULT ''"),
    ],
}

# Known legacy slugs to backfill so existing projects keep working.
_SLUG_BACKFILL = {
    "에테르의 뿌리": "ether_roots",
}


async def _migrate(db):
    for table, cols in _V3_ADDITIONS.items():
        cursor = await db.execute(f"PRAGMA table_info({table})")
        existing = {row["name"] for row in await cursor.fetchall()}
        for name, decl in cols:
            if name not in existing:
                await db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")

    # Backfill slugs: known titles → their slug; then ensure every project has a slug.
    for title, slug in _SLUG_BACKFILL.items():
        await db.execute(
            "UPDATE projects SET slug = ? WHERE title = ? AND (slug IS NULL OR slug = '')",
            (slug, title),
        )
    # Any remaining NULL slug → derived from title (lowercase ASCII, fallback to id)
    cursor = await db.execute("SELECT id, title FROM projects WHERE slug IS NULL OR slug = ''")
    rows = await cursor.fetchall()
    for r in rows:
        s = _autoslug(r["title"]) or f"project_{r['id']}"
        await db.execute("UPDATE projects SET slug = ? WHERE id = ?", (s, r["id"]))

    await db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_projects_slug ON projects(slug) WHERE slug IS NOT NULL")
    await db.commit()


def _autoslug(title: str) -> str:
    import re
    if not title:
        return ""
    t = title.lower().strip()
    t = re.sub(r"[^\w]+", "_", t, flags=re.UNICODE)
    t = re.sub(r"_+", "_", t).strip("_")
    # keep only ASCII letters/digits/underscore; if title was Korean-only, fall back to transliteration-free id
    ascii_t = "".join(c for c in t if c.isascii() and (c.isalnum() or c == "_"))
    return ascii_t[:48]


async def get_db() -> aiosqlite.Connection:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db():
    db = await get_db()
    try:
        await db.executescript(SCHEMA)
        await db.commit()
        await _migrate(db)
    finally:
        await db.close()
