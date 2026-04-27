window.ImageGallery = {
    projectSlug: null,

    async render(container, projectId) {
        const project = App.currentProject;
        this.projectSlug = project?.slug || null;
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>AI 이미지 생성</h2>
                    <p class="page-desc">AI로 소설 삽화를 생성하고 관리합니다</p>
                </div>
            </div>
            <div class="card">
                <div class="card-header"><span class="card-title">이미지 생성</span></div>
                <div class="form-group">
                    <label>프롬프트</label>
                    <textarea class="form-control" id="img-prompt" rows="3" placeholder="생성할 이미지를 설명하세요 (예: 황금 갑옷을 입은 기사가 드래곤과 싸우는 장면)"></textarea>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label>모델</label>
                        <select class="form-control" id="img-model">
                            <option value="gemini-2.5-flash-preview-native-audio-dialog">gemini-2.5-flash (기본)</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>파일명 힌트 (선택)</label>
                        <input class="form-control" id="img-filename" placeholder="자동 생성됨">
                    </div>
                </div>
                <button class="btn btn-primary" id="img-gen-btn" onclick="ImageGallery.generate()">이미지 생성</button>
            </div>
            <div id="gallery-content">
                <div class="loading-overlay"><div class="spinner"></div> 불러오는 중...</div>
            </div>`;
        await this.loadGallery();
    },

    async loadGallery() {
        const el = document.getElementById('gallery-content');
        try {
            const res = await API.getImages(this.projectSlug);
            const images = res.images || res || [];
            if (!images.length) {
                el.innerHTML = '<div class="empty-state"><h3>생성된 이미지가 없습니다</h3><p>위 폼에서 프롬프트를 입력하여 이미지를 생성하세요</p></div>';
                return;
            }
            el.innerHTML = `<div class="gallery-grid">${images.map(img => this.buildImageCard(img)).join('')}</div>`;
        } catch (e) {
            el.innerHTML = `<div class="empty-state"><h3>이미지 목록 로딩 실패</h3><p>${e.message}</p></div>`;
        }
    },

    buildImageCard(img) {
        const slug = img.project || this.projectSlug || '_unassigned';
        const src = `/output/images/${slug}/${img.filename}`;
        const prompt = img.prompt || '';
        const model = img.model || '';
        const date = img.created_at ? new Date(img.created_at).toLocaleString('ko-KR') : '';
        const fname = img.filename || '';

        return `
        <div class="gallery-card card">
            <div class="gallery-img-wrap" onclick="ImageGallery.showModal('${src.replace(/'/g, "\\'")}', '${prompt.replace(/'/g, "\\'")}')">
                <img src="${src}" alt="${prompt}" loading="lazy">
            </div>
            <div class="gallery-card-info">
                <p class="gallery-prompt" title="${prompt}">${prompt.length > 60 ? prompt.substring(0, 60) + '...' : prompt}</p>
                <div class="gallery-meta">
                    <span>${model}</span>
                    <span>${date}</span>
                </div>
                <button class="btn btn-danger btn-sm" onclick="ImageGallery.deleteImage('${fname.replace(/'/g, "\\'")}')">삭제</button>
            </div>
        </div>`;
    },

    async generate() {
        const prompt = document.getElementById('img-prompt').value.trim();
        if (!prompt) { Toast.error('프롬프트를 입력하세요'); return; }

        const btn = document.getElementById('img-gen-btn');
        btn.disabled = true;
        btn.innerHTML = '<div class="spinner"></div> 생성 중...';

        try {
            await API.generateImage({
                prompt,
                model: document.getElementById('img-model').value || null,
                filename_hint: document.getElementById('img-filename').value.trim() || '',
                project: this.projectSlug,
            });
            Toast.success('이미지가 생성되었습니다!');
            document.getElementById('img-prompt').value = '';
            document.getElementById('img-filename').value = '';
            await this.loadGallery();
        } catch (e) {
            Toast.error('이미지 생성 실패: ' + e.message);
        } finally {
            btn.disabled = false;
            btn.textContent = '이미지 생성';
        }
    },

    async deleteImage(filename) {
        if (!confirm('이 이미지를 삭제하시겠습니까?')) return;
        try {
            await API.deleteImage(filename, this.projectSlug);
            Toast.success('이미지가 삭제되었습니다');
            await this.loadGallery();
        } catch (e) {
            Toast.error('삭제 실패: ' + e.message);
        }
    },

    showModal(src, prompt) {
        const overlay = document.getElementById('image-modal-overlay');
        document.getElementById('image-modal-img').src = src;
        document.getElementById('image-modal-prompt').textContent = prompt;
        overlay.classList.remove('hidden');
    },

    closeModal() {
        document.getElementById('image-modal-overlay').classList.add('hidden');
    }
};
