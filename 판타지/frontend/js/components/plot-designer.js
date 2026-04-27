window.PlotDesigner = {
    projectId: null,

    async render(container, projectId) {
        this.projectId = projectId;
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>플롯 설계</h2>
                    <p class="page-desc">스토리 아크와 주요 이벤트를 설계합니다</p>
                </div>
                <div class="btn-group">
                    <button class="btn btn-primary" onclick="PlotDesigner.showGenerate()">AI 자동 생성</button>
                    <button class="btn btn-secondary" onclick="PlotDesigner.showCreateArc()">아크 추가</button>
                </div>
            </div>
            <div id="plot-content">
                <div class="loading-overlay"><div class="spinner"></div> 불러오는 중...</div>
            </div>`;
        await this.load();
    },

    async load() {
        try {
            const arcs = await API.getArcs(this.projectId);
            const container = document.getElementById('plot-content');
            if (!arcs.length) {
                container.innerHTML = `<div class="empty-state"><h3>플롯이 설정되지 않았습니다</h3><p>AI로 자동 생성하거나 수동으로 아크를 추가하세요</p></div>`;
                return;
            }
            let html = '';
            for (const arc of arcs) {
                const events = await API.getEvents(this.projectId, arc.id);
                html += `
                    <div class="card">
                        <div class="card-header">
                            <div>
                                <span class="project-genre">${arc.structure_type}</span>
                                <h3>${arc.title}</h3>
                                ${arc.description ? `<p class="char-detail" style="margin-top:4px">${arc.description}</p>` : ''}
                            </div>
                            <div class="btn-group">
                                <button class="btn btn-secondary btn-sm" onclick="PlotDesigner.showAddEvent(${arc.id})">이벤트 추가</button>
                                <button class="btn btn-danger btn-sm" onclick="PlotDesigner.deleteArc(${arc.id}, '${arc.title}')">삭제</button>
                            </div>
                        </div>
                        <div id="events-${arc.id}">
                            ${events.length ? events.map(ev => `
                                <div class="event-card">
                                    <span class="event-type ${ev.event_type}">${ev.event_type}</span>
                                    <strong>${ev.title}</strong>
                                    ${ev.target_chapter ? `<span class="event-chapter">제${ev.target_chapter}장</span>` : ''}
                                    <p class="char-detail" style="margin-top:6px">${ev.description}</p>
                                    <button class="btn btn-danger btn-sm" style="margin-top:6px" onclick="PlotDesigner.deleteEvent(${ev.id})">삭제</button>
                                </div>`).join('') : '<p style="color:#888;font-size:0.85rem">이벤트가 없습니다</p>'}
                        </div>
                    </div>`;
            }
            container.innerHTML = html;
        } catch (e) {
            Toast.error('플롯 로딩 실패: ' + e.message);
        }
    },

    showCreateArc() {
        Modal.open('스토리 아크 추가', `
            <div class="form-group"><label>제목</label><input class="form-control" id="arc-title" placeholder="아크 제목"></div>
            <div class="form-group">
                <label>구조 유형</label>
                <select class="form-control" id="arc-structure">
                    <option>3막 구조</option><option>영웅의 여정</option><option>기승전결</option><option>자유 구조</option>
                </select>
            </div>
            <div class="form-group"><label>설명</label><textarea class="form-control" id="arc-desc" rows="2"></textarea></div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" onclick="PlotDesigner.createArc()">추가</button>`);
    },

    async createArc() {
        const title = document.getElementById('arc-title').value.trim();
        if (!title) { Toast.error('제목을 입력하세요'); return; }
        try {
            await API.createArc(this.projectId, {
                title,
                structure_type: document.getElementById('arc-structure').value,
                description: document.getElementById('arc-desc').value.trim(),
            });
            Modal.close();
            Toast.success('아크가 추가되었습니다!');
            await this.load();
        } catch (e) { Toast.error('추가 실패: ' + e.message); }
    },

    deleteArc(id, title) {
        Modal.confirm('아크 삭제', `"${title}" 아크를 삭제하시겠습니까? 포함된 이벤트도 모두 삭제됩니다.`, async () => {
            try {
                await API.deleteArc(this.projectId, id);
                Toast.success('삭제되었습니다');
                await this.load();
            } catch (e) { Toast.error('삭제 실패: ' + e.message); }
        });
    },

    showAddEvent(arcId) {
        Modal.open('이벤트 추가', `
            <div class="form-group"><label>제목</label><input class="form-control" id="ev-title" placeholder="이벤트 제목"></div>
            <div class="form-group"><label>설명</label><textarea class="form-control" id="ev-desc" rows="3"></textarea></div>
            <div class="form-row">
                <div class="form-group">
                    <label>유형</label>
                    <select class="form-control" id="ev-type">
                        <option>발단</option><option>전개</option><option>위기</option><option>절정</option><option>결말</option><option>반전</option><option>일반</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>목표 챕터</label>
                    <input type="number" class="form-control" id="ev-chapter" min="1" placeholder="챕터 번호">
                </div>
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" onclick="PlotDesigner.addEvent(${arcId})">추가</button>`);
    },

    async addEvent(arcId) {
        const title = document.getElementById('ev-title').value.trim();
        if (!title) { Toast.error('제목을 입력하세요'); return; }
        try {
            const chNum = document.getElementById('ev-chapter').value;
            await API.createEvent(this.projectId, {
                arc_id: arcId,
                title,
                description: document.getElementById('ev-desc').value.trim(),
                event_type: document.getElementById('ev-type').value,
                target_chapter: chNum ? parseInt(chNum) : null,
            });
            Modal.close();
            Toast.success('이벤트가 추가되었습니다!');
            await this.load();
        } catch (e) { Toast.error('추가 실패: ' + e.message); }
    },

    async deleteEvent(id) {
        try {
            await API.deleteEvent(this.projectId, id);
            Toast.success('이벤트가 삭제되었습니다');
            await this.load();
        } catch (e) { Toast.error('삭제 실패: ' + e.message); }
    },

    showGenerate() {
        Modal.open('AI 플롯 생성', `
            <p style="color:#aaa;margin-bottom:16px">세계관과 캐릭터를 바탕으로 스토리 구조를 자동 생성합니다.</p>
            <div class="form-row">
                <div class="form-group">
                    <label>구조 유형</label>
                    <select class="form-control" id="gen-p-structure">
                        <option>3막 구조</option><option>영웅의 여정</option><option>기승전결</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>목표 챕터 수</label>
                    <input type="number" class="form-control" id="gen-p-chapters" value="10" min="3" max="50">
                </div>
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" id="gen-p-btn" onclick="PlotDesigner.generate()">생성하기</button>`);
    },

    async generate() {
        const btn = document.getElementById('gen-p-btn');
        btn.disabled = true;
        btn.innerHTML = '<div class="spinner"></div> 생성 중...';
        try {
            await API.generatePlot(this.projectId, {
                structure_type: document.getElementById('gen-p-structure').value,
                num_chapters: parseInt(document.getElementById('gen-p-chapters').value),
            });
            Modal.close();
            Toast.success('플롯이 생성되었습니다!');
            await this.load();
        } catch (e) {
            Toast.error('생성 실패: ' + e.message);
            btn.disabled = false;
            btn.textContent = '생성하기';
        }
    }
};
