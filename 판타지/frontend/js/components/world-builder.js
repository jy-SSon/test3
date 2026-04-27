window.WorldBuilder = {
    async render(container, projectId) {
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>세계관 설정</h2>
                    <p class="page-desc">소설의 배경이 되는 세계관을 구축합니다</p>
                </div>
                <div class="btn-group">
                    <button class="btn btn-primary" onclick="WorldBuilder.showGenerate()">AI 자동 생성</button>
                    <button class="btn btn-secondary" onclick="WorldBuilder.save()">저장</button>
                </div>
            </div>
            <div id="world-form">
                <div class="loading-overlay"><div class="spinner"></div> 불러오는 중...</div>
            </div>`;
        this.projectId = projectId;
        await this.load();
    },

    async load() {
        try {
            const world = await API.getWorld(this.projectId);
            this.renderForm(world);
        } catch (e) {
            this.renderForm(null);
        }
    },

    renderForm(data) {
        const d = data || {};
        document.getElementById('world-form').innerHTML = `
            <div class="card">
                <div class="form-group">
                    <label>세계 이름</label>
                    <input class="form-control" id="w-name" value="${d.name || ''}">
                </div>
                <div class="form-group">
                    <label>지리 (대륙, 지형, 기후)</label>
                    <textarea class="form-control" id="w-geography" rows="3">${d.geography || ''}</textarea>
                </div>
                <div class="form-group">
                    <label>마법 체계</label>
                    <textarea class="form-control" id="w-magic" rows="3">${d.magic_system || ''}</textarea>
                </div>
                <div class="form-group">
                    <label>종족</label>
                    <textarea class="form-control" id="w-races" rows="3">${d.races || ''}</textarea>
                </div>
                <div class="form-group">
                    <label>정치 체제</label>
                    <textarea class="form-control" id="w-politics" rows="3">${d.politics || ''}</textarea>
                </div>
                <div class="form-group">
                    <label>역사</label>
                    <textarea class="form-control" id="w-history" rows="3">${d.history || ''}</textarea>
                </div>
                <div class="form-group">
                    <label>문화 (관습, 종교, 예술)</label>
                    <textarea class="form-control" id="w-culture" rows="3">${d.culture || ''}</textarea>
                </div>
            </div>`;
    },

    async save() {
        try {
            await API.saveWorld(this.projectId, {
                name: document.getElementById('w-name').value,
                geography: document.getElementById('w-geography').value,
                magic_system: document.getElementById('w-magic').value,
                races: document.getElementById('w-races').value,
                politics: document.getElementById('w-politics').value,
                history: document.getElementById('w-history').value,
                culture: document.getElementById('w-culture').value,
            });
            Toast.success('세계관이 저장되었습니다!');
        } catch (e) {
            Toast.error('저장 실패: ' + e.message);
        }
    },

    showGenerate() {
        Modal.open('AI 세계관 생성', `
            <div class="form-group">
                <label>테마</label>
                <select class="form-control" id="gen-theme">
                    <option>중세 판타지</option>
                    <option>동양 판타지</option>
                    <option>다크 판타지</option>
                    <option>스팀펑크 판타지</option>
                    <option>우주 판타지</option>
                    <option>신화 기반 판타지</option>
                </select>
            </div>
            <div class="form-group">
                <label>키워드 (쉼표 구분)</label>
                <input class="form-control" id="gen-keywords" placeholder="예: 용, 마법학교, 다크엘프">
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" id="gen-world-btn" onclick="WorldBuilder.generate()">생성하기</button>`
        );
    },

    async generate() {
        const btn = document.getElementById('gen-world-btn');
        btn.disabled = true;
        btn.innerHTML = '<div class="spinner"></div> 생성 중...';
        try {
            const data = await API.generateWorld(this.projectId, {
                theme: document.getElementById('gen-theme').value,
                keywords: document.getElementById('gen-keywords').value,
            });
            Modal.close();
            this.renderForm(data);
            Toast.success('세계관이 생성되었습니다!');
        } catch (e) {
            Toast.error('생성 실패: ' + e.message);
            btn.disabled = false;
            btn.textContent = '생성하기';
        }
    }
};
