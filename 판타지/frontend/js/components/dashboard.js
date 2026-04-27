window.Dashboard = {
    projectId: null,
    _animFrameId: null,

    async render(container, projectId) {
        this.projectId = projectId;
        this._cleanup();
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>대시보드</h2>
                    <p class="page-desc">프로젝트 진행 상황을 한눈에 확인합니다</p>
                </div>
            </div>
            <div id="dashboard-content">
                <div class="loading-overlay"><div class="spinner"></div> 불러오는 중...</div>
            </div>`;
        await this.load();
    },

    _cleanup() {
        if (this._animFrameId) {
            cancelAnimationFrame(this._animFrameId);
            this._animFrameId = null;
        }
    },

    async load() {
        const el = document.getElementById('dashboard-content');
        try {
            const project = App.currentProject;
            const ref = project.slug || project.id;
            const data = await API.getDashboard(ref);
            el.innerHTML =
                this.buildHero(data) +
                this.buildBarChart(data) +
                this.buildTimeline(data) +
                this.buildRelationshipNetwork(data) +
                this.buildFactHeatmap(data) +
                this.buildChapterTable(data);
            this._startCountUp();
            this._initRelationshipCanvas(data);
        } catch (e) {
            el.innerHTML = `<div class="empty-state"><h3>대시보드 로딩 실패</h3><p>${e.message}</p></div>`;
        }
    },

    /* ═══════════════════════════════════════════
       2-1. Hero Section
    ═══════════════════════════════════════════ */
    buildHero(data) {
        const p = data.project || {};
        const chapters = data.chapters || [];
        const facts = data.facts || {};
        const targetCh = p.target_chapters || chapters.length || 1;
        const completedCh = chapters.filter(c => c.status === 'completed').length;
        const pct = Math.min(Math.round((completedCh / targetCh) * 100), 100);
        const totalChars = chapters.reduce((s, c) => s + (c.len || 0), 0);

        return `
        <div class="dash-hero">
            <div class="dash-hero-left">
                <h2 class="dash-hero-title">${p.title || '(untitled)'}</h2>
                ${p.genre ? `<span class="dash-genre-badge">${p.genre}</span>` : ''}
                <div class="dash-hero-sub">평균 챕터 분량: ${(data.chapter_avg_len || 0).toLocaleString()}자</div>
            </div>
            <div class="dash-hero-center">
                <div class="circular-progress" style="--progress:${pct}">
                    <div class="circular-progress-inner">
                        <span class="circular-progress-value" data-countup="${pct}">0</span>
                        <span class="circular-progress-unit">%</span>
                    </div>
                </div>
                <div class="circular-progress-label">챕터 완료율</div>
            </div>
            <div class="dash-hero-right">
                <div class="kpi-card">
                    <div class="kpi-value" data-countup="${totalChars}">0</div>
                    <div class="kpi-label">총 글자수</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-value" data-countup="${completedCh}">0</div>
                    <div class="kpi-label">완료 챕터</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-value" data-countup="${facts.total || 0}">0</div>
                    <div class="kpi-label">팩트 수</div>
                </div>
            </div>
        </div>`;
    },

    /* ═══════════════════════════════════════════
       Count-up animation
    ═══════════════════════════════════════════ */
    _startCountUp() {
        const els = document.querySelectorAll('[data-countup]');
        if (!els.length) return;
        const duration = 1200;
        const start = performance.now();
        const targets = Array.from(els).map(el => ({
            el,
            target: parseInt(el.dataset.countup, 10) || 0,
        }));
        const tick = (now) => {
            const t = Math.min((now - start) / duration, 1);
            const ease = 1 - Math.pow(1 - t, 3);
            targets.forEach(({ el, target }) => {
                el.textContent = Math.round(target * ease).toLocaleString();
            });
            if (t < 1) {
                this._animFrameId = requestAnimationFrame(tick);
            }
        };
        this._animFrameId = requestAnimationFrame(tick);
    },

    /* ═══════════════════════════════════════════
       2-2. Chapter Bar Chart (vertical CSS bars)
    ═══════════════════════════════════════════ */
    buildBarChart(data) {
        const chapters = data.chapters || [];
        if (!chapters.length) return '';

        const maxLen = Math.max(...chapters.map(c => c.len || 0), 1);
        const statusColors = { draft: '#e6b31e', completed: '#2ecc71', reviewing: '#3498db' };

        const bars = chapters.map(c => {
            const h = Math.max(((c.len || 0) / maxLen) * 100, 2);
            const color = statusColors[c.status] || '#888';
            return `
            <div class="vbar-col" data-tooltip="${c.title}\n${(c.len || 0).toLocaleString()}자 | 팩트 ${c.facts || 0}개">
                <div class="vbar-bar" style="height:${h}%;background:${color}"></div>
                <div class="vbar-label">${c.n}</div>
            </div>`;
        }).join('');

        const legend = Object.entries(statusColors).map(([k, v]) =>
            `<span class="vbar-legend-item"><span class="vbar-legend-dot" style="background:${v}"></span>${k}</span>`
        ).join('');

        return `
        <div class="card dash-glass-card">
            <div class="card-header">
                <span class="card-title">챕터별 분량</span>
                <div class="vbar-legend">${legend}</div>
            </div>
            <div class="vbar-chart">${bars}</div>
        </div>`;
    },

    /* ═══════════════════════════════════════════
       2-3. Story Structure Timeline
    ═══════════════════════════════════════════ */
    buildTimeline(data) {
        const arcs = data.plot_arcs || [];
        if (!arcs.length) return '';

        const allEvents = arcs.flatMap(arc => (arc.events || []).map(e => ({ ...e, arcTitle: arc.title })));
        if (!allEvents.length) return '';

        allEvents.sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0));

        const typeColors = {
            '발단': '#2ecc71', '전개': '#3498db', '위기': '#f39c12',
            '절정': '#e74c3c', '결말': '#9b59b6', '반전': '#e91e63', '일반': '#888',
        };

        const items = allEvents.map(e => {
            const color = typeColors[e.event_type] || '#888';
            return `
            <div class="tl-item">
                <div class="tl-dot" style="background:${color}"></div>
                <div class="tl-content">
                    <span class="tl-type" style="background:${color}20;color:${color}">${e.event_type}</span>
                    <div class="tl-title">${e.title}</div>
                    ${e.target_chapter ? `<div class="tl-chapter">제${e.target_chapter}장</div>` : ''}
                </div>
            </div>`;
        }).join('');

        return `
        <div class="card dash-glass-card">
            <div class="card-header"><span class="card-title">스토리 구조 타임라인</span></div>
            <div class="tl-container">${items}</div>
        </div>`;
    },

    /* ═══════════════════════════════════════════
       2-4. Character Relationship Network (Canvas)
    ═══════════════════════════════════════════ */
    buildRelationshipNetwork(data) {
        const characters = data.characters || [];
        const relationships = data.relationships || [];
        if (characters.length < 2 || !relationships.length) return '';

        return `
        <div class="card dash-glass-card">
            <div class="card-header"><span class="card-title">캐릭터 관계망</span></div>
            <div class="canvas-container">
                <canvas id="rel-canvas"></canvas>
            </div>
            <div class="rel-legend">
                <span class="rel-legend-item"><span class="rel-legend-dot" style="background:#e6b31e"></span>주인공</span>
                <span class="rel-legend-item"><span class="rel-legend-dot" style="background:#6495ed"></span>조연</span>
                <span class="rel-legend-item"><span class="rel-legend-dot" style="background:#e74c3c"></span>적대자</span>
                <span class="rel-legend-item"><span class="rel-legend-dot" style="background:#2ecc71"></span>멘토</span>
            </div>
        </div>`;
    },

    _initRelationshipCanvas(data) {
        const canvas = document.getElementById('rel-canvas');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        const characters = data.characters || [];
        const relationships = data.relationships || [];
        if (characters.length < 2 || !relationships.length) return;

        const container = canvas.parentElement;
        const dpr = window.devicePixelRatio || 1;
        const rect = container.getBoundingClientRect();
        const W = rect.width;
        const H = 500;
        canvas.width = W * dpr;
        canvas.height = H * dpr;
        canvas.style.width = W + 'px';
        canvas.style.height = H + 'px';
        ctx.scale(dpr, dpr);

        const roleColors = {
            '주인공': '#e6b31e', '조연': '#6495ed',
            '적대자': '#e74c3c', '멘토': '#2ecc71',
        };

        const nodes = characters.map((c, i) => ({
            id: c.id,
            name: c.name,
            role: c.role,
            color: roleColors[c.role] || '#888',
            x: W / 2 + Math.cos(i * 2 * Math.PI / characters.length) * (W * 0.3),
            y: H / 2 + Math.sin(i * 2 * Math.PI / characters.length) * (H * 0.3),
            vx: 0, vy: 0,
            radius: c.role === '주인공' ? 28 : 22,
        }));

        const nodeMap = {};
        nodes.forEach(n => nodeMap[n.id] = n);

        const edges = relationships.filter(
            r => nodeMap[r.character_id_1] && nodeMap[r.character_id_2]
        ).map(r => ({
            source: nodeMap[r.character_id_1],
            target: nodeMap[r.character_id_2],
            type: r.relationship_type,
        }));

        // Force-directed layout
        const idealDist = 140;
        const repulsion = 8000;
        const attraction = 0.005;
        const damping = 0.85;

        for (let iter = 0; iter < 120; iter++) {
            for (let i = 0; i < nodes.length; i++) {
                for (let j = i + 1; j < nodes.length; j++) {
                    const a = nodes[i], b = nodes[j];
                    let dx = a.x - b.x, dy = a.y - b.y;
                    let dist = Math.sqrt(dx * dx + dy * dy) || 1;
                    let force = repulsion / (dist * dist);
                    let fx = (dx / dist) * force, fy = (dy / dist) * force;
                    a.vx += fx; a.vy += fy;
                    b.vx -= fx; b.vy -= fy;
                }
            }
            edges.forEach(e => {
                let dx = e.target.x - e.source.x, dy = e.target.y - e.source.y;
                let dist = Math.sqrt(dx * dx + dy * dy) || 1;
                let force = (dist - idealDist) * attraction;
                let fx = (dx / dist) * force, fy = (dy / dist) * force;
                e.source.vx += fx; e.source.vy += fy;
                e.target.vx -= fx; e.target.vy -= fy;
            });
            nodes.forEach(n => {
                n.vx += (W / 2 - n.x) * 0.001;
                n.vy += (H / 2 - n.y) * 0.001;
                n.vx *= damping; n.vy *= damping;
                n.x += n.vx; n.y += n.vy;
                n.x = Math.max(n.radius + 10, Math.min(W - n.radius - 10, n.x));
                n.y = Math.max(n.radius + 10, Math.min(H - n.radius - 10, n.y));
            });
        }

        // Draw edges
        ctx.clearRect(0, 0, W, H);
        edges.forEach(e => {
            ctx.beginPath();
            ctx.moveTo(e.source.x, e.source.y);
            ctx.lineTo(e.target.x, e.target.y);
            ctx.strokeStyle = 'rgba(255,255,255,0.15)';
            ctx.lineWidth = 1.5;
            ctx.stroke();
            const mx = (e.source.x + e.target.x) / 2;
            const my = (e.source.y + e.target.y) / 2;
            ctx.font = '11px "Noto Sans KR", sans-serif';
            ctx.fillStyle = '#888';
            ctx.textAlign = 'center';
            ctx.fillText(e.type, mx, my - 4);
        });

        // Draw nodes
        nodes.forEach(n => {
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.radius + 6, 0, Math.PI * 2);
            ctx.fillStyle = n.color + '15';
            ctx.fill();
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
            ctx.fillStyle = '#1a1a2e';
            ctx.fill();
            ctx.strokeStyle = n.color;
            ctx.lineWidth = 2.5;
            ctx.stroke();
            ctx.font = 'bold 12px "Noto Sans KR", sans-serif';
            ctx.fillStyle = '#e0e0e0';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(n.name, n.x, n.y);
        });
    },

    /* ═══════════════════════════════════════════
       2-5. Fact Density Heatmap
    ═══════════════════════════════════════════ */
    buildFactHeatmap(data) {
        const chapters = data.chapters || [];
        if (!chapters.length) return '';

        const maxFacts = Math.max(...chapters.map(c => c.facts || 0), 1);

        const cells = chapters.map(c => {
            const intensity = (c.facts || 0) / maxFacts;
            const alpha = Math.max(intensity, 0.08);
            return `
            <div class="heatmap-cell" style="background:rgba(230,179,30,${alpha})"
                 data-tooltip="제${c.n}장: ${c.facts || 0}개 팩트">
                <span class="heatmap-cell-num">${c.n}</span>
                <span class="heatmap-cell-val">${c.facts || 0}</span>
            </div>`;
        }).join('');

        return `
        <div class="card dash-glass-card">
            <div class="card-header"><span class="card-title">팩트 밀도 히트맵</span></div>
            <div class="heatmap-grid">${cells}</div>
            <div class="heatmap-scale">
                <span>적음</span>
                <div class="heatmap-scale-bar"></div>
                <span>많음</span>
            </div>
        </div>`;
    },

    /* ═══════════════════════════════════════════
       2-6. Chapter Status Table (improved)
    ═══════════════════════════════════════════ */
    buildChapterTable(data) {
        const chapters = data.chapters || [];
        if (!chapters.length) {
            return '<div class="card dash-glass-card"><div class="empty-state"><h3>아직 챕터가 없습니다</h3></div></div>';
        }

        const p = data.project || {};
        const targetLen = p.target_length || 0;

        const rows = chapters.map(c => {
            const pct = targetLen > 0 ? Math.min(Math.round((c.len / targetLen) * 100), 100) : 0;
            const statusMap = {
                draft: { color: '#e6b31e', label: '초안' },
                completed: { color: '#2ecc71', label: '완료' },
                reviewing: { color: '#3498db', label: '검토중' },
            };
            const st = statusMap[c.status] || { color: '#888', label: c.status || 'draft' };

            return `<tr>
                <td>${c.n}</td>
                <td class="td-title">${c.title || '(제목 없음)'}</td>
                <td>${(c.len || 0).toLocaleString()}자</td>
                <td>
                    <div class="table-progress">
                        <div class="table-progress-fill" style="width:${pct}%"></div>
                    </div>
                    <span class="table-progress-label">${pct}%</span>
                </td>
                <td>${c.facts || 0}</td>
                <td><span class="dash-badge" style="--badge-color:${st.color}">${st.label}</span></td>
            </tr>`;
        }).join('');

        return `
        <div class="card dash-glass-card">
            <div class="card-header"><span class="card-title">챕터 현황</span></div>
            <table class="data-table">
                <thead><tr>
                    <th>번호</th><th>제목</th><th>분량</th><th>진행률</th><th>팩트</th><th>상태</th>
                </tr></thead>
                <tbody>${rows}</tbody>
            </table>
        </div>`;
    },
};
