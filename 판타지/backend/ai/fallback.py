"""프로바이더 fallback 체인.

역할(role) 별로 (provider_name, model_or_none) 튜플 리스트를 정의.
첫 항목에서 429/RESOURCE_EXHAUSTED/UNAVAILABLE/credit-balance 실패 시
자동으로 다음 항목으로 폴백.

환경변수로 오버라이드:
    FALLBACK_CHAIN_NARRATIVE="claude,gemini:gemini-2.5-flash,gemini:gemma-3-27b-it"
    FALLBACK_CHAIN_SUMMARY="gemini:gemini-2.5-flash-lite,gemini:gemma-3-27b-it"

각 항목 포맷: "provider" 또는 "provider:model"
"""
import os
from typing import Optional

# (provider, model) — model=None 이면 프로바이더 기본값 사용
_DEFAULT_CHAINS: dict[str, list[tuple[str, Optional[str]]]] = {
    "narrative": [
        ("claude", None),
        ("gemini", "gemini-2.5-flash"),
        ("gemini", "gemini-2.5-flash-lite"),
        ("gemini", "gemma-3-27b-it"),
        ("gemini", "gemma-3-12b-it"),
    ],
    "summary": [
        ("gemini", "gemini-2.5-flash-lite"),
        ("gemini", "gemma-3-27b-it"),
        ("gemini", "gemma-3-12b-it"),
        ("claude", None),
    ],
    "consistency": [
        ("gemini", "gemini-2.5-flash"),
        ("gemini", "gemini-2.5-flash-lite"),
        ("gemini", "gemma-3-27b-it"),
        ("claude", None),
    ],
    "style": [
        ("openai", None),
        ("claude", None),
        ("gemini", "gemini-2.5-flash"),
    ],
    "worldbuild": [("claude", None), ("gemini", "gemini-2.5-flash")],
    "character":  [("claude", None), ("gemini", "gemini-2.5-flash")],
    "plot":       [("claude", None), ("gemini", "gemini-2.5-flash")],
}


def _parse_chain(s: str) -> list[tuple[str, Optional[str]]]:
    out = []
    for item in s.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" in item:
            p, m = item.split(":", 1)
            out.append((p.strip().lower(), m.strip() or None))
        else:
            out.append((item.lower(), None))
    return out


def chain_for(role: str | None) -> list[tuple[str, Optional[str]]]:
    """role 에 해당하는 fallback 체인 반환. 환경변수 오버라이드 우선."""
    if not role:
        return [("claude", None)]
    env_key = f"FALLBACK_CHAIN_{role.upper()}"
    env_val = os.getenv(env_key)
    if env_val:
        parsed = _parse_chain(env_val)
        if parsed:
            return parsed
    return _DEFAULT_CHAINS.get(role, [("claude", None)])


# 폴백 유발 에러 패턴 (메시지 substring 매칭)
QUOTA_PATTERNS = (
    "429",
    "RESOURCE_EXHAUSTED",
    "UNAVAILABLE",
    "credit balance",
    "insufficient_quota",
    "quota exceeded",
    "overloaded",
)


def is_quota_error(exc: BaseException) -> bool:
    msg = str(exc)
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code in (429, 503, 529):
        return True
    return any(p.lower() in msg.lower() for p in QUOTA_PATTERNS)
