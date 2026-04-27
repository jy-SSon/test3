"""실제 생성 전에 환경/키/패키지를 점검한다.

사용법: python -m scripts.preflight
"""
import importlib
import sys
from backend.config import settings


REQUIRED_PACKAGES = [
    ("anthropic", "Claude API"),
    ("google.genai", "Gemini API (google-genai)"),
    ("openai", "OpenAI API"),
    ("aiosqlite", "SQLite async driver"),
    ("fastapi", "Web framework"),
]


def check_packages() -> list[str]:
    missing = []
    for mod, label in REQUIRED_PACKAGES:
        try:
            importlib.import_module(mod)
            print(f"  ✓ {mod}  ({label})")
        except ImportError:
            print(f"  ✗ {mod}  ({label}) — 설치 필요")
            missing.append(mod)
    return missing


def check_keys() -> list[str]:
    missing = []
    pairs = [
        ("ANTHROPIC_API_KEY", settings.anthropic_api_key, "서사/요약/기본 생성 (Claude)"),
        ("GOOGLE_API_KEY",    settings.google_api_key,    "고증/일관성 검증 (Gemini)"),
        ("OPENAI_API_KEY",    settings.openai_api_key,    "문체 퇴고 (GPT)"),
    ]
    for name, val, role in pairs:
        ok = bool(val) and not val.startswith("your-")
        mark = "✓" if ok else "✗"
        masked = (val[:6] + "…" + val[-4:]) if ok else "(미설정)"
        print(f"  {mark} {name:20s} {masked:20s}  → {role}")
        if not ok:
            missing.append(name)
    return missing


def main():
    print("=" * 60)
    print(" Preflight — 멀티 AI 소설 생성 환경 점검")
    print("=" * 60)

    print("\n[1] 필수 패키지")
    missing_pkgs = check_packages()

    print("\n[2] API 키 (.env)")
    missing_keys = check_keys()

    print("\n[3] 모델 ID (config / .env 오버라이드 가능)")
    print(f"  Claude  (narrative/summary): {settings.claude_model}")
    print(f"  Gemini  (consistency):       {settings.gemini_model}")
    print(f"  OpenAI  (style polish):      {settings.openai_model}")

    print("\n" + "=" * 60)
    if missing_pkgs:
        print(f" ⚠ 누락 패키지 {len(missing_pkgs)}개 — pip install -r requirements.txt")
    if missing_keys:
        print(f" ⚠ 누락 API 키 {len(missing_keys)}개 — .env 에 설정 필요")
        print(f"    (고증·문체 키가 없으면 교차감수는 건너뛰어도 본문 생성은 가능)")
    if not missing_pkgs and not missing_keys:
        print(" ✅ 모든 점검 통과 — python -m scripts.generate_all 로 배치 시작 가능")
    print("=" * 60)

    sys.exit(1 if missing_pkgs else 0)


if __name__ == "__main__":
    main()
