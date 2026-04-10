/**
 * SEO Tools page logic
 */
(function () {
    if (!document.getElementById('seo-tabs')) return;

    TabPanel.init('seo-tabs', [
        { id: 'scoreboard', label: 'Scoreboard', content: '<div id="scoreboard-help" class="mb-3"></div><div id="seo-scores-table"></div>', onActivate: loadScoreboard },
        { id: 'audit', label: 'Audit Results', content: `<div id="audit-results"></div>
            <div class="mt-6 border-t border-slate-200 pt-4">
                <p class="text-xs text-slate-600 mb-2">Scan published posts for in-body links like <code class="text-slate-700">/pricing</code> that are not served by the public blog host.</p>
                <button type="button" id="audit-hosted-routes-btn" class="px-4 py-2 text-sm font-medium bg-amber-50 text-amber-900 border border-amber-200 rounded-lg hover:bg-amber-100">Scan all published (dead routes)</button>
                <div id="hosted-bulk-audit" class="mt-3 text-xs"></div>
            </div>`, onActivate: bindHostedBulkAudit },
        { id: 'meta-gen', label: 'Meta Generator', content: metaGenPanel(), onActivate: bindMetaGen },
        { id: 'headline', label: 'Headlines', content: headlinePanel(), onActivate: bindHeadline },
        { id: 'cannibal', label: 'Cannibalization', content: `<button id="run-cannibal" class="px-4 py-2 text-sm font-medium bg-amber-50 text-amber-700 border border-amber-200 rounded-lg hover:bg-amber-100 mb-4">Check Cannibalization</button><div id="cannibal-result"></div>`, onActivate: bindCannibal },
        { id: 'content-gap', label: 'Content Gap', content: contentGapPanel(), onActivate: bindContentGap },
        { id: 'topical', label: 'Topical Map', content: topicalPanel(), onActivate: bindTopical },
        { id: 'competitor', label: 'Competitor', content: competitorPanel(), onActivate: bindCompetitor },
    ]);

    function escSeo(s) {
        return (s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function editorHref(blogId, action) {
        const base = `/admin/blogs/${blogId}/edit`;
        if (!action || action === 'editor') return base;
        const m = /^editor:([\w-]+)$/.exec(action);
        if (m) return `${base}#${m[1]}`;
        return base;
    }

    function stepEditorHref(action, blogId) {
        if (action === 'add_schema') return editorHref(blogId, 'editor:schema');
        if (action === 'add_faqs') return editorHref(blogId, 'editor:faqs');
        if (action === 'optimize') return editorHref(blogId, 'editor:score');
        return editorHref(blogId, action);
    }

    function seoToolsBreakdownLabel(key) {
        const map = {
            title: 'Title',
            meta_description: 'Meta description',
            content_length: 'Content length',
            keyword_density: 'Keyword density',
            headings: 'Headings',
            internal_links: 'Internal links',
            schema_markup: 'Schema',
            images: 'Images',
            faq: 'FAQs',
            url_slug: 'URL / slug',
            local_seo: 'Local SEO',
        };
        return map[key] || String(key || '').replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
    }

    function openSeoBreakdownModal(row) {
        const bid = row.blog_id;
        const bd = row.breakdown && typeof row.breakdown === 'object' ? row.breakdown : {};
        const imps = Array.isArray(row.improvements) ? row.improvements : [];
        const score = Number(row.seo_score) || 0;
        const maxS = row.max_score != null && row.max_score !== '' ? Number(row.max_score) : 100;
        const grade = row.grade ? `<span class="ml-2 text-slate-500 font-normal">Grade ${escSeo(String(row.grade))}</span>` : '';

        const rowsHtml = Object.keys(bd).length
            ? Object.entries(bd).map(([key, v]) => {
                if (!v || typeof v !== 'object') return '';
                const got = Number(v.score) || 0;
                const max = Number(v.max) || 0;
                const pct = max > 0 ? Math.min(100, Math.round((got / max) * 100)) : 0;
                const lost = max - got;
                const bar = max > 0 ? `<div class="h-1.5 bg-slate-100 rounded-full overflow-hidden mt-1"><div class="h-full rounded-full ${lost > 0 ? 'bg-amber-500' : 'bg-emerald-500'}" style="width:${pct}%"></div></div>` : '';
                const extra = [];
                if (v.word_count != null) extra.push(`${v.word_count} words`);
                if (v.density != null) extra.push(`${Number(v.density).toFixed(2)}% kw`);
                const extraStr = extra.length ? `<span class="text-slate-400 font-normal text-[10px]"> · ${extra.join(' · ')}</span>` : '';
                return `<div class="text-xs border-b border-slate-100 pb-2 mb-2 last:border-0 last:mb-0 last:pb-0">
                    <div class="flex justify-between gap-2"><span class="text-slate-700">${escSeo(seoToolsBreakdownLabel(key))}${extraStr}</span><span class="text-slate-900 font-semibold tabular-nums">${got}<span class="text-slate-400 font-normal">/${max}</span>${lost > 0 ? ` <span class="text-amber-700 font-normal text-[10px]">(−${lost})</span>` : ''}</span></div>
                    ${bar}
                </div>`;
            }).join('')
            : '<p class="text-xs text-slate-500">No breakdown available.</p>';

        const stepsHtml = imps.length
            ? `<ol class="list-decimal list-inside space-y-2 mt-1">${imps.map((it) => {
                const url = stepEditorHref(it.action, bid);
                let linkLabel = 'Open in editor';
                if (it.action === 'add_schema') linkLabel = 'Open Schema tab';
                else if (it.action === 'add_faqs') linkLabel = 'Open FAQs tab';
                else if (it.action && it.action.startsWith('editor:')) linkLabel = `Open ${it.action.split(':')[1]} tab`;
                return `<li class="text-sm text-slate-700 pl-1 marker:font-semibold"><span>${escSeo(it.hint)}</span>
                    <div class="mt-1 ml-4"><a href="${url}" class="text-xs font-medium text-brand-600 hover:text-brand-700">${escSeo(linkLabel)} →</a></div></li>`;
            }).join('')}</ol>`
            : '<p class="text-xs text-slate-500">No open gaps in the checklist — score is at the maximum for these rules.</p>';

        const body = `
            <div class="space-y-4">
                <p class="text-xs text-slate-600 leading-relaxed">The number is the <strong>sum of category points</strong> (cap <strong>${Number.isFinite(maxS) ? maxS : 100}</strong>). Bars show share of each category; amber means points left on the table.</p>
                <div class="flex items-baseline justify-between rounded-lg bg-slate-50 border border-slate-100 px-4 py-3">
                    <div class="text-3xl font-bold text-slate-800">${score}<span class="text-lg text-slate-400 font-normal">/${Number.isFinite(maxS) ? maxS : 100}</span></div>
                    <div class="text-sm text-slate-600">${grade}</div>
                </div>
                <div>
                    <div class="text-[10px] font-semibold text-slate-400 uppercase tracking-wide mb-2">Category breakdown</div>
                    <div class="max-h-52 overflow-y-auto pr-1">${rowsHtml}</div>
                </div>
                <div>
                    <div class="text-[10px] font-semibold text-slate-400 uppercase tracking-wide mb-2">Prioritized next steps</div>
                    ${stepsHtml}
                </div>
                <div class="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                    <button type="button" id="seo-scoreboard-quick-opt" class="px-3 py-1.5 text-xs font-medium rounded-lg bg-violet-50 text-violet-900 border border-violet-200 hover:bg-violet-100">Run Optimize</button>
                    <button type="button" id="seo-scoreboard-quick-faq" class="px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-50 text-slate-800 border border-slate-200 hover:bg-slate-100">Add FAQs</button>
                    <button type="button" id="seo-scoreboard-quick-schema" class="px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-50 text-slate-800 border border-slate-200 hover:bg-slate-100">Add Schema</button>
                </div>
            </div>`;

        Modal.show(`Analysis: ${escSeo(row.title || 'Post')}`, body, { width: 'max-w-2xl' });

        const refresh = () => { Modal.hide(); loadScoreboard(); };
        document.getElementById('seo-scoreboard-quick-opt')?.addEventListener('click', async () => {
            Toast.info('Optimizing...');
            await API.post(`blogs/${bid}/optimize`);
            Toast.success('Optimized!');
            refresh();
        });
        document.getElementById('seo-scoreboard-quick-faq')?.addEventListener('click', async () => {
            await API.post(`blogs/${bid}/add-faqs`);
            Toast.success('FAQs added!');
            refresh();
        });
        document.getElementById('seo-scoreboard-quick-schema')?.addEventListener('click', async () => {
            await API.post(`blogs/${bid}/add-schema`);
            Toast.success('Schema added!');
            refresh();
        });
    }

    async function loadScoreboard() {
        const helpEl = document.getElementById('scoreboard-help');
        if (helpEl && !helpEl.dataset.filled) {
            helpEl.dataset.filled = '1';
            helpEl.innerHTML = `<div class="rounded-lg border border-slate-200 bg-slate-50/90 px-4 py-3 text-xs text-slate-600 leading-relaxed">
                <strong class="text-slate-800">How scoring works:</strong> Each post earns up to <strong>100</strong> points from weighted checks (title, meta, length, keyword density, headings, internal links, schema, images, FAQs, slug, local signals). Use <strong>Analyze</strong> on a row to see the exact breakdown, points left on the table, and suggested fixes.</div>`;
        }
        LoadingSpinner.show('seo-scores-table');
        const res = await API.get('seo/scores');
        const blogs = Array.isArray(res.data) ? res.data : API.items(res);
        DataTable.render('seo-scores-table', {
            columns: [
                { key: 'title', label: 'Blog', render: (v) => `<span class="font-medium text-slate-800">${escSeo(v || 'Untitled')}</span>` },
                { key: 'improvements', label: 'Top gap', width: '32%', render: (v) => {
                    const top = Array.isArray(v) && v[0];
                    if (!top || !top.hint) return '<span class="text-xs text-slate-400">—</span>';
                    const full = top.hint;
                    const short = full.length > 110 ? `${full.slice(0, 110)}…` : full;
                    return `<span class="text-xs text-slate-600 line-clamp-2" title="${escSeo(full)}">${escSeo(short)}</span>`;
                } },
                { key: 'seo_score', label: 'Score', render: (v) => SeoScoreBar(v) },
                { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
            ],
            data: blogs,
            onRowClick: (r) => { window.location = `/admin/blogs/${r.blog_id}/edit`; },
            actions: [
                { label: 'Analyze', icon: 'solar:chart-2-linear', onClick: (r) => { openSeoBreakdownModal(r); } },
                { label: 'Optimize', icon: 'solar:magic-stick-3-linear', onClick: async (r) => { Toast.info('Optimizing...'); await API.post(`blogs/${r.blog_id}/optimize`); Toast.success('Optimized!'); loadScoreboard(); } },
                { label: 'Add FAQs', icon: 'solar:chat-square-linear', onClick: async (r) => { await API.post(`blogs/${r.blog_id}/add-faqs`); Toast.success('FAQs added!'); loadScoreboard(); } },
                { label: 'Add Schema', icon: 'solar:code-square-linear', onClick: async (r) => { await API.post(`blogs/${r.blog_id}/add-schema`); Toast.success('Schema added!'); loadScoreboard(); } },
            ],
            emptyText: 'No blogs to score.',
        });
    }

    function bindHostedBulkAudit() {
        const btn = document.getElementById('audit-hosted-routes-btn');
        if (!btn || btn.dataset.bound) return;
        btn.dataset.bound = '1';
        btn.addEventListener('click', async () => {
            const el = document.getElementById('hosted-bulk-audit');
            if (!el) return;
            el.innerHTML = '<span class="text-slate-500">Scanning published blogs…</span>';
            Toast.info('Scanning published HTML for dead on-site routes…');
            const res = await API.post('seo/audit-hosted-links', {});
            if (!res.ok) {
                el.innerHTML = '';
                Toast.error(res.data?.error || 'Scan failed');
                return;
            }
            const rows = res.data?.blogs_with_dead_routes || [];
            if (!rows.length) {
                el.innerHTML = `<span class="text-emerald-700">No issues — scanned ${res.data?.scanned ?? 0} post(s).</span>`;
                Toast.success('No dead public routes found in published HTML.');
                return;
            }
            el.innerHTML = `<div class="text-rose-800 font-medium mb-2">${rows.length} post(s) with broken same-site links</div>
                <ul class="space-y-2 max-h-64 overflow-y-auto">${rows.map((row) => `
                    <li class="border border-rose-100 rounded-lg p-2 bg-rose-50/50">
                        <a href="/admin/blogs/${row.blog_id}/edit" class="text-sm font-medium text-brand-700 hover:underline">${(row.title || 'Untitled').replace(/</g, '')}</a>
                        <ul class="mt-1 text-[11px] text-slate-700">${(row.broken_links || []).map((b) => `<li><code>${(b.path || '').replace(/</g, '')}</code> — ${(b.reason || '').replace(/</g, '')}</li>`).join('')}</ul>
                    </li>`).join('')}</ul>`;
            Toast.info(`Found ${rows.length} post(s) with links that would 404.`);
        });
    }

    window.auditAll = async function () {
        Toast.info('Running SEO audit on all blogs...');
        const res = await API.post('seo/audit-all');
        document.getElementById('audit-results').innerHTML = `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
        // Switch to audit tab
        document.querySelector('[data-tab="audit"]')?.click();
    };

    function metaGenPanel() {
        return `<div class="space-y-4">${FormBuilder.html([
            { name: 'keyword', label: 'Keyword', required: true, placeholder: 'e.g. best plumber dubai' },
            { name: 'title', label: 'Blog Title', placeholder: 'Optional blog title' },
            { name: 'location', label: 'Location', placeholder: 'e.g. Dubai Marina' },
            { name: 'brand', label: 'Brand Name', placeholder: 'e.g. Best Plumbers' },
            { name: 'custom_prompt', label: 'Custom Instructions for AI', type: 'textarea', rows: 2, placeholder: 'e.g. Make it more click-worthy, include pricing, emphasize 24/7 service...' },
        ])}<button id="gen-meta-tool" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm flex items-center gap-2"><iconify-icon icon="solar:magic-stick-3-linear" width="16"></iconify-icon>Generate Meta</button><div id="meta-gen-result" class="mt-4"></div></div>`;
    }
    let metaGenBound = false;
    function bindMetaGen() {
        if (metaGenBound) return;
        metaGenBound = true;
        document.getElementById('gen-meta-tool')?.addEventListener('click', async () => {
            const vals = FormBuilder.getValues(document.querySelector('[data-tab-panel="meta-gen"]'));
            if (!vals.keyword) { Toast.error('Keyword required'); return; }
            LoadingSpinner.show('meta-gen-result', 'Generating...');
            const res = await API.post('seo/meta-generate', vals);
            if (res.ok && res.data) {
                const d = res.data;
                const esc = (s) => (s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
                document.getElementById('meta-gen-result').innerHTML = `
                    <div class="space-y-3">
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">Meta Title</label>
                            <input type="text" id="seo-preview-meta-title" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" value="${esc(d.meta_title || '')}">
                            <div class="text-[10px] text-slate-400 mt-0.5">${(d.meta_title || '').length}/60 chars</div>
                        </div>
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">Meta Description</label>
                            <textarea id="seo-preview-meta-desc" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" rows="3">${esc(d.meta_description || '')}</textarea>
                            <div class="text-[10px] text-slate-400 mt-0.5">${(d.meta_description || '').length}/160 chars</div>
                        </div>
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">OG Title</label>
                            <input type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-slate-50" value="${esc(d.og_title || '')}" readonly>
                        </div>
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">OG Description</label>
                            <input type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-slate-50" value="${esc(d.og_description || '')}" readonly>
                        </div>
                        ${d.title_variants && d.title_variants.length ? `
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">Title Variants (click to copy)</label>
                            <div class="space-y-1 mt-1">${d.title_variants.map(v => `<div class="text-xs text-blue-600 hover:text-blue-800 cursor-pointer hover:bg-blue-50 px-2 py-1 rounded" onclick="navigator.clipboard.writeText('${esc(v)}');Toast.success('Copied!')">${esc(v)}</div>`).join('')}</div>
                        </div>` : ''}
                        <button onclick="navigator.clipboard.writeText(JSON.stringify({meta_title:document.getElementById('seo-preview-meta-title').value,meta_description:document.getElementById('seo-preview-meta-desc').value},null,2));Toast.success('Copied to clipboard!')" class="px-4 py-2 text-sm font-medium border border-slate-200 rounded-lg hover:bg-slate-50 flex items-center gap-2"><iconify-icon icon="solar:copy-linear" width="16"></iconify-icon>Copy to Clipboard</button>
                    </div>`;
            } else {
                document.getElementById('meta-gen-result').innerHTML = `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
            }
        });
    }

    function headlinePanel() {
        return `<div class="space-y-4">${FormBuilder.html([
            { name: 'keyword', label: 'Keyword', required: true, placeholder: 'e.g. plumbing services dubai' },
            { name: 'location', label: 'Location', placeholder: 'e.g. Dubai' },
            { name: 'custom_prompt', label: 'Custom Instructions for AI', type: 'textarea', rows: 2, placeholder: 'e.g. Focus on listicle style, include year, make them urgent...' },
        ])}<button id="gen-headlines" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm flex items-center gap-2"><iconify-icon icon="solar:magic-stick-3-linear" width="16"></iconify-icon>Generate Headlines</button><div id="headline-result" class="mt-4"></div></div>`;
    }
    let headlineBound = false;
    function bindHeadline() {
        if (headlineBound) return;
        headlineBound = true;
        document.getElementById('gen-headlines')?.addEventListener('click', async () => {
            const vals = FormBuilder.getValues(document.querySelector('[data-tab-panel="headline"]'));
            if (!vals.keyword) { Toast.error('Keyword required'); return; }
            LoadingSpinner.show('headline-result', 'Generating...');
            const res = await API.post('seo/headlines', vals);
            const headlines = Array.isArray(res.data) ? res.data : [];
            if (headlines.length) {
                const esc = (s) => (s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
                document.getElementById('headline-result').innerHTML = `
                    <div class="space-y-2">${headlines.map((h, i) => `
                        <div class="flex items-center justify-between bg-white border border-slate-200 rounded-lg px-3 py-2 hover:border-brand-300 group">
                            <div class="flex-1">
                                <div class="text-sm text-slate-800 font-medium">${esc(h.headline || h)}</div>
                                <div class="text-[10px] text-slate-400 mt-0.5">${h.type || ''} · ${h.char_count || (h.headline || '').length} chars</div>
                            </div>
                            <button class="p-1.5 text-slate-300 hover:text-brand-600 opacity-0 group-hover:opacity-100 transition-opacity" onclick="navigator.clipboard.writeText('${esc(h.headline || h)}');Toast.success('Copied!')" title="Copy">
                                <iconify-icon icon="solar:copy-linear" width="16"></iconify-icon>
                            </button>
                        </div>`).join('')}
                    </div>`;
            } else {
                document.getElementById('headline-result').innerHTML = `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
            }
        });
    }

    let cannibalBound = false;
    function bindCannibal() {
        if (cannibalBound) return;
        cannibalBound = true;
        document.getElementById('run-cannibal')?.addEventListener('click', async () => {
            LoadingSpinner.show('cannibal-result', 'Checking...');
            const res = await API.post('seo/cannibalization-check');
            document.getElementById('cannibal-result').innerHTML = `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
        });
    }

    function contentGapPanel() {
        return `<div class="space-y-4">${FormBuilder.html([
            { name: 'brand_id', label: 'Brand ID', placeholder: 'Your brand ID' },
            { name: 'competitor_url', label: 'Competitor URL', placeholder: 'https://competitor.com' },
        ])}<button id="run-content-gap" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Analyze Gap</button><div id="gap-result" class="mt-4"></div></div>`;
    }
    let gapBound = false;
    function bindContentGap() {
        if (gapBound) return;
        gapBound = true;
        document.getElementById('run-content-gap')?.addEventListener('click', async () => {
            const vals = FormBuilder.getValues(document.querySelector('[data-tab-panel="content-gap"]'));
            LoadingSpinner.show('gap-result', 'Analyzing...');
            const res = await API.post('seo/content-gap', vals);
            document.getElementById('gap-result').innerHTML = `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
        });
    }

    function topicalPanel() {
        return `<div class="space-y-4">${FormBuilder.html([
            { name: 'brand_id', label: 'Brand ID', placeholder: 'Your brand ID' },
            { name: 'topic', label: 'Main Topic', placeholder: 'e.g. plumbing' },
            { name: 'location', label: 'Location (optional)', placeholder: 'e.g. Dubai' },
        ])}<button id="run-topical" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Generate Map</button><div id="topical-result" class="mt-4 max-h-[min(85vh,1400px)] overflow-y-auto overscroll-contain pr-1"></div></div>`;
    }
    let topicalBound = false;
    function bindTopical() {
        if (topicalBound) return;
        topicalBound = true;
        document.getElementById('run-topical')?.addEventListener('click', async () => {
            const vals = FormBuilder.getValues(document.querySelector('[data-tab-panel="topical"]'));
            const el = document.getElementById('topical-result');
            LoadingSpinner.show('topical-result', 'Generating...');
            const res = await API.post('seo/topical-map', vals, { silent: true });
            const meta = {
                topic: (vals.topic || '').trim(),
                location: (vals.location || '').trim() || undefined,
            };
            if (typeof TopicalMapViz !== 'undefined') {
                const payload = res.ok ? res.data : { error: res.data?.error || res.error || 'Topical map failed' };
                el.innerHTML = TopicalMapViz.render(payload, meta);
                if (!res.ok) Toast.error(res.data?.error || res.error || 'Topical map failed');
            } else {
                el.innerHTML = `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
            }
        });
    }

    function competitorPanel() {
        return `<div class="space-y-4">${FormBuilder.html([
            { name: 'url', label: 'Competitor URL', required: true, placeholder: 'https://competitor.com/page' },
            { name: 'keyword', label: 'Target Keyword', placeholder: 'plumber dubai' },
        ])}<button id="run-comp-analysis" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Analyze</button><div id="comp-result" class="mt-4"></div></div>`;
    }
    let compBound = false;
    function bindCompetitor() {
        if (compBound) return;
        compBound = true;
        document.getElementById('run-comp-analysis')?.addEventListener('click', async () => {
            const vals = FormBuilder.getValues(document.querySelector('[data-tab-panel="competitor"]'));
            if (!vals.url) { Toast.error('URL required'); return; }
            LoadingSpinner.show('comp-result', 'Analyzing...');
            const res = await API.post('seo/competitor-analysis', vals);
            document.getElementById('comp-result').innerHTML = `<pre class="text-xs bg-slate-50 p-4 rounded-lg overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
        });
    }
})();

