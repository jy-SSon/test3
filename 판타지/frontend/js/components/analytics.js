window.Analytics = {
    async render(container) {
        const project = App.currentProject;
        const slug = project?.slug || null;
        container.innerHTML = `
            <div class="section-header">
                <div>
                    <h2>사용 분석</h2>
                    <p class="page-desc">AI 생성 비용과 사용량을 분석합니다</p>
                </div>
            </div>
            <div id="analytics-content">
                <div class="loading-overlay"><div class="spinner"></div> 불러오는 중...</div>
            </div>`;
        await this.load(slug);
    },

    async load(slug) {
        const el = document.getElementById('analytics-content');
        try {
            const data = await API.getTelemetry(slug, 50);
            el.innerHTML = this.buildSummaryCards(data)
                + this.buildCostChart(data)
                + this.buildRollupTable(data)
                + this.buildRecentEvents(data);
        } catch (e) {
            el.innerHTML = `<div class="empty-state"><h3>분석 데이터 로딩 실패</h3><p>${e.message}</p></div>`;
        }
    },

    buildSummaryCards(data) {
        const totals = data.totals || {};
        const rollup = data.rollup || [];
        const totalTokens = rollup.reduce((s, r) => s + (r.ti || 0) + (r.tout || 0), 0);

        return `
        <div class="stats-grid stats-grid-3">
            <div class="card stat-card">
                <div class="stat-label">총 생성 횟수</div>
                <div class="stat-value">${(totals.n || 0).toLocaleString()}</div>
                <div class="stat-sub">회</div>
            </div>
            <div class="card stat-card">
                <div class="stat-label">총 비용</div>
                <div class="stat-value">$${(totals.total_cost || 0).toFixed(4)}</div>
                <div class="stat-sub">USD</div>
            </div>
            <div class="card stat-card">
                <div class="stat-label">총 토큰</div>
                <div class="stat-value">${totalTokens.toLocaleString()}</div>
                <div class="stat-sub">tokens</div>
            </div>
        </div>`;
    },

    buildCostChart(data) {
        const rollup = data.rollup || [];
        if (!rollup.length) return '';

        const providerCosts = {};
        rollup.forEach(r => {
            const key = r.provider || 'unknown';
            providerCosts[key] = (providerCosts[key] || 0) + (r.cost || 0);
        });
        const entries = Object.entries(providerCosts).sort((a, b) => b[1] - a[1]);
        const max = Math.max(...entries.map(([, v]) => v));

        if (max === 0) return '';

        const bars = entries.map(([provider, cost]) => {
            const pct = Math.round((cost / max) * 100);
            return `
            <div class="bar-row">
                <span class="bar-label">${provider}</span>
                <div class="bar-track"><div class="bar bar-cost" style="width:${pct}%"></div></div>
                <span class="bar-value">$${cost.toFixed(4)}</span>
            </div>`;
        }).join('');

        return `
        <div class="card">
            <div class="card-header"><span class="card-title">프로바이더별 비용 분포</span></div>
            <div class="bar-chart">${bars}</div>
        </div>`;
    },

    buildRollupTable(data) {
        const rollup = data.rollup || [];
        if (!rollup.length) return '';

        const rows = rollup.map(r => `
            <tr>
                <td>${r.provider || '-'}</td>
                <td>${r.model || '-'}</td>
                <td>${r.role || '-'}</td>
                <td>${(r.n || 0).toLocaleString()}</td>
                <td>${((r.ti || 0) + (r.tout || 0)).toLocaleString()}</td>
                <td>$${(r.cost || 0).toFixed(4)}</td>
                <td>${(r.avg_latency || 0).toFixed(0)}ms</td>
            </tr>`).join('');

        return `
        <div class="card">
            <div class="card-header"><span class="card-title">프로바이더별 상세 통계</span></div>
            <div style="overflow-x:auto">
                <table class="data-table">
                    <thead><tr><th>프로바이더</th><th>모델</th><th>역할</th><th>횟수</th><th>토큰</th><th>비용</th><th>평균 지연</th></tr></thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        </div>`;
    },

    buildRecentEvents(data) {
        const recent = data.recent || [];
        if (!recent.length) return '';

        const rows = recent.map(r => {
            const status = r.error ? `<span class="badge" style="background:#e74c3c20;color:#e74c3c">실패</span>` : `<span class="badge" style="background:#2ecc7120;color:#2ecc71">성공</span>`;
            return `<tr>
                <td>${r.provider || '-'}</td>
                <td>${r.model || '-'}</td>
                <td>${r.role || '-'}</td>
                <td>${((r.tokens_in || 0) + (r.tokens_out || 0)).toLocaleString()}</td>
                <td>$${(r.cost_usd || 0).toFixed(4)}</td>
                <td>${(r.latency_ms || 0).toFixed(0)}ms</td>
                <td>${status}</td>
            </tr>`;
        }).join('');

        return `
        <div class="card">
            <div class="card-header"><span class="card-title">최근 이벤트 로그</span></div>
            <div style="overflow-x:auto">
                <table class="data-table">
                    <thead><tr><th>프로바이더</th><th>모델</th><th>역할</th><th>토큰</th><th>비용</th><th>지연</th><th>상태</th></tr></thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        </div>`;
    }
};
