import asyncio
from anthropic import AsyncAnthropic
from backend.config import settings

_client: AsyncAnthropic | None = None
_semaphore = asyncio.Semaphore(3)


def _get_client() -> AsyncAnthropic:
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY가 .env에 설정되어 있지 않습니다.")
        _client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


def _build_messages(user_prompt: str, cacheable_prefix: str | None):
    """cacheable_prefix 가 있으면 prompt caching 적용된 content blocks 반환."""
    if cacheable_prefix:
        return [{
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": cacheable_prefix,
                    "cache_control": {"type": "ephemeral"},
                },
                {"type": "text", "text": user_prompt},
            ],
        }]
    return [{"role": "user", "content": user_prompt}]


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
        response = await client.messages.create(
            model=model or settings.claude_model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=_build_messages(user_prompt, cacheable_prefix),
        )
        return response.content[0].text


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
        async with client.messages.stream(
            model=model or settings.claude_model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=_build_messages(user_prompt, cacheable_prefix),
        ) as stream:
            async for text in stream.text_stream:
                yield text
