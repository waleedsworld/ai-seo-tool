/**
 * Reusable UI Components for the Admin Dashboard.
 * Toast, Modal, ConfirmDialog, DataTable, TabPanel, FormBuilder, LoadingSpinner, EmptyState
 */

/* ===== TOAST ===== */
const Toast = {
    _el: null,
    _timeout: null,

    _getEl() {
        if (!this._el) this._el = document.getElementById('global-toast');
        return this._el;
    },

    show(message, type = 'success') {
        const el = this._getEl();
        if (!el) return;
        const icon = el.querySelector('.toast-icon');
        const msg = el.querySelector('.toast-msg');
        msg.textContent = message;
        icon.className = 'toast-icon';
        if (type === 'success') {
            icon.innerHTML = '<iconify-icon icon="solar:check-circle-linear" class="text-emerald-400" width="20"></iconify-icon>';
        } else if (type === 'error') {
            icon.innerHTML = '<iconify-icon icon="solar:danger-triangle-linear" class="text-rose-400" width="20"></iconify-icon>';
        } else {
            icon.innerHTML = '<iconify-icon icon="solar:info-circle-linear" class="text-blue-400" width="20"></iconify-icon>';
        }
        el.classList.remove('translate-y-20', 'opacity-0');
        clearTimeout(this._timeout);
        this._timeout = setTimeout(() => el.classList.add('translate-y-20', 'opacity-0'), 3500);
    },

    success(m) { this.show(m, 'success'); },
    error(m) { this.show(m, 'error'); },
    info(m) { this.show(m, 'info'); },
};

/* ===== MODAL ===== */
const Modal = {
    show(title, contentHtml, opts = {}) {
        let overlay = document.getElementById('global-modal-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.id = 'global-modal-overlay';
            overlay.className = 'fixed inset-0 bg-slate-900/50 backdrop-blur-sm z-50 flex items-center justify-center p-4';
            document.body.appendChild(overlay);
        }
        const width = opts.width || 'max-w-lg';
        const footer = opts.footer || '';
        overlay.innerHTML = `
            <div class="bg-white ${width} w-full rounded-xl shadow-2xl flex flex-col max-h-[90vh] overflow-hidden fade-in">
                <div class="px-6 py-4 border-b border-slate-200 flex items-center justify-between flex-shrink-0">
                    <h3 class="text-sm font-semibold text-slate-900">${title}</h3>
                    <button onclick="Modal.hide()" class="text-slate-400 hover:text-slate-600">
                        <iconify-icon icon="solar:close-circle-linear" width="22"></iconify-icon>
                    </button>
                </div>
                <div class="p-6 overflow-y-auto flex-1 modal-body">${contentHtml}</div>
                ${footer ? `<div class="px-6 py-4 border-t border-slate-200 bg-slate-50 flex justify-end gap-3 flex-shrink-0">${footer}</div>` : ''}
            </div>`;
        overlay.classList.remove('hidden');
        overlay.addEventListener('click', (e) => { if (e.target === overlay) Modal.hide(); });
    },

    hide() {
        const overlay = document.getElementById('global-modal-overlay');
        if (overlay) overlay.remove();
    },

    getBody() {
        const overlay = document.getElementById('global-modal-overlay');
        return overlay ? overlay.querySelector('.modal-body') : null;
    },
};

/* ===== CONFIRM DIALOG ===== */
const ConfirmDialog = {
    show(message, onConfirm, opts = {}) {
        const btnText = opts.confirmText || 'Confirm';
        const btnClass = opts.danger
            ? 'bg-rose-600 hover:bg-rose-700 text-white'
            : 'bg-brand-600 hover:bg-brand-700 text-white';
        Modal.show(opts.title || 'Confirm Action', `<p class="text-sm text-slate-600">${message}</p>`, {
            footer: `
                <button onclick="Modal.hide()" class="px-4 py-2 text-sm font-medium text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button id="confirm-action-btn" class="px-4 py-2 text-sm font-medium ${btnClass} rounded-lg shadow-sm">${btnText}</button>`,
        });
        document.getElementById('confirm-action-btn').addEventListener('click', () => { Modal.hide(); onConfirm(); });
    },
};

/* ===== TAB PANEL ===== */
const TabPanel = {
    init(container, tabs, defaultTab) {
        const el = typeof container === 'string' ? document.getElementById(container) : container;
        if (!el) return;
        const active = defaultTab || tabs[0].id;

        // Use flex-wrap for many tabs so they don't overflow
        let headerHtml = '<div class="flex flex-wrap items-center gap-1 bg-slate-100/80 p-1 rounded-xl mb-4">';
        tabs.forEach(t => {
            const isActive = t.id === active;
            const icon = t.icon ? `<iconify-icon icon="${t.icon}" width="13"></iconify-icon>` : '';
            headerHtml += `<button data-tab="${t.id}" class="tab-btn px-2.5 py-1.5 rounded-lg text-[11px] font-medium transition-all whitespace-nowrap flex items-center gap-1 ${isActive ? 'bg-white shadow-sm text-slate-900 ring-1 ring-slate-200/60' : 'text-slate-500 hover:text-slate-700 hover:bg-white/50'}">${icon}${t.label}</button>`;
        });
        headerHtml += '</div>';

        let panelsHtml = '';
        tabs.forEach(t => {
            panelsHtml += `<div data-tab-panel="${t.id}" class="tab-panel ${t.id === active ? '' : 'hidden'}">${t.content || ''}</div>`;
        });

        el.innerHTML = headerHtml + panelsHtml;

        el.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                el.querySelectorAll('.tab-btn').forEach(b => {
                    b.classList.remove('bg-white', 'shadow-sm', 'text-slate-900', 'ring-1', 'ring-slate-200/60');
                    b.classList.add('text-slate-500');
                });
                btn.classList.add('bg-white', 'shadow-sm', 'text-slate-900', 'ring-1', 'ring-slate-200/60');
                btn.classList.remove('text-slate-500');
                el.querySelectorAll('.tab-panel').forEach(p => p.classList.add('hidden'));
                el.querySelector(`[data-tab-panel="${btn.dataset.tab}"]`).classList.remove('hidden');
                const tab = tabs.find(t => t.id === btn.dataset.tab);
                if (tab && tab.onActivate) tab.onActivate();
            });
        });

        // Fire onActivate for default
        const activeTab = tabs.find(t => t.id === active);
        if (activeTab && activeTab.onActivate) activeTab.onActivate();
    },
};

/* ===== DATA TABLE ===== */
const DataTable = {
    /**
     * Render a data table into a container.
     * config: { columns: [{key, label, render?, width?}], data: [], onRowClick?, actions?: [{label, icon, onClick, danger?}], emptyText? }
     */
    render(container, config) {
        const el = typeof container === 'string' ? document.getElementById(container) : container;
        if (!el) return;
        const { columns, data, onRowClick, actions, emptyText } = config;

        if (!data || data.length === 0) {
            el.innerHTML = EmptyState.html(emptyText || 'No data found');
            return;
        }

        let html = '<div class="overflow-x-auto"><table class="w-full text-left text-sm">';
        html += '<thead class="bg-slate-50 text-slate-500 font-medium text-xs uppercase tracking-wider"><tr>';
        columns.forEach(c => html += `<th class="px-5 py-3 font-medium" ${c.width ? `style="width:${c.width}"` : ''}>${c.label}</th>`);
        if (actions) html += '<th class="px-5 py-3 font-medium text-right">Actions</th>';
        html += '</tr></thead><tbody class="divide-y divide-slate-100">';

        data.forEach((row, idx) => {
            const clickable = onRowClick ? 'cursor-pointer hover:bg-slate-50' : '';
            html += `<tr class="${clickable} group transition-colors" data-row-idx="${idx}">`;
            columns.forEach(c => {
                const val = c.render ? c.render(row[c.key], row) : (row[c.key] || '');
                html += `<td class="px-5 py-3">${val}</td>`;
            });
            if (actions) {
                html += '<td class="px-5 py-3 text-right"><div class="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">';
                actions.forEach((a, ai) => {
                    const cls = a.danger ? 'text-rose-500 hover:bg-rose-50' : 'text-slate-500 hover:bg-slate-100';
                    html += `<button data-action-idx="${ai}" data-row-idx="${idx}" class="p-1.5 rounded ${cls}" title="${a.label}"><iconify-icon icon="${a.icon}" width="16"></iconify-icon></button>`;
                });
                html += '</div></td>';
            }
            html += '</tr>';
        });

        html += '</tbody></table></div>';
        el.innerHTML = html;

        // Bind row clicks
        if (onRowClick) {
            el.querySelectorAll('tr[data-row-idx]').forEach(tr => {
                tr.addEventListener('click', (e) => {
                    if (e.target.closest('button[data-action-idx]')) return;
                    if (e.target.closest('input[type="checkbox"]')) return;
                    onRowClick(data[parseInt(tr.dataset.rowIdx)]);
                });
            });
        }

        // Bind action clicks
        if (actions) {
            el.querySelectorAll('button[data-action-idx]').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    const action = actions[parseInt(btn.dataset.actionIdx)];
                    const row = data[parseInt(btn.dataset.rowIdx)];
                    if (action.onClick) action.onClick(row);
                });
            });
        }
    },
};

/* ===== FORM BUILDER ===== */
const FormBuilder = {
    /**
     * Render a form.
     * fields: [{name, label, type, required?, placeholder?, options?, value?, rows?}]
     * Returns HTML string.
     */
    _esc(str) {
        if (!str) return '';
        const d = document.createElement('div');
        d.textContent = str;
        return d.innerHTML;
    },

    html(fields) {
        const esc = this._esc;
        let h = '<div class="space-y-4">';
        fields.forEach(f => {
            h += `<div>`;
            h += `<label class="block text-xs font-medium text-slate-700 mb-1.5">${esc(f.label)}${f.required ? ' <span class="text-rose-500">*</span>' : ''}</label>`;
            const cls = 'w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500';
            if (f.type === 'textarea') {
                h += `<textarea name="${esc(f.name)}" class="${cls}" rows="${f.rows || 3}" placeholder="${esc(f.placeholder || '')}">${esc(f.value || '')}</textarea>`;
            } else if (f.type === 'select') {
                h += `<select name="${esc(f.name)}" class="${cls}">`;
                (f.options || []).forEach(o => {
                    const val = typeof o === 'object' ? o.value : o;
                    const lab = typeof o === 'object' ? o.label : o;
                    h += `<option value="${esc(String(val))}" ${String(val) === String(f.value) ? 'selected' : ''}>${esc(String(lab))}</option>`;
                });
                h += '</select>';
            } else if (f.type === 'checkbox') {
                h += `<label class="flex items-center gap-2"><input type="checkbox" name="${esc(f.name)}" class="accent-brand-600 w-4 h-4" ${f.value ? 'checked' : ''}> <span class="text-sm text-slate-600">${esc(f.placeholder || '')}</span></label>`;
            } else {
                h += `<input type="${f.type || 'text'}" name="${esc(f.name)}" class="${cls}" placeholder="${esc(f.placeholder || '')}" value="${esc(f.value || '')}" ${f.required ? 'required' : ''}>`;
            }
            h += '</div>';
        });
        h += '</div>';
        return h;
    },

    /** Get form values from a container */
    getValues(container) {
        const el = typeof container === 'string' ? document.getElementById(container) : container;
        if (!el) return {};
        const vals = {};
        el.querySelectorAll('input, textarea, select').forEach(inp => {
            if (!inp.name) return;
            if (inp.type === 'checkbox') vals[inp.name] = inp.checked;
            else if (inp.tagName === 'SELECT' && inp.multiple) {
                vals[inp.name] = [...inp.selectedOptions].map((o) => o.value).filter(Boolean);
            } else vals[inp.name] = inp.value;
        });
        return vals;
    },
};

/**
 * Async blog/brand/location pickers for admin (search-backed blog list).
 */
const EntityPicker = {
    _esc(s) {
        return FormBuilder._esc(s == null ? '' : String(s));
    },

    blogLabel(b) {
        const title = (b.title || b.meta_title || 'Untitled').slice(0, 72);
        const kw = (b.target_keyword || '').trim().slice(0, 48);
        return kw ? `${title} — ${kw}` : title;
    },

    async fetchBlogs(search) {
        const params = { per_page: 100, sort_by: 'updated_at', sort_order: 'desc' };
        if (search && String(search).trim()) params.search = String(search).trim();
        const res = await API.get('blogs', params, { silent: true });
        return API.items(res);
    },

    async fetchBrands() {
        const res = await API.get('brands', null, { silent: true });
        return API.items(res);
    },

    async fetchLocations() {
        const res = await API.get('locations', { per_page: 500 }, { silent: true });
        return API.items(res);
    },

    blogOptionsHtml(items, selectedId) {
        let h = `<option value="">${this._esc('— Select blog —')}</option>`;
        (items || []).forEach((b) => {
            const sel = b.id === selectedId ? ' selected' : '';
            h += `<option value="${this._esc(b.id)}"${sel}>${this._esc(this.blogLabel(b))}</option>`;
        });
        return h;
    },

    brandOptionsHtml(items, selectedId) {
        let h = `<option value="">${this._esc('— Select brand —')}</option>`;
        (items || []).forEach((b) => {
            const sel = b.id === selectedId ? ' selected' : '';
            const lab = b.name || b.slug || b.id;
            h += `<option value="${this._esc(b.id)}"${sel}>${this._esc(lab)}</option>`;
        });
        return h;
    },

    bindBlogSearch(searchInput, selectEl) {
        if (!searchInput || !selectEl) return;
        let timer = null;
        const run = async () => {
            const q = searchInput.value.trim();
            const cur = selectEl.value;
            const items = await this.fetchBlogs(q);
            selectEl.innerHTML = this.blogOptionsHtml(items, '');
            if (cur && [...selectEl.options].some((o) => o.value === cur)) selectEl.value = cur;
        };
        searchInput.addEventListener('input', () => {
            clearTimeout(timer);
            timer = setTimeout(run, 300);
        });
    },

    /**
     * Renders search + select into container (clears container). select uses name=opts.selectName.
     */
    async mountBlogPicker(container, opts = {}) {
        if (!container) return;
        const selectName = opts.selectName || 'blog_id';
        const required = opts.required ? ' <span class="text-rose-500">*</span>' : '';
        container.innerHTML = `
            <label class="block text-xs font-medium text-slate-700 mb-1.5">Blog${required}</label>
            <input type="search" autocomplete="off" class="ep-blog-search w-full px-3 py-2 text-sm border border-slate-200 rounded-lg mb-2 focus:outline-none focus:ring-2 focus:ring-brand-500/20" placeholder="Search title or keyword…">
            <select name="${this._esc(selectName)}" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 bg-white"><option value="">Loading…</option></select>`;
        const sel = container.querySelector('select');
        const inp = container.querySelector('input.ep-blog-search');
        const items = await this.fetchBlogs('');
        sel.innerHTML = this.blogOptionsHtml(items, '');
        this.bindBlogSearch(inp, sel);
    },

    /** Single select; no search (small lists). */
    async mountBrandPicker(container, opts = {}) {
        if (!container) return;
        const selectName = opts.selectName || 'brand_id';
        const required = opts.required ? ' <span class="text-rose-500">*</span>' : '';
        container.innerHTML = `
            <label class="block text-xs font-medium text-slate-700 mb-1.5">Brand${required}</label>
            <select name="${this._esc(selectName)}" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white"><option value="">Loading…</option></select>`;
        const sel = container.querySelector('select');
        const brands = await this.fetchBrands();
        sel.innerHTML = this.brandOptionsHtml(brands, '');
    },
};

/* ===== STATUS BADGE ===== */
function StatusBadge(status) {
    const map = {
        published: { color: 'emerald', label: 'Published' },
        draft: { color: 'amber', label: 'Draft' },
        active: { color: 'emerald', label: 'Active' },
        inactive: { color: 'slate', label: 'Inactive' },
        running: { color: 'blue', label: 'Running' },
        completed: { color: 'emerald', label: 'Completed' },
        pending: { color: 'amber', label: 'Pending' },
        failed: { color: 'rose', label: 'Failed' },
        cancelled: { color: 'slate', label: 'Cancelled' },
        scheduled: { color: 'indigo', label: 'Scheduled' },
        executed: { color: 'emerald', label: 'Executed' },
    };
    const s = map[status] || { color: 'slate', label: status || 'Unknown' };
    return `<span class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-medium bg-${s.color}-50 text-${s.color}-700 border border-${s.color}-100"><span class="w-1.5 h-1.5 rounded-full bg-${s.color}-500"></span>${s.label}</span>`;
}

/* ===== SEO SCORE BAR ===== */
function SeoScoreBar(score) {
    const s = parseInt(score) || 0;
    const color = s >= 80 ? 'emerald' : s >= 60 ? 'amber' : 'rose';
    return `<div class="flex items-center gap-2"><div class="w-16 h-1.5 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-${color}-500" style="width:${s}%"></div></div><span class="text-xs font-medium text-slate-700">${s}</span></div>`;
}

/* ===== LOADING SPINNER ===== */
const LoadingSpinner = {
    html(text) {
        return `<div class="flex items-center justify-center py-12"><div class="flex items-center gap-3 text-slate-400"><svg class="animate-spin h-5 w-5" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path></svg><span class="text-sm">${text || 'Loading...'}</span></div></div>`;
    },
    show(container, text) {
        const el = typeof container === 'string' ? document.getElementById(container) : container;
        if (el) el.innerHTML = this.html(text);
    },
};

/* ===== EMPTY STATE ===== */
const EmptyState = {
    html(text, icon) {
        return `<div class="flex flex-col items-center justify-center py-16 text-slate-400"><iconify-icon icon="${icon || 'solar:box-linear'}" width="48" class="mb-3 opacity-50"></iconify-icon><p class="text-sm">${text}</p></div>`;
    },
};

/* ===== KPI CARD ===== */
function KpiCard(label, value, icon, iconBg, change) {
    let changeHtml = '';
    if (change !== undefined && change !== null) {
        const isUp = parseFloat(change) >= 0;
        changeHtml = `<span class="text-[10px] font-medium ${isUp ? 'text-emerald-600' : 'text-rose-600'} flex items-center gap-1 ${isUp ? 'bg-emerald-50' : 'bg-rose-50'} px-1.5 py-0.5 rounded-full"><iconify-icon icon="solar:arrow-${isUp ? 'right-up' : 'right-down'}-linear" width="10"></iconify-icon>${Math.abs(change)}%</span>`;
    }
    return `<div class="bg-white p-4 rounded-xl border border-slate-200 shadow-subtle">
        <div class="flex justify-between items-start mb-4">
            <div class="p-2 ${iconBg || 'bg-indigo-50 text-indigo-600'} rounded-lg"><iconify-icon icon="${icon}" width="20"></iconify-icon></div>
            ${changeHtml}
        </div>
        <div class="text-2xl font-semibold text-slate-900 tracking-tight">${value}</div>
        <div class="text-xs text-slate-500 mt-1">${label}</div>
    </div>`;
}

