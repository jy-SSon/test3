from fastapi import APIRouter, Query
from backend.database import get_db
from backend.db import repositories as repo

router = APIRouter()


@router.get("")
async def telemetry(
    project: str | None = Query(None, description="project slug or id; omit for all projects"),
    limit: int = Query(100, ge=1, le=1000),
):
    """Recent generation events + rollups by (provider, model, role)."""
    project_id = None
    if project:
        if project.isdigit():
            p = await repo.get_project(int(project))
        else:
            p = await repo.get_project_by_slug(project)
        if p:
            project_id = p["id"]

    db = await get_db()
    try:
        where = "" if project_id is None else "WHERE project_id = ?"
        args: tuple = () if project_id is None else (project_id,)

        cur = await db.execute(
            f"SELECT * FROM generation_log {where} ORDER BY id DESC LIMIT ?",
            args + (limit,),
        )
        recent = [dict(r) for r in await cur.fetchall()]

        cur = await db.execute(
            f"""SELECT provider, model, role,
                       COUNT(*) n,
                       COALESCE(SUM(tokens_in),0) ti,
                       COALESCE(SUM(tokens_out),0) tout,
                       COALESCE(SUM(cost_usd),0) cost,
                       AVG(latency_ms) avg_latency
                FROM generation_log {where}
                GROUP BY provider, model, role
                ORDER BY n DESC""",
            args,
        )
        rollup = [dict(r) for r in await cur.fetchall()]

        cur = await db.execute(
            f"SELECT COUNT(*) n, COALESCE(SUM(cost_usd),0) total_cost FROM generation_log {where}",
            args,
        )
        totals = dict((await cur.fetchone()) or {})
    finally:
        await db.close()

    return {
        "project_id": project_id,
        "totals": totals,
        "rollup": rollup,
        "recent": recent,
    }
