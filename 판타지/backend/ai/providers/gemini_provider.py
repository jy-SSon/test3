"""Gemini provider — new google-genai SDK."""
import asyncio
from backend.config import settings

_client = None
_semaphore = asyncio.Semaphore(3)

_RETRY_STATUSES = (429, 500, 502, 503, 504)
_MAX_RETRIES = 5


async def _retry(callable_, *, label: str):
    last_exc = None
    for attempt in range(_MAX_RETRIES):
        try:
            return await callable_()
        except Exception as e:
            status = getattr(e, "code", None) or getattr(e, "status_code", None)
            msg = str(e)
            retryable = status in _RETRY_STATUSES or "429" in msg or "503" in msg or "UNAVAILABLE" in msg or "RESOURCE_EXHAUSTED" in msg
            if not retryable or attempt == _MAX_RETRIES - 1:
                raise
            wait = min(60, 2 ** attempt * 5)
            if "RESOURCE_EXHAUSTED" in msg or "429" in msg:
                wait = 65
            print(f"  ⟳ Gemini {label} {type(e).__name__} — {wait}s 후 재시도 ({attempt+1}/{_MAX_RETRIES})")
            await asyncio.sleep(wait)
            last_exc = e
    raise last_exc


def _get_client():
    global _client
    if _client is None:
        if not settings.google_api_key:
            raise RuntimeError("GOOGLE_API_KEY가 .env에 설정되어 있지 않습니다.")
        from google import genai
        _client = genai.Client(api_key=settings.google_api_key)
    return _client


def _config(system_prompt: str, max_tokens: int, model: str):
    from google.genai import types
    # Gemma models don't support system_instruction — merged into contents by caller.
    if model.startswith("gemma"):
        return types.GenerateContentConfig(max_output_tokens=max_tokens, temperature=0.8)
    return types.GenerateContentConfig(
        system_instruction=system_prompt,
        max_output_tokens=max_tokens,
        temperature=0.8,
    )


def _build_contents(system_prompt: str, user_prompt: str, model: str) -> str:
    if model.startswith("gemma") and system_prompt:
        return f"{system_prompt}\n\n---\n\n{user_prompt}"
    return user_prompt


def _merge_user(user_prompt: str, cacheable_prefix: str | None) -> str:
    if cacheable_prefix:
        return f"{cacheable_prefix}\n\n---\n\n{user_prompt}"
    return user_prompt


async def generate(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 4096,
    model: str | None = None,
    *,
    cacheable_prefix: str | None = None,
) -> str:
    async with _semaphore:
        client = _get_client()

        m = model or settings.gemini_model
        merged_user = _merge_user(user_prompt, cacheable_prefix)

        async def _call():
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=m,
                contents=_build_contents(system_prompt, merged_user, m),
                config=_config(system_prompt, max_tokens, m),
            )
            return response.text or ""

        return await _retry(_call, label="generate")


async def embed(texts: list[str], model: str = "gemini-embedding-001") -> list[list[float]]:
    """Batch-embed texts via Gemini embedding API. Returns list of float vectors."""
    async with _semaphore:
        client = _get_client()

        async def _call():
            from google.genai import types
            # google-genai SDK supports list input for embed_content
            resp = await asyncio.to_thread(
                client.models.embed_content,
                model=model,
                contents=texts,
            )
            return [e.values for e in resp.embeddings]

        return await _retry(_call, label="embed")


async def generate_stream(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 4096,
    model: str | None = None,
    *,
    cacheable_prefix: str | None = None,
):
    async with _semaphore:
        client = _get_client()

        m = model or settings.gemini_model
        merged_user = _merge_user(user_prompt, cacheable_prefix)

        def _iter():
            return list(client.models.generate_content_stream(
                model=m,
                contents=_build_contents(system_prompt, merged_user, m),
                config=_config(system_prompt, max_tokens, m),
            ))

        async def _call():
            return await asyncio.to_thread(_iter)

        chunks = await _retry(_call, label="stream")
        for chunk in chunks:
            text = getattr(chunk, "text", None)
            if text:
                yield text
