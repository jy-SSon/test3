// API Client wrapper
const API = {
    base: '/api',

    async request(method, path, body = null) {
        const opts = {
            method,
            headers: { 'Content-Type': 'application/json' },
        };
        if (body) opts.body = JSON.stringify(body);
        const res = await fetch(this.base + path, opts);
        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: '요청 실패' }));
            throw new Error(err.detail || '요청 실패');
        }
        const text = await res.text();
        return text ? JSON.parse(text) : null;
    },

    // Projects
    getProjects() { return this.request('GET', '/projects'); },
    createProject(data) { return this.request('POST', '/projects', data); },
    getProject(id) { return this.request('GET', `/projects/${id}`); },
    updateProject(id, data) { return this.request('PUT', `/projects/${id}`, data); },
    deleteProject(id) { return this.request('DELETE', `/projects/${id}`); },

    // World
    getWorld(pid) { return this.request('GET', `/projects/${pid}/world`); },
    saveWorld(pid, data) { return this.request('PUT', `/projects/${pid}/world`, data); },
    generateWorld(pid, data) { return this.request('POST', `/projects/${pid}/world/generate`, data); },

    // Characters
    getCharacters(pid) { return this.request('GET', `/projects/${pid}/characters`); },
    createCharacter(pid, data) { return this.request('POST', `/projects/${pid}/characters`, data); },
    getCharacter(pid, cid) { return this.request('GET', `/projects/${pid}/characters/${cid}`); },
    updateCharacter(pid, cid, data) { return this.request('PUT', `/projects/${pid}/characters/${cid}`, data); },
    deleteCharacter(pid, cid) { return this.request('DELETE', `/projects/${pid}/characters/${cid}`); },
    generateCharacter(pid, data) { return this.request('POST', `/projects/${pid}/characters/generate`, data); },

    // Relationships
    getRelationships(pid) { return this.request('GET', `/projects/${pid}/characters/relationships/all`); },
    createRelationship(pid, data) { return this.request('POST', `/projects/${pid}/characters/relationships`, data); },
    deleteRelationship(pid, rid) { return this.request('DELETE', `/projects/${pid}/characters/relationships/${rid}`); },

    // Plot
    getArcs(pid) { return this.request('GET', `/projects/${pid}/plot/arcs`); },
    createArc(pid, data) { return this.request('POST', `/projects/${pid}/plot/arcs`, data); },
    updateArc(pid, aid, data) { return this.request('PUT', `/projects/${pid}/plot/arcs/${aid}`, data); },
    deleteArc(pid, aid) { return this.request('DELETE', `/projects/${pid}/plot/arcs/${aid}`); },
    getEvents(pid, arcId) {
        const q = arcId ? `?arc_id=${arcId}` : '';
        return this.request('GET', `/projects/${pid}/plot/events${q}`);
    },
    createEvent(pid, data) { return this.request('POST', `/projects/${pid}/plot/events`, data); },
    updateEvent(pid, eid, data) { return this.request('PUT', `/projects/${pid}/plot/events/${eid}`, data); },
    deleteEvent(pid, eid) { return this.request('DELETE', `/projects/${pid}/plot/events/${eid}`); },
    generatePlot(pid, data) { return this.request('POST', `/projects/${pid}/plot/generate`, data); },

    // Chapters
    getChapters(pid) { return this.request('GET', `/projects/${pid}/chapters`); },
    createChapter(pid, data) { return this.request('POST', `/projects/${pid}/chapters`, data); },
    getChapter(pid, cid) { return this.request('GET', `/projects/${pid}/chapters/${cid}`); },
    updateChapter(pid, cid, data) { return this.request('PUT', `/projects/${pid}/chapters/${cid}`, data); },
    deleteChapter(pid, cid) { return this.request('DELETE', `/projects/${pid}/chapters/${cid}`); },
    getVersions(pid, cid) { return this.request('GET', `/projects/${pid}/chapters/${cid}/versions`); },

    // Chapter Generation (SSE streaming)
    generateChapterStream(pid, data) {
        return fetch(`${this.base}/projects/${pid}/chapters/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
    },
    regenerateChapterStream(pid, cid, data) {
        return fetch(`${this.base}/projects/${pid}/chapters/${cid}/regenerate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
    },
    reviewChapter(pid, cid, data) {
        return this.request('POST', `/projects/${pid}/chapters/${cid}/review`, data);
    },

    // Export
    exportTxt(pid) { return `/api/projects/${pid}/export/txt`; },
    exportJson(pid) { return `/api/projects/${pid}/export/json`; },

    // Dashboard
    getDashboard(projectRef) { return this.request('GET', `/dashboard/${projectRef}`); },
    getFacts(projectRef) { return this.request('GET', `/dashboard/facts/${projectRef}`); },

    // Images
    getImages(project) {
        const q = project ? `?project=${encodeURIComponent(project)}` : '';
        return this.request('GET', `/images${q}`);
    },
    generateImage(data) { return this.request('POST', '/images/generate', data); },
    deleteImage(filename, project) {
        const q = project ? `?project=${encodeURIComponent(project)}` : '';
        return this.request('DELETE', `/images/${encodeURIComponent(filename)}${q}`);
    },

    // Telemetry
    getTelemetry(project, limit) {
        const params = new URLSearchParams();
        if (project) params.set('project', project);
        if (limit) params.set('limit', String(limit));
        const q = params.toString();
        return this.request('GET', `/telemetry${q ? '?' + q : ''}`);
    },

    // System
    getSystemInfo() { return this.request('GET', '/system/info'); },
    getSystemStats() { return this.request('GET', '/system/stats'); },
};
