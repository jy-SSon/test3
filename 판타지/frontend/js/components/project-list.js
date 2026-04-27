window.ProjectList = {
    statsCache: null,

    async render(container) {
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>프로젝트 목록</h2>
                    <p class="page-desc">판타지 소설 프로젝트를 관리합니다</p>
                </div>
                <button class="btn btn-primary" onclick="ProjectList.showCreate()">+ 새 프로젝트</button>
            </div>
            <div id="system-info-header"></div>
            <div id="project-grid" class="card-grid">
                <div class="loading-overlay"><div class="spinner"></div> 불러오는 중...</div>
            </div>`;
        await Promise.all([this.loadSystemInfo(), this.loadList()]);
    },

    async loadSystemInfo() {
        try {
            const info = await API.getSystemInfo();
            const el = document.getElementById('system-info-header');
            if (!el) return;
            const providers = info.providers || {};
            const badges = Object.entries(providers).map(([name, active]) =>
                `<span class="provider-badge ${active ? 'active' : 'inactive'}">${active ? '●' : '○'} ${name}</span>`
            ).join('');
            el.innerHTML = `
                <div class="system-info-bar">
                    <span>시스템: ${info.system_name || 'Fantasy Writer'} ${info.version || ''}</span>
                    <span>활성 프로바이더:</span>
                    ${badges}
                </div>`;
        } catch (_) {}
    },

    async loadList() {
        try {
            const [projects, stats] = await Promise.all([
                API.getProjects(),
                API.getSystemStats().catch(() => null)
            ]);
            this.statsCache = stats;
            const grid = document.getElementById('project-grid');
            if (!projects.length) {
                grid.innerHTML = `<div class="empty-state"><h3>아직 프로젝트가 없습니다</h3><p>새 프로젝트를 만들어 판타지 소설을 시작하세요!</p></div>`;
                return;
            }
            const statProjects = (stats && stats.projects) || [];
            grid.innerHTML = projects.map(p => {
                const sp = statProjects.find(s => s.id === p.id) || {};
                const chapters = sp.chapters || 0;
                const targetCh = sp.target_chapters || 0;
                const totalChars = sp.total_chars || 0;
                const targetLen = sp.target_length || 0;
                const progressPct = targetCh > 0 ? Math.min(Math.round((chapters / targetCh) * 100), 100) : 0;
                const progressHtml = targetCh > 0
                    ? `<div class="progress-bar" style="margin-top:8px"><div class="progress-fill" style="width:${progressPct}%"></div></div>
                       <p style="font-size:0.7rem;color:#888;margin-top:4px">${chapters}/${targetCh}장 · ${totalChars.toLocaleString()}${targetLen ? '/' + targetLen.toLocaleString() : ''}자</p>`
                    : (chapters > 0 ? `<p style="font-size:0.7rem;color:#888;margin-top:8px">${chapters}장 · ${totalChars.toLocaleString()}자</p>` : '');

                return `
                <div class="card project-card" onclick="App.selectProject(${p.id})">
                    <div class="project-actions">
                        <button class="btn btn-danger btn-sm" onclick="event.stopPropagation(); ProjectList.deleteProject(${p.id}, '${p.title.replace(/'/g, "\\'")}')">삭제</button>
                    </div>
                    <span class="project-genre">${p.genre}</span>
                    <h3>${p.title}</h3>
                    <p class="char-detail">${p.description || '설명 없음'}</p>
                    ${progressHtml}
                    <p class="project-date">${new Date(p.created_at).toLocaleDateString('ko-KR')}</p>
                </div>`;
            }).join('');
        } catch (e) {
            Toast.error('프로젝트 목록 로딩 실패: ' + e.message);
        }
    },

    showCreate() {
        Modal.open('새 프로젝트 만들기', `
            <div class="form-group">
                <label>제목</label>
                <input class="form-control" id="new-project-title" placeholder="소설 제목을 입력하세요">
            </div>
            <div class="form-group">
                <label>장르</label>
                <select class="form-control" id="new-project-genre">
                    <option>판타지</option>
                    <option>다크 판타지</option>
                    <option>하이 판타지</option>
                    <option>로우 판타지</option>
                    <option>동양 판타지</option>
                    <option>무협</option>
                </select>
            </div>
            <div class="form-group">
                <label>설명</label>
                <textarea class="form-control" id="new-project-desc" placeholder="소설의 간단한 설명"></textarea>
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" onclick="ProjectList.create()">생성</button>`
        );
    },

    async create() {
        const title = document.getElementById('new-project-title').value.trim();
        if (!title) { Toast.error('제목을 입력하세요'); return; }
        try {
            const project = await API.createProject({
                title,
                genre: document.getElementById('new-project-genre').value,
                description: document.getElementById('new-project-desc').value.trim(),
            });
            Modal.close();
            Toast.success('프로젝트가 생성되었습니다!');
            App.selectProject(project.id);
        } catch (e) {
            Toast.error('생성 실패: ' + e.message);
        }
    },

    deleteProject(id, title) {
        Modal.confirm('프로젝트 삭제', `"${title}" 프로젝트를 삭제하시겠습니까? 모든 데이터가 삭제됩니다.`, async () => {
            try {
                await API.deleteProject(id);
                Toast.success('삭제되었습니다');
                await this.loadList();
            } catch (e) {
                Toast.error('삭제 실패: ' + e.message);
            }
        });
    }
};
