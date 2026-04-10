/**
 * Blogs list page logic
 */
(function () {
    if (!document.getElementById('blogs-table')) return;

    let brands = [];

    function escAttr(s) {
        return String(s ?? '')
            .replace(/&/g, '&amp;')
            .replace(/"/g, '&quot;')
            .replace(/</g, '&lt;');
    }

    /** HTML block: template select + "Create new template" (expects Modal.getBody() as container). */
    function templatePickerHtml(templates) {
        let opts = '<option value="">— No template —</option>';
        (templates || []).forEach((t) => {
            const lab = t.name || t.slug || t.id;
            opts += `<option value="${escAttr(t.id)}">${escAttr(lab)}</option>`;
        });
        return `<div class="rounded-lg border border-slate-100 bg-slate-50/60 p-3 space-y-2">
            <div class="flex flex-wrap items-center justify-between gap-2">
                <label class="text-xs font-medium text-slate-700">Template</label>
                <button type="button" data-tpl-new class="text-xs font-medium text-brand-600 hover:text-brand-800 px-2.5 py-1 rounded-lg border border-brand-100 bg-white">Create new template</button>
            </div>
            <p class="text-[10px] text-slate-500 leading-snug">When selected, outline structure, default tone/length/language, and template instructions are applied to AI generation.</p>
            <select name="template_id" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white">${opts}</select>
        </div>`;
    }

    function bindTemplatePickerInteractions(container, templates, fieldNames) {
        container.querySelector('[data-tpl-new]')?.addEventListener('click', () => {
            window.location.href = '/admin/templates';
        });
        const names = fieldNames || { tone: 'tone', language: 'language', word_count: 'word_count' };
        const sel = container.querySelector('select[name="template_id"]');
        if (!sel || !templates || !templates.length) return;
        sel.addEventListener('change', () => {
            const t = templates.find((x) => x.id === sel.value);
            if (!t || !sel.value) return;
            const toneEl = names.tone ? container.querySelector(`[name="${names.tone}"]`) : null;
            if (toneEl && (t.default_tone || '').trim()) toneEl.value = t.default_tone.trim();
            const langEl = names.language ? container.querySelector(`[name="${names.language}"]`) : null;
            if (langEl && (t.default_language || '').trim()) langEl.value = t.default_language.trim();
            const wcEl = names.word_count ? container.querySelector(`[name="${names.word_count}"]`) : null;
            if (wcEl && t.default_length != null && String(t.default_length).trim()) {
                const n = parseInt(String(t.default_length).trim(), 10);
                wcEl.value = Number.isFinite(n) ? String(n) : String(t.default_length).trim();
            }
        });
    }

    async function init() {
        const bRes = await API.get('brands', null, { silent: true });
        brands = API.items(bRes);
        const sel = document.getElementById('filter-brand');
        if (sel) brands.forEach(b => { const o = document.createElement('option'); o.value = b.id; o.textContent = b.name; sel.appendChild(o); });
        loadBlogs();
    }

    async function loadBlogs() {
        LoadingSpinner.show('blogs-table');
        const params = {};
        const search = document.getElementById('blog-search')?.value;
        const status = document.getElementById('filter-status')?.value;
        const brandId = document.getElementById('filter-brand')?.value;
        if (search) params.search = search;
        if (status) params.status = status;
        if (brandId) params.brand_id = brandId;
        const res = await API.get('blogs', params, { silent: true });
        renderBlogs(API.items(res));
    }

    function renderBlogs(blogs) {
        DataTable.render('blogs-table', {
            columns: [
                { key: 'title', label: 'Title', render: (v) => `<span class="font-medium text-slate-800">${v || 'Untitled'}</span>` },
                { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
                { key: 'brand_id', label: 'Brand', render: (v) => v ? `<span class="text-xs text-slate-500">${v.substring(0, 8)}…</span>` : '' },
                { key: 'target_keyword', label: 'Keyword', render: (v) => v ? `<span class="text-xs bg-slate-100 px-2 py-0.5 rounded">${v}</span>` : '' },
                { key: 'seo_score', label: 'SEO', render: (v) => SeoScoreBar(v) },
                { key: 'updated_at', label: 'Updated', render: (v) => `<span class="text-xs text-slate-400">${v ? new Date(v).toLocaleDateString() : '--'}</span>` },
            ],
            data: blogs,
            onRowClick: (row) => { window.location = `/admin/blogs/${row.id}/edit`; },
            actions: [
                { label: 'Edit', icon: 'solar:pen-2-linear', onClick: (r) => window.location = `/admin/blogs/${r.id}/edit` },
                { label: 'Publish', icon: 'solar:check-circle-linear', onClick: (r) => togglePublish(r) },
                { label: 'Duplicate', icon: 'solar:copy-linear', onClick: (r) => duplicateBlog(r) },
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: (r) => deleteBlog(r) },
            ],
            emptyText: 'No blogs yet. Generate your first AI blog!',
        });
    }

    async function togglePublish(blog) {
        const action = blog.status === 'published' ? 'unpublish' : 'publish';
        const res = await API.post(`blogs/${blog.id}/${action}`);
        if (res.ok) { Toast.success(`Blog ${action}ed`); loadBlogs(); }
    }

    async function duplicateBlog(blog) {
        const res = await API.post(`blogs/${blog.id}/duplicate`);
        if (res.ok) { Toast.success('Blog duplicated'); loadBlogs(); }
    }

    async function deleteBlog(blog) {
        ConfirmDialog.show(`Delete blog "${blog.title}"? This cannot be undone.`, async () => {
            const res = await API.del(`blogs/${blog.id}`);
            if (res.ok) { Toast.success('Blog deleted'); loadBlogs(); }
        }, { danger: true, confirmText: 'Delete' });
    }

    // Generate blog modal
    window.openGenerateBlog = async function () {
        const tplRes = await API.get('templates', null, { silent: true });
        const templates = API.items(tplRes);
        const brandOpts = brands.map(b => ({ value: b.id, label: b.name }));
        brandOpts.unshift({ value: '', label: '-- Select Brand --' });
        const fields = [
            { name: 'target_keyword', label: 'Primary Keyword', required: true, placeholder: 'e.g. best plumber in Dubai' },
            { name: 'brand_id', label: 'Brand', type: 'select', options: brandOpts },
            { name: 'location', label: 'Location', placeholder: 'e.g. Dubai Marina' },
            { name: 'tone', label: 'Tone', type: 'select', options: ['professional', 'casual', 'friendly', 'authoritative', 'conversational'] },
            { name: 'language', label: 'Language', type: 'select', options: [{ value: 'en', label: 'English' }, { value: 'ar', label: 'Arabic' }] },
            { name: 'word_count', label: 'Word Count', type: 'number', value: '1500', placeholder: '1500' },
            { name: 'additional_context', label: 'Custom Instructions for AI', type: 'textarea', rows: 3, placeholder: 'e.g. Focus on cost comparisons, mention Marina Walk, use a friendly tone with humor, include a pricing section...' },
            { name: 'auto_publish', label: 'Auto Publish', type: 'checkbox' },
        ];
        const bodyHtml = FormBuilder.html(fields) + templatePickerHtml(templates);
        Modal.show('Generate Blog with AI', bodyHtml, {
            width: 'max-w-xl',
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="gen-blog-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm flex items-center gap-2"><iconify-icon icon="solar:magic-stick-3-linear" width="16"></iconify-icon>Generate</button>`,
        });
        bindTemplatePickerInteractions(Modal.getBody(), templates, { tone: 'tone', language: 'language', word_count: 'word_count' });
        document.getElementById('gen-blog-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            if (!vals.target_keyword) { Toast.error('Primary Keyword is required'); return; }
            if (!vals.template_id) delete vals.template_id;
            document.getElementById('gen-blog-btn').disabled = true;
            document.getElementById('gen-blog-btn').innerHTML = '<iconify-icon icon="solar:refresh-linear" width="16" class="animate-spin"></iconify-icon>Generating...';
            const res = await API.post('blogs/generate', vals);
            if (res.ok) {
                Toast.success('Blog generated!');
                Modal.hide();
                const blog = res.data.blog || res.data;
                window.location = `/admin/blogs/${blog.id}/edit`;
            } else {
                if (res.data?.error) Toast.error(res.data.error);
                document.getElementById('gen-blog-btn').disabled = false;
                document.getElementById('gen-blog-btn').innerHTML = '<iconify-icon icon="solar:magic-stick-3-linear" width="16"></iconify-icon>Generate';
            }
        });
    };

    window.openBulkGenerate = async function () {
        const tplRes = await API.get('templates', null, { silent: true });
        const templates = API.items(tplRes);
        const brandOpts = brands.map(b => ({ value: b.id, label: b.name }));
        brandOpts.unshift({ value: '', label: '-- Select Brand --' });
        const fields = [
            { name: 'brand_id', label: 'Brand', type: 'select', options: brandOpts },
            { name: 'keywords', label: 'Keywords (one per line)', type: 'textarea', required: true, rows: 5, placeholder: 'best plumber dubai\nacrepair sharjah\nelectrician ajman' },
            { name: 'tone', label: 'Tone', type: 'select', options: ['professional', 'casual', 'friendly', 'authoritative'] },
            { name: 'word_count', label: 'Word count (per post)', type: 'number', value: '1500', placeholder: '1500' },
            { name: 'auto_publish', label: 'Auto Publish', type: 'checkbox' },
        ];
        const bodyHtml = FormBuilder.html(fields) + templatePickerHtml(templates);
        Modal.show('Bulk Generate Blogs', bodyHtml, {
            width: 'max-w-xl',
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="bulk-gen-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Generate All</button>`,
        });
        bindTemplatePickerInteractions(Modal.getBody(), templates, { tone: 'tone', language: null, word_count: 'word_count' });
        document.getElementById('bulk-gen-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            const keywords = vals.keywords.split('\n').map(k => k.trim()).filter(Boolean);
            if (!keywords.length) { Toast.error('Enter at least one keyword'); return; }
            if (!vals.template_id) delete vals.template_id;
            document.getElementById('bulk-gen-btn').disabled = true;
            document.getElementById('bulk-gen-btn').textContent = 'Generating...';
            const res = await API.post('blogs/generate-bulk', { ...vals, keywords });
            if (res.ok) { Toast.success(`${keywords.length} blogs generation started!`); Modal.hide(); loadBlogs(); }
        });
    };

    // Bind filter listeners
    ['blog-search', 'filter-status', 'filter-brand'].forEach(id => {
        document.getElementById(id)?.addEventListener('change', loadBlogs);
    });
    document.getElementById('blog-search')?.addEventListener('input', loadBlogs);

    init();
})();
