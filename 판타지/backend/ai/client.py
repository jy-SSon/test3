"""
프로바이더 파사드 + 자동 폴백 체인 + prompt caching 지원.

기존 호출부 호환을 위해 generate_text / generate_text_stream 은 기본값 Claude 로 유지.
role= 을 지정하면 role 별 fallback 체인(fallback.py)을 따른다.

새 인자:
    cacheable_prefix: 프로바이더가 지원하면 캐시 대상 prefix 로 사용 (Anthropic),
                      아니면 user_prompt 앞에 단순 concat.
    use_fallback:     False 면 단일 프로바이더만 사용. 기본 True.
"""
from backend.ai.providers import anthropic_provider, gemini_provider, openai_provider
from backend.ai.roles import provider_for
from backend.ai.fallback import chain_for, is_quota_error
from backend.ai.usage_logger import log_event_fire_and_forget, Timer

_PROVIDERS = {
    "claude": anthropic_provider,
    "anthropic": anthropic_provider,
    "gemini": gemini_provider,
    "google": gemini_provider,
    "openai": openai_provider,
    "gpt": openai_provider,
}


def _resolve(name: str):
    key = (name or "claude").lower()
    if key not in _PROVIDERS:
        raise ValueError(f"알 수 없는 프로바이더: {name}")
    return _PROVIDERS[key]


def _build_chain(
    provider: str | None,
    role: str | None,
    model: str | None,
    use_fallback: bool,
) -> list[tuple[str, str | None]]:
    # 명시적 provider 가 오면 그 하나만 (fallback 체인 사용 안 함)
    if provider:
        return [(provider.lower(), model)]
    # role 기반 체인
    if role and use_fallback:
        chain = list(chain_for(role))
        # 호출자가 model 을 강제 지정하면 1번째 항목 모델을 덮어씀
        if model and chain:
            p0, _ = chain[0]
            chain[0] = (p0, model)
        return chain
    # 단일 진입점 (role 있으나 fallback 비활성)
    p = provider_for(role) if role else "claude"
    return [(p, model)]


async def generate_text(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 4096,
    *,
    provider: str | None = None,
    role: str | None = None,
    model: str | None = None,
    cacheable_prefix: str | None = None,
    use_fallback: bool = True,
) -> str:
    chain = _build_chain(provider, role, model, use_fallback)
    last_exc: BaseException | None = None
    input_text = (cacheable_prefix or "") + (system_prompt or "") + (user_prompt or "")
    for i, (p_name, p_model) in enumerate(chain):
        mod = _resolve(p_name)
        label = f"{p_name}" + (f":{p_model}" if p_model else "")
        with Timer() as t:
            try:
                result = await mod.generate(
                    system_prompt, user_prompt,
                    max_tokens=max_tokens, model=p_model,
                    cacheable_prefix=cacheable_prefix,
                )
            except Exception as e:
                last_exc = e
                log_event_fire_and_forget(
                    role=role or "", provider=p_name, model=p_model or "",
                    input_text=input_text, output_text="",
                    latency_ms=t.elapsed_ms,
                    status="error", error=str(e)[:500],
                )
                if i < len(chain) - 1 and is_quota_error(e):
                    print(f"  ↪ [fallback] {label} 쿼터 실패 → {chain[i+1][0]}:{chain[i+1][1] or '기본'}")
                    continue
                raise
        log_event_fire_and_forget(
            role=role or "", provider=p_name, model=p_model or "",
            input_text=input_text, output_text=result or "",
            latency_ms=t.ms, status="ok",
        )
        return result
    if last_exc:
        raise last_exc
    raise RuntimeError("빈 fallback 체인")


async def generate_text_stream(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 4096,
    *,
    provider: str | None = None,
    role: str | None = None,
    model: str | None = None,
    cacheable_prefix: str | None = None,
    use_fallback: bool = True,
):
    """스트리밍은 첫 청크 전 실패에만 폴백. 청크 수신 후 실패는 재시도 불가."""
    chain = _build_chain(provider, role, model, use_fallback)
    last_exc: BaseException | None = None
    input_text = (cacheable_prefix or "") + (system_prompt or "") + (user_prompt or "")
    for i, (p_name, p_model) in enumerate(chain):
        mod = _resolve(p_name)
        label = f"{p_name}" + (f":{p_model}" if p_model else "")
        got_first = False
        buf: list[str] = []
        with Timer() as t:
            try:
                async for chunk in mod.generate_stream(
                    system_prompt, user_prompt,
                    max_tokens=max_tokens, model=p_model,
                    cacheable_prefix=cacheable_prefix,
                ):
                    if chunk:
                        if not got_first:
                            got_first = True
                        buf.append(chunk)
                    yield chunk
                log_event_fire_and_forget(
                    role=role or "", provider=p_name, model=p_model or "",
                    input_text=input_text, output_text="".join(buf),
                    latency_ms=t.elapsed_ms,
                    status="ok",
                )
                return
            except Exception as e:
                last_exc = e
                log_event_fire_and_forget(
                    role=role or "", provider=p_name, model=p_model or "",
                    input_text=input_text, output_text="".join(buf),
                    latency_ms=t.elapsed_ms,
                    status="error", error=str(e)[:500],
                )
                if not got_first and i < len(chain) - 1 and is_quota_error(e):
                    print(f"  ↪ [fallback] {label} 스트림 시작 전 실패 → {chain[i+1][0]}:{chain[i+1][1] or '기본'}")
                    continue
                raise
    if last_exc:
        raise last_exc
