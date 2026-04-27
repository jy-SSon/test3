# 에테르의 뿌리 — 집필 파이프라인

단행본 1권(25장, 약 240,000자) 자동화 워크플로.

## 역할 분담

| 역할 | 모델 | 파일 |
|---|---|---|
| 서사 (본문 집필) | Claude Sonnet 4.5 | `backend/ai/providers/anthropic_provider.py` |
| 고증 (일관성 검증) | Gemini 2.5 Pro | `backend/ai/providers/gemini_provider.py` |
| 문체 (퇴고) | GPT-4.1 | `backend/ai/providers/openai_provider.py` |

`.env` 에서 `PROVIDER_FOR_NARRATIVE=openai` 식으로 재매핑 가능.

## 실행 순서

```bash
# 0) 의존성
pip install -r requirements.txt

# 1) .env 에 세 API 키
#   ANTHROPIC_API_KEY=...
#   GOOGLE_API_KEY=...
#   OPENAI_API_KEY=...

# 2) 환경 점검
python -m scripts.preflight

# 3) 설정집 시드 (최초 1회)
python -m scripts.seed_ether
#   이미 시드되어 있으면: python -m scripts.seed_ether --reset

# 4) 배치 생성 — 우선 1장만 시험
python -m scripts.generate_all --from 1 --to 1 --save-md

# 5) 만족하면 전체 25장
python -m scripts.generate_all --save-md

# 6) 문체 퇴고까지 붙이려면
python -m scripts.generate_all --apply-style --save-md
```

## 옵션

- `--length 9500` — 장당 목표 글자수
- `--no-review` — 고증 감수 생략 (본문만)
- `--apply-style` — GPT 퇴고를 본문에 적용 (원본은 버전 보존)
- `--save-md` — 각 장을 `data/exports/에테르의_뿌리/chNN_*.md` 로 저장
- `--delay 2.0` — 장 사이 대기 초
- `--dry-run` — 실행 계획만 출력

## 재생성/감수만 돌리기

UI (http://localhost:8000) → 챕터 선택 → **재생성** / **AI 교차감수** 버튼.
