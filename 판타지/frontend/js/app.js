window.App = {
    currentProject: null,
    currentPage: 'projects',

    init() {
        window.addEventListener('hashchange', () => this.route());
        this.route();
    },

    async route() {
        const hash = location.hash.slice(1) || 'projects';
        const page = hash.split('/')[0];
        this.currentPage = page;
        this.updateNav(page);

        const container = document.getElementById('page-container');

        if (page === 'projects') {
            this.currentProject = null;
            document.getElementById('nav-menu').style.display = 'none';
            document.getElementById('project-title-display').textContent = '프로젝트를 선택하세요';
            await ProjectList.render(container);
        } else if (this.currentProject) {
            document.getElementById('nav-menu').style.display = '';
            switch (page) {
                case 'dashboard':
                    await Dashboard.render(container, this.currentProject.id);
                    break;
                case 'world':
                    await WorldBuilder.render(container, this.currentProject.id);
                    break;
                case 'characters':
                    await CharacterManager.render(container, this.currentProject.id);
                    break;
                case 'plot':
                    await PlotDesigner.render(container, this.currentProject.id);
                    break;
                case 'chapters':
                    await ChapterWriter.render(container, this.currentProject.id);
                    break;
                case 'images':
                    await ImageGallery.render(container, this.currentProject.id);
                    break;
                case 'export':
                    this.renderExport(container);
                    break;
                case 'analytics':
                    await Analytics.render(container);
                    break;
                default:
                    location.hash = '#dashboard';
            }
        } else {
            location.hash = '#projects';
        }
    },

    updateNav(page) {
        document.querySelectorAll('.nav-menu a').forEach(a => {
            a.classList.toggle('active', a.dataset.page === page);
        });
    },

    async selectProject(id) {
        try {
            this.currentProject = await API.getProject(id);
            document.getElementById('project-title-display').textContent = this.currentProject.title;
            document.getElementById('nav-menu').style.display = '';
            location.hash = '#dashboard';
        } catch (e) {
            Toast.error('프로젝트 로딩 실패: ' + e.message);
        }
    },

    renderExport(container) {
        const pid = this.currentProject.id;
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>내보내기</h2>
                    <p class="page-desc">완성된 소설을 파일로 내보냅니다</p>
                </div>
            </div>
            <div class="card">
                <div class="export-option">
                    <div class="export-icon">TXT</div>
                    <div class="export-info">
                        <h4>텍스트 파일</h4>
                        <p>순수 텍스트 형식으로 소설 전체를 내보냅니다</p>
                    </div>
                    <a class="btn btn-primary" href="${API.exportTxt(pid)}" target="_blank">다운로드</a>
                </div>
            </div>
            <div class="card">
                <div class="export-option">
                    <div class="export-icon">JSON</div>
                    <div class="export-info">
                        <h4>JSON 파일</h4>
                        <p>세계관, 캐릭터, 플롯, 챕터 등 모든 데이터를 포함합니다</p>
                    </div>
                    <a class="btn btn-primary" href="${API.exportJson(pid)}" target="_blank">다운로드</a>
                </div>
            </div>`;
    }
};

// Initialize
document.addEventListener('DOMContentLoaded', () => App.init());
