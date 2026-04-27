window.CharacterManager = {
    projectId: null,

    async render(container, projectId) {
        this.projectId = projectId;
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>캐릭터 관리</h2>
                    <p class="page-desc">소설에 등장하는 캐릭터들을 관리합니다</p>
                </div>
                <div class="btn-group">
                    <button class="btn btn-primary" onclick="CharacterManager.showGenerate()">AI 자동 생성</button>
                    <button class="btn btn-secondary" onclick="CharacterManager.showCreate()">수동 추가</button>
                    <button class="btn btn-outline btn-sm" onclick="CharacterManager.showRelationships()">관계 관리</button>
                </div>
            </div>
            <div id="char-list" class="card-grid">
                <div class="loading-overlay"><div class="spinner"></div> 불러오는 중...</div>
            </div>`;
        await this.loadList();
    },

    async loadList() {
        try {
            const chars = await API.getCharacters(this.projectId);
            const grid = document.getElementById('char-list');
            if (!chars.length) {
                grid.innerHTML = `<div class="empty-state"><h3>등록된 캐릭터가 없습니다</h3><p>AI로 자동 생성하거나 수동으로 추가하세요</p></div>`;
                return;
            }
            grid.innerHTML = chars.map(c => `
                <div class="card">
                    <div class="card-header">
                        <div>
                            <span class="char-role ${c.role}">${c.role}</span>
                            <h3>${c.name}</h3>
                        </div>
                        <div class="btn-group">
                            <button class="btn btn-secondary btn-sm" onclick="CharacterManager.showEdit(${c.id})">편집</button>
                            <button class="btn btn-danger btn-sm" onclick="CharacterManager.deleteChar(${c.id}, '${c.name}')">삭제</button>
                        </div>
                    </div>
                    ${c.age ? `<div class="char-detail"><strong>나이:</strong> ${c.age}</div>` : ''}
                    ${c.personality ? `<div class="char-detail"><strong>성격:</strong> ${c.personality}</div>` : ''}
                    ${c.abilities ? `<div class="char-detail"><strong>능력:</strong> ${c.abilities}</div>` : ''}
                    ${c.speech_style ? `<div class="char-detail"><strong>말투:</strong> ${c.speech_style}</div>` : ''}
                </div>`).join('');
        } catch (e) {
            Toast.error('캐릭터 목록 로딩 실패: ' + e.message);
        }
    },

    _formHtml(c = {}) {
        return `
            <div class="form-row">
                <div class="form-group">
                    <label>이름</label>
                    <input class="form-control" id="c-name" value="${c.name || ''}">
                </div>
                <div class="form-group">
                    <label>역할</label>
                    <select class="form-control" id="c-role">
                        ${['주인공','조연','적대자','멘토','기타'].map(r => `<option ${c.role===r?'selected':''}>${r}</option>`).join('')}
                    </select>
                </div>
            </div>
            <div class="form-group"><label>나이</label><input class="form-control" id="c-age" value="${c.age || ''}"></div>
            <div class="form-group"><label>외모</label><textarea class="form-control" id="c-appearance" rows="2">${c.appearance || ''}</textarea></div>
            <div class="form-group"><label>성격</label><textarea class="form-control" id="c-personality" rows="2">${c.personality || ''}</textarea></div>
            <div class="form-group"><label>배경</label><textarea class="form-control" id="c-background" rows="2">${c.background || ''}</textarea></div>
            <div class="form-group"><label>능력</label><textarea class="form-control" id="c-abilities" rows="2">${c.abilities || ''}</textarea></div>
            <div class="form-group"><label>말투</label><input class="form-control" id="c-speech" value="${c.speech_style || ''}"></div>
            <div class="form-group"><label>동기/목표</label><textarea class="form-control" id="c-motivation" rows="2">${c.motivation || ''}</textarea></div>`;
    },

    _getFormData() {
        return {
            name: document.getElementById('c-name').value.trim(),
            role: document.getElementById('c-role').value,
            age: document.getElementById('c-age').value.trim(),
            appearance: document.getElementById('c-appearance').value.trim(),
            personality: document.getElementById('c-personality').value.trim(),
            background: document.getElementById('c-background').value.trim(),
            abilities: document.getElementById('c-abilities').value.trim(),
            speech_style: document.getElementById('c-speech').value.trim(),
            motivation: document.getElementById('c-motivation').value.trim(),
        };
    },

    showCreate() {
        Modal.open('캐릭터 추가', this._formHtml(),
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" onclick="CharacterManager.create()">생성</button>`);
    },

    async create() {
        const data = this._getFormData();
        if (!data.name) { Toast.error('이름을 입력하세요'); return; }
        try {
            await API.createCharacter(this.projectId, data);
            Modal.close();
            Toast.success('캐릭터가 추가되었습니다!');
            await this.loadList();
        } catch (e) { Toast.error('추가 실패: ' + e.message); }
    },

    async showEdit(id) {
        try {
            const c = await API.getCharacter(this.projectId, id);
            Modal.open('캐릭터 편집', this._formHtml(c),
                `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
                 <button class="btn btn-primary" onclick="CharacterManager.update(${id})">저장</button>`);
        } catch (e) { Toast.error('로딩 실패: ' + e.message); }
    },

    async update(id) {
        const data = this._getFormData();
        if (!data.name) { Toast.error('이름을 입력하세요'); return; }
        try {
            await API.updateCharacter(this.projectId, id, data);
            Modal.close();
            Toast.success('캐릭터가 수정되었습니다!');
            await this.loadList();
        } catch (e) { Toast.error('수정 실패: ' + e.message); }
    },

    deleteChar(id, name) {
        Modal.confirm('캐릭터 삭제', `"${name}" 캐릭터를 삭제하시겠습니까?`, async () => {
            try {
                await API.deleteCharacter(this.projectId, id);
                Toast.success('삭제되었습니다');
                await this.loadList();
            } catch (e) { Toast.error('삭제 실패: ' + e.message); }
        });
    },

    showGenerate() {
        Modal.open('AI 캐릭터 생성', `
            <div class="form-group">
                <label>역할</label>
                <select class="form-control" id="gen-c-role">
                    <option>주인공</option><option>조연</option><option>적대자</option><option>멘토</option>
                </select>
            </div>
            <div class="form-group">
                <label>키워드</label>
                <input class="form-control" id="gen-c-keywords" placeholder="예: 엘프, 마법사, 고독한">
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" id="gen-c-btn" onclick="CharacterManager.generate()">생성하기</button>`);
    },

    async generate() {
        const btn = document.getElementById('gen-c-btn');
        btn.disabled = true;
        btn.innerHTML = '<div class="spinner"></div> 생성 중...';
        try {
            await API.generateCharacter(this.projectId, {
                role: document.getElementById('gen-c-role').value,
                keywords: document.getElementById('gen-c-keywords').value,
            });
            Modal.close();
            Toast.success('캐릭터가 생성되었습니다!');
            await this.loadList();
        } catch (e) {
            Toast.error('생성 실패: ' + e.message);
            btn.disabled = false;
            btn.textContent = '생성하기';
        }
    },

    async showRelationships() {
        try {
            const [chars, rels] = await Promise.all([
                API.getCharacters(this.projectId),
                API.getRelationships(this.projectId),
            ]);
            const charMap = {};
            chars.forEach(c => charMap[c.id] = c.name);

            const relsHtml = rels.length ? rels.map(r => `
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px">
                    <span class="rel-tag">${charMap[r.character_id_1] || '?'} ↔ ${charMap[r.character_id_2] || '?'}: ${r.relationship_type}</span>
                    <button class="btn btn-danger btn-sm" onclick="CharacterManager.deleteRel(${r.id})">삭제</button>
                </div>`).join('') : '<p style="color:#888">등록된 관계가 없습니다</p>';

            const charOpts = chars.map(c => `<option value="${c.id}">${c.name}</option>`).join('');

            Modal.open('캐릭터 관계 관리', `
                <h4 style="color:#ccc;margin-bottom:12px">현재 관계</h4>
                <div id="rel-list">${relsHtml}</div>
                <hr style="border-color:#2a2a4a;margin:16px 0">
                <h4 style="color:#ccc;margin-bottom:12px">새 관계 추가</h4>
                <div class="form-row">
                    <div class="form-group"><label>캐릭터 1</label><select class="form-control" id="rel-c1">${charOpts}</select></div>
                    <div class="form-group"><label>캐릭터 2</label><select class="form-control" id="rel-c2">${charOpts}</select></div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>관계 유형</label>
                        <select class="form-control" id="rel-type">
                            <option>동료</option><option>연인</option><option>적대</option><option>스승제자</option><option>가족</option><option>라이벌</option>
                        </select>
                    </div>
                    <div class="form-group"><label>설명</label><input class="form-control" id="rel-desc" placeholder="관계 설명"></div>
                </div>`,
                `<button class="btn btn-secondary" onclick="Modal.close()">닫기</button>
                 <button class="btn btn-primary" onclick="CharacterManager.addRel()">관계 추가</button>`);
        } catch (e) { Toast.error('관계 로딩 실패: ' + e.message); }
    },

    async addRel() {
        try {
            await API.createRelationship(this.projectId, {
                character_id_1: parseInt(document.getElementById('rel-c1').value),
                character_id_2: parseInt(document.getElementById('rel-c2').value),
                relationship_type: document.getElementById('rel-type').value,
                description: document.getElementById('rel-desc').value,
            });
            Toast.success('관계가 추가되었습니다!');
            Modal.close();
            this.showRelationships();
        } catch (e) { Toast.error('추가 실패: ' + e.message); }
    },

    async deleteRel(id) {
        try {
            await API.deleteRelationship(this.projectId, id);
            Toast.success('관계가 삭제되었습니다');
            Modal.close();
            this.showRelationships();
        } catch (e) { Toast.error('삭제 실패: ' + e.message); }
    }
};
