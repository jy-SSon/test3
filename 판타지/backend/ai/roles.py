"""
역할별 공급자 라우팅.

- narrative  (서사/본문): Claude (감성·긴 호흡)
- consistency (고증/검증): Gemini (세계관·타임라인·캐릭터 일관성)
- style       (문체/퇴고): GPT (한국어 문장 다듬기)
- summary     (요약):     Claude (기본)
- worldbuild  (설정 생성): Claude (기본)

.env에서 PROVIDER_FOR_<role>=claude|gemini|openai 로 오버라이드 가능.
"""
import os

_DEFAULTS = {
    "narrative": "claude",
    "consistency": "gemini",
    "style": "openai",
    "summary": "claude",
    "worldbuild": "claude",
    "character": "claude",
    "plot": "claude",
}


def provider_for(role: str) -> str:
    env_key = f"PROVIDER_FOR_{role.upper()}"
    return (os.getenv(env_key) or _DEFAULTS.get(role, "claude")).lower()
