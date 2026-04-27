import asyncio
from backend.config import settings

_client = None
_semaphore = asyncio.Semaphore(3)


def _get_client():
    global _client
    if _client is None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY가 .env에 설정되어 있지 않습니다.")
        from openai import AsyncOpenAI
        _client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _client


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
        merged = _merge_user(user_prompt, cacheable_prefix)
        response = await client.chat.completions.create(
            model=model or settings.openai_model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": merged},
            ],
        )
        return response.choices[0].message.content or ""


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
        merged = _merge_user(user_prompt, cacheable_prefix)
        stream = await client.chat.completions.create(
            model=model or settings.openai_model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": merged},
            ],
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta
