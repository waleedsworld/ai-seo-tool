/**
 * Centralized API client for the Admin Dashboard.
 * Wraps fetch() with JSON parsing, error handling, and loading states.
 */
const API = {
    BASE: '/api',

    async request(method, path, body, opts = {}) {
        const url = path.startsWith('/') ? path : `${this.BASE}/${path}`;
        const config = {
            method,
            headers: { 'Content-Type': 'application/json' },
        };
        if (body && method !== 'GET') {
            config.body = JSON.stringify(body);
        }
        try {
            const resp = await fetch(url, config);
            const data = await resp.json().catch(() => ({}));
            if (!resp.ok) {
                const msg = data.error || `Request failed (${resp.status})`;
                if (!opts.silent) Toast.error(msg);
                return { ok: false, status: resp.status, error: msg, data };
            }
            return { ok: true, status: resp.status, data };
        } catch (e) {
            const msg = `Network error: ${e.message}`;
            if (!opts.silent) Toast.error(msg);
            return { ok: false, status: 0, error: msg, data: {} };
        }
    },

    get(path, params, opts) {
        let url = path;
        if (params) {
            const qs = new URLSearchParams();
            Object.entries(params).forEach(([k, v]) => {
                if (v !== undefined && v !== null && v !== '') qs.set(k, v);
            });
            const s = qs.toString();
            if (s) url += (url.includes('?') ? '&' : '?') + s;
        }
        return this.request('GET', url, null, opts);
    },

    post(path, body, opts) { return this.request('POST', path, body, opts); },

    /** POST multipart (e.g. file upload). Do not set Content-Type — browser sets boundary. */
    async postForm(path, formData, opts = {}) {
        const url = path.startsWith('/') ? path : `${this.BASE}/${path}`;
        try {
            const resp = await fetch(url, { method: 'POST', body: formData });
            const data = await resp.json().catch(() => ({}));
            if (!resp.ok) {
                const msg = data.error || `Request failed (${resp.status})`;
                if (!opts.silent) Toast.error(msg);
                return { ok: false, status: resp.status, error: msg, data };
            }
            return { ok: true, status: resp.status, data };
        } catch (e) {
            const msg = `Network error: ${e.message}`;
            if (!opts.silent) Toast.error(msg);
            return { ok: false, status: 0, error: msg, data: {} };
        }
    },

    put(path, body, opts) { return this.request('PUT', path, body, opts); },
    del(path, opts) { return this.request('DELETE', path, null, opts); },

    /** Extract list items from paginated response { items: [], page, ... } */
    items(res) {
        if (!res.ok) return [];
        const d = res.data;
        if (Array.isArray(d)) return d;
        if (d && Array.isArray(d.items)) return d.items;
        return [];
    },

    // Convenience: download a file
    async download(path, filename) {
        const url = path.startsWith('/') ? path : `${this.BASE}/${path}`;
        try {
            const resp = await fetch(url);
            const blob = await resp.blob();
            const a = document.createElement('a');
            a.href = URL.createObjectURL(blob);
            a.download = filename || 'download';
            document.body.appendChild(a);
            a.click();
            a.remove();
            URL.revokeObjectURL(a.href);
        } catch (e) {
            Toast.error('Download failed: ' + e.message);
        }
    },
};

