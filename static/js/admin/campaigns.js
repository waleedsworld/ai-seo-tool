/**
 * Campaigns page logic – list + detail
 */

// ===== CAMPAIGN LIST =====
if (document.getElementById('camp-table')) {
    function escAttrTpl(s) {
        return String(s ?? '')
            .replace(/&/g, '&amp;')
            .replace(/"/g, '&quot;')
            .replace(/</g, '&lt;');
    }

    function templatePickerHtmlCampaign(templates) {
        let opts = '<option value="">— No template —</option>';
        (templates || []).forEach((t) => {
            const lab = t.name || t.slug || t.id;
            opts += `<option value="${escAttrTpl(t.id)}">${escAttrTpl(lab)}</option>`;
        });
        return `<div class="rounded-lg border border-slate-100 bg-slate-50/60 p-3 space-y-2">
            <div class="flex flex-wrap items-center justify-between gap-2">
                <label class="text-xs font-medium text-slate-700">Template</label>
                <button type="button" data-tpl-new class="text-xs font-medium text-brand-600 hover:text-brand-800 px-2.5 py-1 rounded-lg border border-brand-100 bg-white">Create new template</button>
            </div>
            <p class="text-[10px] text-slate-500 leading-snug">All blogs in this campaign use the selected template (outline + instructions + defaults) when generating.</p>
            <select name="template_id" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white">${opts}</select>
        </div>`;
    }

    async function loadCampaigns() {
        LoadingSpinner.show('camp-table');
        const res = await API.get('campaigns');
        DataTable.render('camp-table', {
            columns: [
                { key: 'name', label: 'Campaign', render: (v) => `<span class="font-medium text-slate-800">${v}</span>` },
                { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
                { key: 'total_blogs', label: 'Blogs' },
                { key: 'created_at', label: 'Created', render: (v) => `<span class="text-xs text-slate-400">${v ? new Date(v).toLocaleDateString() : '--'}</span>` },
            ],
            data: API.items(res),
            onRowClick: (r) => { window.location = `/admin/campaigns/${r.id}`; },
            actions: [
                { label: 'Execute', icon: 'solar:play-linear', onClick: async (r) => { const res = await API.post(`campaigns/${r.id}/execute`, {}); if (res.ok) { Toast.success('Campaign executing!'); loadCampaigns(); } } },
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: (r) => { ConfirmDialog.show(`Delete campaign "${r.name}"?`, async () => { await API.del(`campaigns/${r.id}`); loadCampaigns(); }, { danger: true }); } },
            ],
            emptyText: 'No campaigns yet.',
        });
    }

    window.openCreateCampaign = async function () {
        const [bRes, tplRes, locRes] = await Promise.all([
            API.get('brands', null, { silent: true }),
            API.get('templates', null, { silent: true }),
            API.get('locations', { per_page: 500 }, { silent: true }),
        ]);
        const brands = API.items(bRes);
        const templates = API.items(tplRes);
        const locs = API.items(locRes);
        const brandOpts = [{ value: '', label: '— Select brand —' }].concat(
            brands.map((b) => ({ value: b.id, label: b.name || b.slug || b.id })),
        );
        const locSize = Math.min(10, Math.max(4, locs.length || 1));
        const locOpts = locs.map((l) => `<option value="${escAttrTpl(l.id)}">${escAttrTpl(l.name || l.emirate || 'Location')}</option>`).join('');
        const locationBlock = `
            <div class="space-y-1">
                <label class="block text-xs font-medium text-slate-700 mb-1.5">Locations <span class="text-slate-400 font-normal">(optional)</span></label>
                <p class="text-[10px] text-slate-500">Hold Ctrl/Cmd (Windows/Mac) to select multiple.</p>
                <select multiple name="location_ids" size="${locSize}" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white">${locOpts}</select>
            </div>`;
        const fields = [
            { name: 'name', label: 'Campaign Name', required: true, placeholder: 'e.g. Dubai Plumbing Content Push' },
            { name: 'brand_id', label: 'Brand', type: 'select', options: brandOpts, required: true },
            { name: 'target_keywords', label: 'Keywords (one per line)', type: 'textarea', rows: 5, required: true },
            { name: 'tone', label: 'Tone', type: 'select', options: ['professional', 'casual', 'friendly', 'authoritative'] },
            { name: 'auto_publish', type: 'checkbox', label: 'Auto-publish', placeholder: 'Publish each blog as soon as it is generated (leave off to save drafts for review and use Publish selected on the campaign page)' },
        ];
        Modal.show('Create Campaign', FormBuilder.html(fields) + locationBlock + templatePickerHtmlCampaign(templates), {
            width: 'max-w-xl',
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="save-camp-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Create</button>`,
        });
        const body = Modal.getBody();
        body.querySelector('[data-tpl-new]')?.addEventListener('click', () => {
            window.location.href = '/admin/templates';
        });
        const tplSel = body.querySelector('select[name="template_id"]');
        if (tplSel && templates.length) {
            tplSel.addEventListener('change', () => {
                const t = templates.find((x) => x.id === tplSel.value);
                if (!t || !tplSel.value) return;
                const toneEl = body.querySelector('[name="tone"]');
                if (toneEl && (t.default_tone || '').trim()) toneEl.value = t.default_tone.trim();
            });
        }
        document.getElementById('save-camp-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            if (!vals.name || !vals.target_keywords || !vals.brand_id) { Toast.error('Name, brand ID, and keywords required'); return; }
            vals.target_keywords = vals.target_keywords.split('\n').map(k => k.trim()).filter(Boolean);
            const rawLocs = vals.location_ids;
            if (Array.isArray(rawLocs)) {
                vals.location_ids = rawLocs.filter(Boolean);
            } else if (typeof rawLocs === 'string' && rawLocs.trim()) {
                vals.location_ids = rawLocs.split('\n').map((l) => l.trim()).filter(Boolean);
            } else {
                delete vals.location_ids;
            }
            vals.auto_publish = !!vals.auto_publish;
            if (!vals.template_id) delete vals.template_id;
            const res = await API.post('campaigns', vals);
            if (res.ok) { Toast.success('Campaign created!'); Modal.hide(); loadCampaigns(); }
        });
    };

    loadCampaigns();
}

// ===== CAMPAIGN DETAIL =====
if (typeof CAMPAIGN_ID !== 'undefined') {
    let pollTimer = null;

    function renderCampaignKpis(camp, blogs) {
        const total = camp.total ?? camp.total_blogs ?? blogs.length ?? 0;
        const completed = camp.completed ?? 0;
        const failed = camp.failed ?? 0;
        const pending = camp.remaining ?? camp.pending ?? Math.max(0, total - completed - failed);

        document.getElementById('camp-kpi').innerHTML = [
            KpiCard('Total Blogs', total, 'solar:document-add-linear', 'bg-indigo-50 text-indigo-600'),
            KpiCard('Completed', completed, 'solar:check-circle-linear', 'bg-emerald-50 text-emerald-600'),
            KpiCard('Pending', pending, 'solar:clock-circle-linear', 'bg-amber-50 text-amber-600'),
            KpiCard('Failed', failed, 'solar:danger-triangle-linear', 'bg-rose-50 text-rose-600'),
        ].join('');
    }

    async function refreshCampaignDetail(silent) {
        const [campRes, blogsRes] = await Promise.all([
            API.get(`campaigns/${CAMPAIGN_ID}`, null, { silent: !!silent }),
            API.get(`campaigns/${CAMPAIGN_ID}/blogs`, null, { silent: true }),
        ]);
        const camp = campRes.data || {};
        const blogs = API.items(blogsRes);

        document.getElementById('camp-name').textContent = camp.name || 'Campaign';
        const ap = camp.auto_publish ? 'Auto-publish: on' : 'Auto-publish: off (drafts)';
        document.getElementById('camp-sub').textContent = `Status: ${camp.status || 'Unknown'} · ${ap}`;

        const errBanner = document.getElementById('camp-error-banner');
        const errText = document.getElementById('camp-error-text');
        const errAt = document.getElementById('camp-error-at');
        if (errBanner && errText && errAt) {
            const le = (camp.last_error || '').trim();
            if (le) {
                errBanner.classList.remove('hidden');
                errText.textContent = le;
                errAt.textContent = camp.last_error_at
                    ? `Recorded ${new Date(camp.last_error_at).toLocaleString()}`
                    : '';
            } else {
                errBanner.classList.add('hidden');
                errText.textContent = '';
                errAt.textContent = '';
            }
        }

        renderCampaignKpis(camp, blogs);

        DataTable.render('camp-blogs', {
            columns: [
                {
                    key: '_pick',
                    label: '',
                    width: '44px',
                    render: (_, row) => {
                        const st = String(row.status || '').toLowerCase();
                        if (st === 'published') return '<span class="text-slate-300 text-xs">—</span>';
                        return `<input type="checkbox" class="camp-blog-cb accent-brand-600 w-4 h-4" data-blog-id="${row.id}" title="Select to publish">`;
                    },
                },
                { key: 'title', label: 'Title', render: (v) => `<span class="font-medium text-slate-800">${v || 'Untitled'}</span>` },
                { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
                { key: 'seo_score', label: 'SEO', render: (v) => SeoScoreBar(v) },
            ],
            data: blogs,
            onRowClick: (r) => { window.location = `/admin/blogs/${r.id}/edit`; },
            emptyText: 'No blogs generated yet. Execute the campaign, then wait — each post runs the full AI pipeline.',
        });
        return camp;
    }

    function startPollingIfRunning(camp) {
        if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
        }
        if (!camp || String(camp.status || '').toLowerCase() !== 'running') return;

        let ticks = 0;
        pollTimer = setInterval(async () => {
            ticks += 1;
            if (ticks > 120) {
                clearInterval(pollTimer);
                pollTimer = null;
                return;
            }
            const c = await refreshCampaignDetail(true);
            if (!c || String(c.status || '').toLowerCase() !== 'running') {
                clearInterval(pollTimer);
                pollTimer = null;
            }
        }, 8000);
    }

    (async function initCampaignDetail() {
        const camp = await refreshCampaignDetail(false);
        startPollingIfRunning(camp);

        document.getElementById('exec-camp-btn')?.addEventListener('click', async () => {
            Toast.info('Executing campaign…');
            const res = await API.post(`campaigns/${CAMPAIGN_ID}/execute`, {});
            if (res.ok) {
                Toast.success('Campaign started! AI is generating blogs in the background.');
                const c = await refreshCampaignDetail(false);
                startPollingIfRunning(c);
            } else if (res.status === 409) {
                Toast.error(res.data?.error || 'Campaign cannot be started (already running or blocked).');
            }
        });

        document.getElementById('publish-selected-btn')?.addEventListener('click', async () => {
            const wrap = document.getElementById('camp-blogs');
            const ids = wrap
                ? [...wrap.querySelectorAll('.camp-blog-cb:checked')].map((cb) => cb.dataset.blogId).filter(Boolean)
                : [];
            if (!ids.length) {
                Toast.info('Select one or more draft posts in the table, then click Publish selected.');
                return;
            }
            Toast.info('Publishing selected posts…');
            const res = await API.post(`campaigns/${CAMPAIGN_ID}/publish-blogs`, { blog_ids: ids });
            if (res.ok) {
                const p = res.data?.published?.length ?? 0;
                const s = res.data?.skipped?.length ?? 0;
                const errs = res.data?.errors || [];
                const e = errs.length;
                const dead = errs.filter((x) => x.error === 'dead_public_links');
                let msg = `Published ${p}.`;
                if (s) msg += ` Skipped ${s} (already published).`;
                if (e) msg += ` ${e} failed.`;
                if (dead.length) {
                    msg += ' Some drafts link to URLs that are not served on the live blog host (e.g. /pricing). Open each post in the editor → Links tab → “Check public routes”, fix CTAs, then publish from the editor (or use Publish anyway there).';
                    Toast.info(msg);
                } else {
                    Toast.success(msg);
                }
                await refreshCampaignDetail(false);
            } else {
                Toast.error(res.data?.error || 'Publish request failed.');
            }
        });
    })();
}

