window.ChapterWriter = {
    projectId: null,
    currentChapterId: null,
    isStreaming: false,

    async render(container, projectId) {
        this.projectId = projectId;
        this.currentChapterId = null;
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>챕터 집필</h2>
                    <p class="page-desc">AI와 함께 소설을 챕터별로 집필합니다</p>
                </div>
                <div class="btn-group">
                    <button class="btn btn-primary" onclick="ChapterWriter.showGenerate()">새 챕터 생성</button>
                </div>
            </div>
            <div style="display:flex;gap:24px">
                <div class="chapter-list" id="ch-list">
                    <div class="loading-overlay"><div class="spinner"></div></div>
                </div>
                <div style="flex:1">
                    <div id="ch-detail">
                        <div class="empty-state"><h3>챕터를 선택하세요</h3><p>왼쪽 목록에서 챕터를 선택하거나 새로 생성하세요</p></div>
                    </div>
                </div>
            </div>`;
        await this.loadChapterList();
    },

    async loadChapterList() {
        try {
            const chapters = await API.getChapters(this.projectId);
            const list = document.getElementById('ch-list');
            if (!chapters.length) {
                list.innerHTML = '<p style="color:#888;font-size:0.85rem;padding:8px">챕터가 없습니다</p>';
                return;
            }
            list.innerHTML = chapters.map(c => `
                <div class="chapter-list-item ${this.currentChapterId === c.id ? 'active' : ''}"
                     onclick="ChapterWriter.selectChapter(${c.id})">
                    제${c.chapter_number}장
                    <br><small style="color:#888">${c.title || '(제목 없음)'}</small>
                    <br><small style="color:#666">${c.word_count}자</small>
                </div>`).join('');
        } catch (e) {
            Toast.error('챕터 목록 로딩 실패: ' + e.message);
        }
    },

    async selectChapter(chapterId) {
        this.currentChapterId = chapterId;
        try {
            const ch = await API.getChapter(this.projectId, chapterId);
            const detail = document.getElementById('ch-detail');
            detail.innerHTML = `
                <div class="card" style="margin-bottom:16px">
                    <div class="card-header">
                        <div>
                            <h3>제${ch.chapter_number}장: ${ch.title || '(제목 없음)'}</h3>
                            <div class="chapter-meta">
                                <span>${ch.word_count}자</span>
                                <span>${ch.status}</span>
                                <span>${new Date(ch.updated_at).toLocaleString('ko-KR')}</span>
                            </div>
                        </div>
                        <div class="btn-group">
                            <button class="btn btn-secondary btn-sm" onclick="ChapterWriter.showEdit(${ch.id})">편집</button>
                            <button class="btn btn-outline btn-sm" onclick="ChapterWriter.showRegenerate(${ch.id})">재생성</button>
                            <button class="btn btn-outline btn-sm" onclick="ChapterWriter.showReview(${ch.id})">AI 교차감수</button>
                            <button class="btn btn-outline btn-sm" onclick="ChapterWriter.showVersions(${ch.id})">버전</button>
                            <button class="btn btn-danger btn-sm" onclick="ChapterWriter.deleteChapter(${ch.id})">삭제</button>
                        </div>
                    </div>
                    ${ch.summary ? `<div style="background:#12121f;padding:12px 16px;border-radius:8px;margin-bottom:12px"><strong style="color:#e6b31e;font-size:0.85rem">요약:</strong><p style="color:#aaa;font-size:0.85rem;margin-top:4px">${ch.summary}</p></div>` : ''}
                </div>
                <div class="chapter-content" id="ch-content">${ch.content || '<span style="color:#666">아직 작성된 내용이 없습니다</span>'}</div>`;
            // Update active state in list
            document.querySelectorAll('.chapter-list-item').forEach(el => el.classList.remove('active'));
            event?.target?.closest?.('.chapter-list-item')?.classList.add('active');
            await this.loadChapterList();
        } catch (e) {
            Toast.error('챕터 로딩 실패: ' + e.message);
        }
    },

    async showGenerate() {
        let nextNum = 1;
        try {
            const chapters = await API.getChapters(this.projectId);
            if (chapters.length) {
                nextNum = Math.max(...chapters.map(c => c.chapter_number)) + 1;
            }
        } catch (_) {}

        Modal.open('새 챕터 AI 생성', `
            <div class="form-row">
                <div class="form-group">
                    <label>챕터 번호</label>
                    <input type="number" class="form-control" id="gen-ch-num" min="1" value="${nextNum}">
                </div>
                <div class="form-group">
                    <label>챕터 제목</label>
                    <input class="form-control" id="gen-ch-title" placeholder="자동 생성됨">
                </div>
            </div>
            <div class="form-group">
                <label>추가 지시사항</label>
                <textarea class="form-control" id="gen-ch-instructions" rows="3" placeholder="이번 챕터에서 특별히 원하는 내용이 있다면 적어주세요"></textarea>
            </div>
            <div class="form-group">
                <label>목표 분량 (글자수)</label>
                <input type="number" class="form-control" id="gen-ch-length" value="3000" min="500" max="15000">
            </div>
            <div class="multipass-options">
                <label>
                    <input type="checkbox" id="gen-ch-multipass" onchange="ChapterWriter._toggleMultipass()">
                    장편 모드 (multipass) — 긴 챕터를 여러 패스로 생성
                </label>
                <div id="multipass-slider" style="display:none">
                    <div class="range-display" style="margin-top:8px">
                        <span style="color:#888;font-size:0.8rem">3,000</span>
                        <input type="range" id="gen-ch-mp-length" min="3000" max="15000" step="500" value="6000" oninput="document.getElementById('mp-len-val').textContent=Number(this.value).toLocaleString()+'자'">
                        <span style="color:#888;font-size:0.8rem">15,000</span>
                        <span class="range-value" id="mp-len-val">6,000자</span>
                    </div>
                </div>
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" id="gen-ch-btn" onclick="ChapterWriter.generate()">생성 시작</button>`);
    },

    _toggleMultipass() {
        const checked = document.getElementById('gen-ch-multipass').checked;
        document.getElementById('multipass-slider').style.display = checked ? '' : 'none';
        if (checked) {
            document.getElementById('gen-ch-length').value = document.getElementById('gen-ch-mp-length').value;
        }
    },

    async generate() {
        const chNum = parseInt(document.getElementById('gen-ch-num').value);
        if (!chNum || chNum < 1) { Toast.error('유효한 챕터 번호를 입력하세요'); return; }

        const isMultipass = document.getElementById('gen-ch-multipass')?.checked || false;
        const targetLength = isMultipass
            ? parseInt(document.getElementById('gen-ch-mp-length')?.value || '6000')
            : parseInt(document.getElementById('gen-ch-length')?.value || '3000');

        Modal.close();

        const detail = document.getElementById('ch-detail');
        detail.innerHTML = `
            <div class="card" style="margin-bottom:16px">
                <h3>제${chNum}장 생성 중...${isMultipass ? ' (장편 모드)' : ''}</h3>
                <div class="chapter-meta">
                    <span><div class="spinner"></div></span>
                    <span>AI가 집필하고 있습니다</span>
                    <span class="char-counter">글자수: <strong id="stream-char-count">0</strong> / ${targetLength.toLocaleString()}</span>
                </div>
            </div>
            <div class="chapter-content streaming" id="ch-content"><span class="cursor"></span></div>`;

        this.isStreaming = true;

        try {
            const res = await API.generateChapterStream(this.projectId, {
                chapter_number: chNum,
                title: document.getElementById('gen-ch-title')?.value || '',
                instructions: document.getElementById('gen-ch-instructions')?.value || '',
                target_length: targetLength,
            });

            const reader = res.body.getReader();
            const decoder = new TextDecoder();
            const contentEl = document.getElementById('ch-content');
            let fullText = '';

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                const chunk = decoder.decode(value, { stream: true });
                const lines = chunk.split('\n');
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6);
                        if (data === '[DONE]') {
                            this.isStreaming = false;
                            contentEl.classList.remove('streaming');
                            Toast.success('챕터가 생성되었습니다!');
                            await this.loadChapterList();
                            // Reload to show summary
                            const chapters = await API.getChapters(this.projectId);
                            const ch = chapters.find(c => c.chapter_number === chNum);
                            if (ch) await this.selectChapter(ch.id);
                            return;
                        }
                        if (data.startsWith('[ERROR]')) {
                            Toast.error(data);
                            this.isStreaming = false;
                            return;
                        }
                        if (data === '\n\n[SUMMARY_DONE]' || data === '[SUMMARY_DONE]') continue;
                        fullText += data;
                        contentEl.innerHTML = fullText + '<span class="cursor"></span>';
                        contentEl.scrollTop = contentEl.scrollHeight;
                        const counter = document.getElementById('stream-char-count');
                        if (counter) counter.textContent = fullText.length.toLocaleString();
                    }
                }
            }
        } catch (e) {
            Toast.error('생성 실패: ' + e.message);
            this.isStreaming = false;
        }
    },

    showRegenerate(chapterId) {
        Modal.open('챕터 재생성', `
            <p style="color:#aaa;margin-bottom:16px">현재 내용은 버전 히스토리에 저장됩니다.</p>
            <div class="form-group">
                <label>추가 지시사항</label>
                <textarea class="form-control" id="regen-instructions" rows="3" placeholder="다시 쓸 때 변경하고 싶은 점"></textarea>
            </div>
            <div class="form-group">
                <label>목표 분량 (글자수)</label>
                <input type="number" class="form-control" id="regen-length" value="3000" min="500" max="10000">
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" onclick="ChapterWriter.regenerate(${chapterId})">재생성</button>`);
    },

    async regenerate(chapterId) {
        Modal.close();
        const detail = document.getElementById('ch-detail');
        detail.innerHTML = `
            <div class="card" style="margin-bottom:16px">
                <h3>재생성 중...</h3>
                <div class="chapter-meta"><span><div class="spinner"></div></span><span>AI가 다시 집필하고 있습니다</span></div>
            </div>
            <div class="chapter-content streaming" id="ch-content"><span class="cursor"></span></div>`;
        this.isStreaming = true;

        try {
            const res = await API.regenerateChapterStream(this.projectId, chapterId, {
                instructions: document.getElementById('regen-instructions')?.value || '',
                target_length: parseInt(document.getElementById('regen-length')?.value || '3000'),
            });

            const reader = res.body.getReader();
            const decoder = new TextDecoder();
            const contentEl = document.getElementById('ch-content');
            let fullText = '';

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                const chunk = decoder.decode(value, { stream: true });
                const lines = chunk.split('\n');
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6);
                        if (data === '[DONE]') {
                            this.isStreaming = false;
                            contentEl.classList.remove('streaming');
                            Toast.success('챕터가 재생성되었습니다!');
                            await this.selectChapter(chapterId);
                            return;
                        }
                        if (data.startsWith('[ERROR]')) { Toast.error(data); this.isStreaming = false; return; }
                        if (data === '\n\n[SUMMARY_DONE]' || data === '[SUMMARY_DONE]') continue;
                        fullText += data;
                        contentEl.innerHTML = fullText + '<span class="cursor"></span>';
                        contentEl.scrollTop = contentEl.scrollHeight;
                    }
                }
            }
        } catch (e) {
            Toast.error('재생성 실패: ' + e.message);
            this.isStreaming = false;
        }
    },

    showEdit(chapterId) {
        const contentEl = document.getElementById('ch-content');
        if (!contentEl) return;
        contentEl.setAttribute('contenteditable', 'true');
        contentEl.focus();

        const headerCard = contentEl.previousElementSibling || contentEl.closest('#ch-detail')?.querySelector('.card');
        if (headerCard) {
            const existing = document.getElementById('edit-toolbar');
            if (!existing) {
                const toolbar = document.createElement('div');
                toolbar.id = 'edit-toolbar';
                toolbar.style.cssText = 'display:flex;gap:8px;align-items:center;margin-top:12px';
                toolbar.innerHTML = `
                    <button class="btn btn-primary btn-sm" onclick="ChapterWriter.saveEdit(${chapterId})">저장</button>
                    <button class="btn btn-secondary btn-sm" onclick="ChapterWriter.cancelEdit(${chapterId})">취소</button>
                    <span class="char-counter">글자수: <strong id="edit-char-count">${contentEl.innerText.length.toLocaleString()}</strong></span>`;
                headerCard.appendChild(toolbar);
            }
        }

        contentEl.addEventListener('input', () => {
            const counter = document.getElementById('edit-char-count');
            if (counter) counter.textContent = contentEl.innerText.length.toLocaleString();
        });
    },

    async cancelEdit(chapterId) {
        await this.selectChapter(chapterId);
    },

    async saveEdit(chapterId) {
        try {
            const contentEl = document.getElementById('ch-content');
            const content = contentEl?.innerText || '';
            await API.updateChapter(this.projectId, chapterId, { content });
            Toast.success('저장되었습니다!');
            await this.selectChapter(chapterId);
        } catch (e) { Toast.error('저장 실패: ' + e.message); }
    },

    async showVersions(chapterId) {
        try {
            const versions = await API.getVersions(this.projectId, chapterId);
            if (!versions.length) {
                Toast.info('이전 버전이 없습니다');
                return;
            }
            const html = versions.map(v => `
                <div class="card" style="margin-bottom:12px">
                    <div class="card-header">
                        <span style="color:#e6b31e">버전 ${v.version_number}</span>
                        <span style="color:#888;font-size:0.8rem">${new Date(v.created_at).toLocaleString('ko-KR')}</span>
                    </div>
                    <p style="color:#aaa;font-size:0.85rem">${v.content.substring(0, 200)}...</p>
                    <button class="btn btn-outline btn-sm" style="margin-top:8px" onclick="ChapterWriter.restoreVersion(${chapterId}, ${v.id}, '${v.content.replace(/'/g, "\\'")}')">이 버전으로 복원</button>
                </div>`).join('');
            Modal.open('버전 히스토리', html,
                `<button class="btn btn-secondary" onclick="Modal.close()">닫기</button>`);
        } catch (e) { Toast.error('버전 로딩 실패: ' + e.message); }
    },

    async restoreVersion(chapterId, versionId, content) {
        try {
            const versions = await API.getVersions(this.projectId, chapterId);
            const version = versions.find(v => v.id === versionId);
            if (version) {
                await API.updateChapter(this.projectId, chapterId, { content: version.content });
                Modal.close();
                Toast.success('버전이 복원되었습니다!');
                await this.selectChapter(chapterId);
            }
        } catch (e) { Toast.error('복원 실패: ' + e.message); }
    },

    showReview(chapterId) {
        Modal.open('멀티 AI 교차감수', `
            <p style="color:#aaa;margin-bottom:12px">
                <strong style="color:#e6b31e">Gemini</strong>가 세계관·캐릭터·타임라인 일관성을 검증하고,
                선택 시 <strong style="color:#e6b31e">GPT</strong>가 문체를 퇴고합니다.
            </p>
            <div class="form-group">
                <label style="display:flex;align-items:center;gap:8px">
                    <input type="checkbox" id="rv-apply-style">
                    문체 퇴고도 적용 (GPT로 본문 교정본 저장, 현재 본문은 버전으로 보관)
                </label>
            </div>`,
            `<button class="btn btn-secondary" onclick="Modal.close()">취소</button>
             <button class="btn btn-primary" onclick="ChapterWriter.runReview(${chapterId})">감수 실행</button>`);
    },

    async runReview(chapterId) {
        const applyStyle = document.getElementById('rv-apply-style')?.checked || false;
        Modal.close();
        Toast.info('AI 교차감수 진행 중... (Gemini 고증' + (applyStyle ? ' + GPT 퇴고' : '') + ')');
        try {
            const result = await API.reviewChapter(this.projectId, chapterId, { apply_style: applyStyle });
            this._showReviewResult(chapterId, result);
        } catch (e) {
            Toast.error('감수 실패: ' + e.message);
        }
    },

    _showReviewResult(chapterId, result) {
        const c = result.consistency || {};
        const issues = c.issues || [];
        const statusColor = c.ok ? '#4caf50' : '#e6b31e';
        const statusText = c.ok ? '문제 없음' : `${issues.length}건 지적`;
        const issuesHtml = issues.length ? issues.map(i => `
            <div style="background:#12121f;padding:10px 12px;border-left:3px solid ${({high:'#e74c3c',medium:'#e6b31e',low:'#888'})[i.severity]||'#888'};border-radius:4px;margin-bottom:8px">
                <div style="color:${statusColor};font-size:0.8rem;margin-bottom:4px">[${i.severity}] ${i.category}</div>
                ${i.quote ? `<div style="color:#888;font-size:0.85rem;font-style:italic;margin-bottom:4px">"${i.quote}"</div>` : ''}
                <div style="color:#ccc;font-size:0.9rem">${i.note}</div>
            </div>`).join('') : '<p style="color:#4caf50">지적 사항 없음. 일관성 OK.</p>';

        const styleHtml = result.style_applied
            ? `<p style="color:#4caf50;margin-top:12px">✓ GPT 문체 퇴고본이 저장되었습니다 (${result.polished_length}자). 이전 본문은 버전 히스토리에서 확인하세요.</p>`
            : '';

        Modal.open(`제${result.chapter_number}장 교차감수 결과`, `
            <p style="color:${statusColor};margin-bottom:12px"><strong>Gemini 고증:</strong> ${statusText}</p>
            ${c.verdict ? `<p style="color:#aaa;margin-bottom:12px;font-style:italic">${c.verdict}</p>` : ''}
            ${issuesHtml}
            ${styleHtml}`,
            `<button class="btn btn-primary" onclick="Modal.close();ChapterWriter.selectChapter(${chapterId})">닫기</button>`);
    },

    deleteChapter(chapterId) {
        Modal.confirm('챕터 삭제', '이 챕터를 삭제하시겠습니까?', async () => {
            try {
                await API.deleteChapter(this.projectId, chapterId);
                Toast.success('챕터가 삭제되었습니다');
                this.currentChapterId = null;
                document.getElementById('ch-detail').innerHTML = '<div class="empty-state"><h3>챕터를 선택하세요</h3></div>';
                await this.loadChapterList();
            } catch (e) { Toast.error('삭제 실패: ' + e.message); }
        });
    }
};
