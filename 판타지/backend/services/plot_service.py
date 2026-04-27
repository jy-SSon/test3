import json
from backend.db import repositories as repo
from backend.ai.client import generate_text
from backend.ai.context_manager import build_world_context, build_character_context
from backend.ai.prompts import PLOT_SYSTEM, PLOT_USER


async def list_arcs(project_id: int):
    return await repo.get_plot_arcs(project_id)


async def create_arc(project_id: int, title: str, structure_type: str = "3막 구조", description: str = ""):
    return await repo.create_plot_arc(project_id, title, structure_type, description)


async def update_arc(arc_id: int, **kwargs):
    return await repo.update_plot_arc(arc_id, **kwargs)


async def delete_arc(arc_id: int):
    await repo.delete_plot_arc(arc_id)


async def list_events(project_id: int, arc_id: int | None = None):
    return await repo.get_plot_events(project_id, arc_id)


async def create_event(project_id: int, arc_id: int, title: str, **kwargs):
    return await repo.create_plot_event(project_id, arc_id, title, **kwargs)


async def update_event(event_id: int, **kwargs):
    return await repo.update_plot_event(event_id, **kwargs)


async def delete_event(event_id: int):
    await repo.delete_plot_event(event_id)


async def generate_plot(project_id: int, structure_type: str = "3막 구조", num_chapters: int = 10):
    world_summary = await build_world_context(project_id)
    characters_summary = await build_character_context(project_id)

    prompt = PLOT_USER.format(
        world_summary=world_summary,
        characters_summary=characters_summary,
        structure_type=structure_type,
        num_chapters=num_chapters,
    )
    result = await generate_text(PLOT_SYSTEM, prompt, max_tokens=3000)

    try:
        text = result.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]
        data = json.loads(text)
    except json.JSONDecodeError:
        start = result.find("{")
        end = result.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(result[start:end])
        else:
            raise ValueError("AI 응답을 파싱할 수 없습니다.")

    created_arcs = []
    for i, arc_data in enumerate(data.get("arcs", [])):
        arc = await repo.create_plot_arc(
            project_id,
            arc_data["title"],
            structure_type,
            arc_data.get("description", ""),
        )
        for j, event_data in enumerate(arc_data.get("events", [])):
            await repo.create_plot_event(
                project_id,
                arc["id"],
                event_data["title"],
                description=event_data.get("description", ""),
                event_type=event_data.get("event_type", "일반"),
                target_chapter=event_data.get("target_chapter"),
                sort_order=j,
            )
        created_arcs.append(arc)

    return created_arcs
