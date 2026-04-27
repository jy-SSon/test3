import json
from pathlib import Path
from backend.db import repositories as repo
from backend.config import settings


async def export_txt(project_id: int) -> str:
    project = await repo.get_project(project_id)
    chapters = await repo.get_chapters(project_id)

    lines = [f"{'='*60}", f"  {project['title']}", f"  {project['genre']}", f"{'='*60}", ""]

    if project["description"]:
        lines.extend([project["description"], "", ""])

    for ch in chapters:
        if ch["content"]:
            lines.append(f"{'─'*60}")
            lines.append(f"  제{ch['chapter_number']}장: {ch['title']}")
            lines.append(f"{'─'*60}")
            lines.append("")
            lines.append(ch["content"])
            lines.append("")
            lines.append("")

    content = "\n".join(lines)

    export_dir = Path(settings.export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{project['title']}.txt"
    filepath = export_dir / filename

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    return str(filepath)


async def export_json(project_id: int) -> str:
    project = await repo.get_project(project_id)
    world = await repo.get_world(project_id)
    characters = await repo.get_characters(project_id)
    relationships = await repo.get_relationships(project_id)
    arcs = await repo.get_plot_arcs(project_id)
    chapters = await repo.get_chapters(project_id)

    events_by_arc = {}
    for arc in arcs:
        events_by_arc[arc["id"]] = await repo.get_plot_events(project_id, arc["id"])

    data = {
        "project": project,
        "world": world,
        "characters": characters,
        "relationships": relationships,
        "plot": {
            "arcs": [
                {**arc, "events": events_by_arc.get(arc["id"], [])}
                for arc in arcs
            ]
        },
        "chapters": chapters,
    }

    export_dir = Path(settings.export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{project['title']}.json"
    filepath = export_dir / filename

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return str(filepath)
