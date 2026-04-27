"""Lightweight telemetry — records each LLM call to generation_log.

Runs fire-and-forget so logging never blocks or breaks the primary call.
Uses char-count token estimates (1 token ≈ 2.5 chars for Korean-mixed text)
since most provider responses we use don't expose usage metadata through
our current abstraction.
"""
import asyncio
import contextvars
import time

from backend.database import get_db


# USD per 1M tokens (rough blended in/out rates, current pricing sheet).
# Prefix match: first key that the model name starts with wins.
_RATES: list[tuple[str, float]] = [
    ("claude-opus", 15.00),
    ("claude-sonnet", 3.00),
    ("claude-haiku", 0.80),
    ("gemini-2.5-pro", 1.25),
    ("gemini-2.5-flash-lite", 0.04),
    ("gemini-2.5-flash", 0.08),
    ("gemini-3", 1.25),
    ("gemma", 0.0),
    ("gpt-4.1-mini", 0.40),
    ("gpt-4.1", 2.00),
    ("gpt-4o-mini", 0.25),
    ("gpt-4o", 4.00),
    ("gpt-5", 5.00),
    ("text-embedding", 0.02),
    ("gemini-embedding", 0.02),
]

_CONTEXT_PROJECT_ID: contextvars.ContextVar[int | None] = contextvars.ContextVar(
    "usage_logger_project_id", default=None
)


def set_project_context(project_id: int | None) -> None:
    """Set current request's project context; subsequent log_event calls
    inside the same asyncio task pick it up automatically.
    """
    _CONTEXT_PROJECT_ID.set(project_id)


def _rate(model: str) -> float:
    if not model:
        return 0.5
    key = model.lower()
    for prefix, rate in _RATES:
        if key.startswith(prefix):
            return rate
    return 0.5


def estimate_tokens(text: str | None) -> int:
    if not text:
        return 0
    return max(1, int(len(text) / 2.5))


def estimate_cost(model: str, tokens_in: int, tokens_out: int) -> float:
    # treat input+output at the blended rate (rough); sufficient for relative comparison
    return round((tokens_in + tokens_out) / 1_000_000 * _rate(model), 6)


async def _insert(**fields) -> None:
    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO generation_log "
            "(project_id, role, provider, model, tokens_in, tokens_out, cost_usd, latency_ms, status, error) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                fields.get("project_id"),
                fields.get("role") or "",
                fields.get("provider") or "",
                fields.get("model") or "",
                int(fields.get("tokens_in") or 0),
                int(fields.get("tokens_out") or 0),
                float(fields.get("cost_usd") or 0),
                int(fields.get("latency_ms") or 0),
                fields.get("status") or "ok",
                (fields.get("error") or "")[:500],
            ),
        )
        await db.commit()
    finally:
        await db.close()


def log_event_fire_and_forget(
    *,
    role: str = "",
    provider: str = "",
    model: str = "",
    input_text: str = "",
    output_text: str = "",
    latency_ms: int = 0,
    status: str = "ok",
    error: str = "",
    project_id: int | None = None,
) -> None:
    """Schedule an insert without awaiting it.

    If no project_id is passed, try reading the asyncio context var.
    Safe to call from inside other coroutines; never raises.
    """
    try:
        pid = project_id if project_id is not None else _CONTEXT_PROJECT_ID.get()
        tin = estimate_tokens(input_text)
        tout = estimate_tokens(output_text)
        cost = estimate_cost(model, tin, tout)
        asyncio.create_task(_insert(
            project_id=pid,
            role=role, provider=provider, model=model,
            tokens_in=tin, tokens_out=tout, cost_usd=cost,
            latency_ms=latency_ms, status=status, error=error,
        ))
    except Exception:
        # never let telemetry break the primary call
        pass


class Timer:
    __slots__ = ("_t0", "ms")
    def __enter__(self):
        self._t0 = time.perf_counter()
        self.ms = 0
        return self
    def __exit__(self, *exc):
        self.ms = int((time.perf_counter() - self._t0) * 1000)
    @property
    def elapsed_ms(self) -> int:
        # callable before __exit__ (e.g. inside except block)
        return int((time.perf_counter() - self._t0) * 1000)
