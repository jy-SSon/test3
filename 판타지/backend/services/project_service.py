from backend.db import repositories as repo


async def list_projects():
    return await repo.get_projects()


async def get_project(project_id: int):
    return await repo.get_project(project_id)


async def get_project_by_slug(slug: str):
    return await repo.get_project_by_slug(slug)


async def create_project(
    title: str,
    genre: str = "판타지",
    description: str = "",
    slug: str | None = None,
    target_chapters: int = 0,
    target_length: int = 0,
):
    return await repo.create_project(
        title, genre, description,
        slug=slug, target_chapters=target_chapters, target_length=target_length,
    )


async def update_project(project_id: int, **kwargs):
    return await repo.update_project(project_id, **kwargs)


async def delete_project(project_id: int):
    await repo.delete_project(project_id)
