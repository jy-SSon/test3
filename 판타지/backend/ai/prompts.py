WORLD_SYSTEM = """당신은 판타지 세계관 전문 설계자입니다.
사용자의 요청에 따라 독창적이고 깊이 있는 판타지 세계관을 한국어로 생성합니다.
반드시 JSON 형식으로 응답하세요. 마크다운이나 코드블록 없이 순수 JSON만 출력하세요."""

WORLD_USER = """다음 테마로 판타지 세계관을 생성해주세요.

테마: {theme}
키워드: {keywords}

다음 JSON 형식으로 응답하세요:
{{
    "name": "세계 이름",
    "geography": "지리적 특성 (대륙, 지형, 기후 등을 상세히 3-5문장)",
    "magic_system": "마법 체계 (원리, 종류, 제한 등을 상세히 3-5문장)",
    "races": "종족 (주요 종족들과 특성을 상세히 3-5문장)",
    "politics": "정치 체제 (국가, 권력 구조 등을 상세히 3-5문장)",
    "history": "역사 (주요 사건, 전쟁, 전설 등을 상세히 3-5문장)",
    "culture": "문화 (관습, 종교, 예술 등을 상세히 3-5문장)"
}}"""

CHARACTER_SYSTEM = """당신은 판타지 캐릭터 전문 설계자입니다.
주어진 세계관에 어울리는 매력적인 캐릭터를 한국어로 생성합니다.
반드시 JSON 형식으로 응답하세요. 마크다운이나 코드블록 없이 순수 JSON만 출력하세요."""

CHARACTER_USER = """다음 세계관에 어울리는 캐릭터를 생성해주세요.

세계관 요약:
{world_summary}

역할: {role}
추가 키워드: {keywords}

다음 JSON 형식으로 응답하세요:
{{
    "name": "캐릭터 이름 (판타지 세계관에 어울리는 이름)",
    "role": "{role}",
    "age": "나이 또는 나이대",
    "appearance": "외모 (3-4문장으로 상세히)",
    "personality": "성격 (3-4문장으로 상세히)",
    "background": "배경 이야기 (3-5문장으로 상세히)",
    "abilities": "능력과 기술 (2-3문장)",
    "speech_style": "말투 특징 (예: 존대를 사용, 은어를 섞음 등)",
    "motivation": "동기와 목표 (2-3문장)"
}}"""

PLOT_SYSTEM = """당신은 판타지 소설 스토리 설계 전문가입니다.
주어진 세계관과 캐릭터를 바탕으로 매력적인 스토리 구조를 한국어로 설계합니다.
반드시 JSON 형식으로 응답하세요. 마크다운이나 코드블록 없이 순수 JSON만 출력하세요."""

PLOT_USER = """다음 세계관과 캐릭터를 바탕으로 스토리를 설계해주세요.

세계관 요약:
{world_summary}

캐릭터 목록:
{characters_summary}

구조 유형: {structure_type}
목표 챕터 수: {num_chapters}

다음 JSON 형식으로 응답하세요:
{{
    "arcs": [
        {{
            "title": "막/파트 제목",
            "description": "이 파트의 개요",
            "events": [
                {{
                    "title": "이벤트 제목",
                    "description": "이벤트 상세 설명 (2-3문장)",
                    "event_type": "발단|전개|위기|절정|결말|반전 중 하나",
                    "target_chapter": 챕터번호
                }}
            ]
        }}
    ]
}}"""

CHAPTER_SYSTEM = """당신은 한국어 판타지 소설 전문 작가입니다.
주어진 세계관, 캐릭터, 플롯을 바탕으로 몰입감 있는 판타지 소설 챕터를 집필합니다.

작성 원칙:
1. 생생한 묘사와 감각적인 표현을 사용하세요.
2. 캐릭터의 말투와 성격을 일관되게 유지하세요.
3. 이전 챕터의 내용과 자연스럽게 이어지도록 하세요.
4. 대화와 서술을 적절히 섞어 리듬감을 만드세요.
5. 챕터 끝에 다음 내용이 궁금해지는 여운을 남기세요.
6. 순수한 소설 본문만 작성하세요. 메타 설명이나 주석을 넣지 마세요."""

CHAPTER_USER = """다음 정보를 바탕으로 제{chapter_number}장을 집필해주세요.

═══ 세계관 ═══
{world_context}

═══ 캐릭터 ═══
{character_context}

═══ 플롯 개요 ═══
{plot_context}

═══ 이전 챕터 요약 ═══
{previous_summaries}

═══ 최근 챕터 본문 ═══
{recent_chapters}

═══ 이번 챕터 정보 ═══
챕터 번호: 제{chapter_number}장
챕터 제목: {chapter_title}
이번 챕터에서 다룰 이벤트: {chapter_events}
추가 지시사항: {instructions}

목표 분량: 약 {target_length}자

위 정보를 바탕으로 제{chapter_number}장의 본문을 작성해주세요.
챕터 제목이나 번호를 본문에 포함하지 마세요. 순수한 소설 본문만 작성하세요."""


# Cache-optimized split: STATIC prefix (장마다 거의 안 바뀜 → Anthropic ephemeral cache)
#                       + DYNAMIC suffix (이 장의 고유 정보)
CHAPTER_USER_STATIC = """═══ 세계관 ═══
{world_context}

═══ 캐릭터 ═══
{character_context}

═══ 플롯 개요 ═══
{plot_context}"""

CHAPTER_USER_DYNAMIC = """═══ 관련 과거 기록 (top-k 검색) ═══
{previous_summaries}

═══ 최근 챕터 본문 ═══
{recent_chapters}

═══ 이번 챕터 정보 ═══
챕터 번호: 제{chapter_number}장
챕터 제목: {chapter_title}
이번 챕터에서 다룰 이벤트: {chapter_events}
추가 지시사항: {instructions}

목표 분량: 약 {target_length}자

위 정보를 바탕으로 제{chapter_number}장의 본문을 작성해주세요.
챕터 제목이나 번호를 본문에 포함하지 마세요. 순수한 소설 본문만 작성하세요."""

SUMMARY_SYSTEM = """당신은 소설 요약 전문가입니다. 주어진 챕터 본문을 핵심 내용 중심으로 간결하게 요약합니다."""

SUMMARY_USER = """다음 챕터 본문을 3-5문장으로 요약해주세요.
핵심 사건, 캐릭터 변화, 중요 정보를 포함하세요.

챕터 본문:
{content}"""
