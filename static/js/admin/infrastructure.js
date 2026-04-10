/**
 * Infrastructure pages: A/B Tests, Schedules, Redirects
 */

// ===== A/B TESTS =====
if (document.getElementById('ab-table')) {
    async function loadABTests() {
        LoadingSpinner.show('ab-table');
        const [res, bRes] = await Promise.all([
            API.get('ab-tests', null, { silent: true }),
            API.get('blogs', { per_page: 300, sort_by: 'updated_at', sort_order: 'desc' }, { silent: true }),
        ]);
        const blogById = {};
        API.items(bRes).forEach((b) => { blogById[b.id] = EntityPicker.blogLabel(b); });
        DataTable.render('ab-table', {
            columns: [
                { key: 'blog_id', label: 'Blog', render: (v) => `<span class="text-xs text-slate-700" title="${FormBuilder._esc(v || '')}">${FormBuilder._esc(blogById[v] || v || '—')}</span>` },
                { key: 'variant_a_title', label: 'Variant A', render: (v) => `<span class="font-medium text-slate-800">${v || ''}</span>` },
                { key: 'variant_b_title', label: 'Variant B', render: (v) => `<span class="font-medium text-slate-800">${v || ''}</span>` },
                { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
                { key: 'winner', label: 'Winner', render: (v) => v ? `<span class="text-xs bg-emerald-50 text-emerald-700 px-2 py-0.5 rounded font-medium">${v}</span>` : '' },
            ],
            data: API.items(res),
            actions: [
                { label: 'Results', icon: 'solar:chart-square-linear', onClick: async (r) => {
                    const res = await API.get(`ab-tests/${r.id}/results`);
                    Modal.show('A/B Test Results', `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`, { width: 'max-w-xl' });
                }},
                { label: 'Complete', icon: 'solar:check-circle-linear', onClick: async (r) => { const res = await API.post(`ab-tests/${r.id}/complete`); if (res.ok) { Toast.success('Test completed!'); loadABTests(); } } },
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: (r) => {
                    ConfirmDialog.show('Delete this A/B test?', async () => { await API.del(`ab-tests/${r.id}`); loadABTests(); }, { danger: true });
                }},
            ],
            emptyText: 'No A/B tests.',
        });
    }

    window.openCreateAB = async function () {
        const blogMount = '<div id="ab-create-blog-mount" class="mb-1"></div>';
        Modal.show('Create A/B Test', blogMount + FormBuilder.html([
            { name: 'variant_a_title', label: 'Variant A Title', required: true },
            { name: 'variant_a_description', label: 'Variant A Description', type: 'textarea', rows: 2 },
            { name: 'variant_b_title', label: 'Variant B Title', required: true },
            { name: 'variant_b_description', label: 'Variant B Description', type: 'textarea', rows: 2 },
        ]), {
            width: 'max-w-xl',
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="save-ab-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Create</button>`,
        });
        await EntityPicker.mountBlogPicker(document.getElementById('ab-create-blog-mount'), { selectName: 'blog_id', required: true });
        document.getElementById('save-ab-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            if (!vals.blog_id || !vals.variant_a_title || !vals.variant_b_title) { Toast.error('Fill all required fields'); return; }
            const res = await API.post('ab-tests', vals);
            if (res.ok) { Toast.success('A/B Test created!'); Modal.hide(); loadABTests(); }
        });
    };

    loadABTests();
}

// ===== SCHEDULES =====
if (document.getElementById('sched-tabs')) {
    TabPanel.init('sched-tabs', [
        { id: 'all', label: 'All Schedules', content: '<div id="sched-table"></div>', onActivate: loadSchedules },
        { id: 'pending', label: 'Pending', content: '<div id="sched-pending"></div>', onActivate: loadPending },
    ]);

    async function loadSchedules() {
        LoadingSpinner.show('sched-table');
        const [res, bRes] = await Promise.all([
            API.get('schedules', null, { silent: true }),
            API.get('blogs', { per_page: 300, sort_by: 'updated_at', sort_order: 'desc' }, { silent: true }),
        ]);
        const blogById = {};
        API.items(bRes).forEach((b) => { blogById[b.id] = EntityPicker.blogLabel(b); });
        DataTable.render('sched-table', {
            columns: [
                { key: 'blog_id', label: 'Blog', render: (v) => `<span class="text-xs text-slate-700" title="${FormBuilder._esc(v || '')}">${FormBuilder._esc(blogById[v] || v || '—')}</span>` },
                { key: 'action', label: 'Action', render: (v) => `<span class="font-medium text-slate-800">${v || ''}</span>` },
                { key: 'scheduled_at', label: 'Scheduled', render: (v) => `<span class="text-xs text-slate-400">${v ? new Date(v).toLocaleString() : '--'}</span>` },
                { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
            ],
            data: API.items(res),
            actions: [
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: async (r) => { await API.del(`schedules/${r.id}`); loadSchedules(); } },
            ],
            emptyText: 'No schedules.',
        });
    }

    async function loadPending() {
        LoadingSpinner.show('sched-pending');
        const [res, bRes] = await Promise.all([
            API.get('schedules/pending', null, { silent: true }),
            API.get('blogs', { per_page: 300, sort_by: 'updated_at', sort_order: 'desc' }, { silent: true }),
        ]);
        const blogById = {};
        API.items(bRes).forEach((b) => { blogById[b.id] = EntityPicker.blogLabel(b); });
        DataTable.render('sched-pending', {
            columns: [
                { key: 'blog_id', label: 'Blog', render: (v) => `<span class="text-xs text-slate-700" title="${FormBuilder._esc(v || '')}">${FormBuilder._esc(blogById[v] || v || '—')}</span>` },
                { key: 'action', label: 'Action' },
                { key: 'scheduled_at', label: 'Scheduled', render: (v) => `<span class="text-xs text-slate-400">${v ? new Date(v).toLocaleString() : '--'}</span>` },
            ],
            data: API.items(res),
            emptyText: 'No pending schedules.',
        });
    }

    window.openCreateSchedule = async function () {
        const blogMount = '<div id="sched-create-blog-mount" class="mb-1"></div>';
        Modal.show('Create Schedule', blogMount + FormBuilder.html([
            { name: 'action', label: 'Action', type: 'select', options: ['publish', 'unpublish', 'optimize'] },
            { name: 'scheduled_at', label: 'Scheduled Time (ISO)', required: true, placeholder: '2026-03-01T10:00:00Z' },
        ]), {
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="save-sched-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Create</button>`,
        });
        await EntityPicker.mountBlogPicker(document.getElementById('sched-create-blog-mount'), { selectName: 'blog_id', required: true });
        document.getElementById('save-sched-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            if (!vals.blog_id || !vals.scheduled_at) { Toast.error('Fill required fields'); return; }
            const res = await API.post('schedules', vals);
            if (res.ok) { Toast.success('Schedule created!'); Modal.hide(); loadSchedules(); }
        });
    };

    window.executeNow = async function () {
        Toast.info('Executing pending schedules...');
        const res = await API.post('schedules/execute-now');
        if (res.ok) { Toast.success('Executed!'); loadSchedules(); }
    };
}

// ===== REDIRECTS =====
if (document.getElementById('redirect-table')) {
    async function loadRedirects() {
        LoadingSpinner.show('redirect-table');
        const res = await API.get('redirects');
        DataTable.render('redirect-table', {
            columns: [
                { key: 'source_path', label: 'Source', render: (v) => `<span class="font-medium text-slate-800">${v || ''}</span>` },
                { key: 'target_path', label: 'Target', render: (v) => `<span class="text-xs text-blue-600">${v || ''}</span>` },
                { key: 'redirect_type', label: 'Type', render: (v) => `<span class="text-xs bg-slate-100 px-2 py-0.5 rounded">${v || '301'}</span>` },
                { key: 'status', label: 'Status', render: (v) => StatusBadge(v || 'active') },
            ],
            data: API.items(res),
            actions: [
                { label: 'Edit', icon: 'solar:pen-2-linear', onClick: (r) => openEditRedirect(r) },
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: async (r) => {
                    ConfirmDialog.show('Delete this redirect?', async () => { await API.del(`redirects/${r.id}`); loadRedirects(); }, { danger: true });
                }},
            ],
            emptyText: 'No redirects.',
        });
    }

    window.openCreateRedirect = function () {
        redirectModal({}, async (vals) => {
            const res = await API.post('redirects', vals);
            if (res.ok) { Toast.success('Redirect created!'); Modal.hide(); loadRedirects(); }
        });
    };

    window.openEditRedirect = function (rd) {
        redirectModal(rd, async (vals) => {
            const res = await API.put(`redirects/${rd.id}`, vals);
            if (res.ok) { Toast.success('Updated!'); Modal.hide(); loadRedirects(); }
        });
    };

    function redirectModal(rd, onSave) {
        Modal.show(rd.id ? 'Edit Redirect' : 'Create Redirect', FormBuilder.html([
            { name: 'source_path', label: 'Source Path', required: true, value: rd.source_path, placeholder: '/old-page' },
            { name: 'target_path', label: 'Target Path', required: true, value: rd.target_path, placeholder: '/new-page' },
            { name: 'redirect_type', label: 'Type', type: 'select', options: ['301', '302', '307'], value: rd.redirect_type },
        ]), {
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="save-rd-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Save</button>`,
        });
        document.getElementById('save-rd-btn').addEventListener('click', () => onSave(FormBuilder.getValues(Modal.getBody())));
    }

    loadRedirects();
}

