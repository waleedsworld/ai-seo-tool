/**
 * Brands page logic – list + detail.
 */

// ===== BRANDS LIST =====
var _brandsData = [];
var loadBrands = function(search) {};  // hoisted so modal handlers can call it

if (document.getElementById('brands-table')) {
    loadBrands = async function(search) {
        LoadingSpinner.show('brands-table');
        const res = await API.get('brands', { search });
        _brandsData = API.items(res);
        renderBrandsTable();
    };
    function renderBrandsTable() {
        DataTable.render('brands-table', {
            columns: [
                { key: 'name', label: 'Brand Name', render: (v) => `<span class="font-medium text-slate-800">${v}</span>` },
                { key: 'email', label: 'Email', render: (v) => v ? `<span class="text-xs text-slate-600">${String(v).slice(0, 36)}${String(v).length > 36 ? '…' : ''}</span>` : '—' },
                { key: 'emirate', label: 'Emirate' },
                { key: 'city', label: 'City' },
                { key: 'industry', label: 'Industry' },
            ],
            data: _brandsData,
            onRowClick: (row) => { window.location = `/admin/brands/${row.id}`; },
            actions: [
                { label: 'Edit', icon: 'solar:pen-2-linear', onClick: (row) => openEditBrand(row) },
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: (row) => deleteBrand(row) },
            ],
            emptyText: 'No brands yet. Create your first brand!',
        });
    }
    document.getElementById('brand-search').addEventListener('input', (e) => {
        const q = e.target.value.toLowerCase();
        loadBrands(q);
    });
    loadBrands();
}

function brandFormFields(brand) {
    return [
        { name: 'name', label: 'Brand Name', required: true, value: brand?.name, placeholder: 'e.g. Best Plumbers Dubai' },
        { name: 'industry', label: 'Industry', value: brand?.industry, placeholder: 'e.g. plumbing, real-estate' },
        { name: 'website', label: 'Website', value: brand?.website, placeholder: 'https://example.com' },
        { name: 'phone', label: 'Phone', value: brand?.phone, placeholder: '+971-50-xxx-xxxx' },
        { name: 'email', label: 'Email', value: brand?.email, type: 'email', placeholder: 'contact@example.com' },
        { name: 'address', label: 'Address', value: brand?.address, placeholder: 'Street address' },
        { name: 'city', label: 'City', value: brand?.city, placeholder: 'Dubai' },
        { name: 'emirate', label: 'Emirate', type: 'select', value: brand?.emirate, options: [
            { value: '', label: '-- Select --' }, 'Abu Dhabi', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah', 'Fujairah'
        ]},
        { name: 'nap_name', label: 'NAP Name', value: brand?.nap_name, placeholder: 'Business name for NAP' },
        { name: 'nap_address', label: 'NAP Address', value: brand?.nap_address, placeholder: 'Full address for NAP' },
        { name: 'nap_phone', label: 'NAP Phone', value: brand?.nap_phone, placeholder: '+971-...' },
    ];
}

function openCreateBrand() {
    Modal.show('Create Brand', FormBuilder.html(brandFormFields()), {
        footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                 <button id="save-brand-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Create Brand</button>`,
    });
    document.getElementById('save-brand-btn').addEventListener('click', async () => {
        const vals = FormBuilder.getValues(Modal.getBody());
        if (!vals.name) { Toast.error('Brand name is required'); return; }
        const res = await API.post('brands', vals);
        if (res.ok) { Toast.success('Brand created!'); Modal.hide(); loadBrands(); }
    });
}

function openEditBrand(brand) {
    Modal.show('Edit Brand', FormBuilder.html(brandFormFields(brand)), {
        footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                 <button id="update-brand-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Update</button>`,
    });
    document.getElementById('update-brand-btn').addEventListener('click', async () => {
        const vals = FormBuilder.getValues(Modal.getBody());
        const res = await API.put(`brands/${brand.id}`, vals);
        if (res.ok) { Toast.success('Brand updated!'); Modal.hide(); loadBrands(); }
    });
}

function deleteBrand(brand) {
    ConfirmDialog.show(`Delete brand "${brand.name}"? This cannot be undone.`, async () => {
        const res = await API.del(`brands/${brand.id}`);
        if (res.ok) { Toast.success('Brand deleted'); loadBrands(); }
    }, { danger: true, confirmText: 'Delete' });
}

// ===== BRAND DETAIL =====
if (typeof BRAND_ID !== 'undefined') {
    (async function () {
        const [brandRes, statsRes] = await Promise.all([
            API.get(`brands/${BRAND_ID}`),
            API.get(`brands/${BRAND_ID}/stats`, null, { silent: true }),
        ]);
        const brand = brandRes.data || {};
        const stats = statsRes.data || {};

        document.getElementById('brand-name').textContent = brand.name || 'Brand';
        document.getElementById('brand-sub').textContent = [brand.city, brand.emirate, brand.industry].filter(Boolean).join(' · ');

        // KPI
        document.getElementById('brand-kpi').innerHTML = [
            KpiCard('Total Blogs', stats.total_blogs || 0, 'solar:document-add-linear', 'bg-indigo-50 text-indigo-600'),
            KpiCard('Published', stats.published_blogs || 0, 'solar:check-circle-linear', 'bg-emerald-50 text-emerald-600'),
            KpiCard('Total Views', stats.total_views || 0, 'solar:eye-linear', 'bg-amber-50 text-amber-600'),
            KpiCard('Avg SEO', stats.avg_seo_score != null ? Math.round(stats.avg_seo_score) : '--', 'solar:test-tube-linear', 'bg-blue-50 text-blue-600'),
        ].join('');

        // Tabs
        TabPanel.init('brand-tabs', [
            { id: 'overview', label: 'Overview', content: `<div class="bg-white border border-slate-200 rounded-xl p-6 shadow-subtle"><h3 class="text-sm font-semibold mb-4">Brand Info</h3><dl class="grid grid-cols-2 gap-4 text-sm">${[['Website',brand.website],['Phone',brand.phone],['Email',brand.email],['Address',brand.address],['NAP Name',brand.nap_name],['NAP Address',brand.nap_address],['NAP Phone',brand.nap_phone]].map(([k,v])=>`<div><dt class="text-slate-400 text-xs mb-1">${k}</dt><dd class="text-slate-800">${v||'--'}</dd></div>`).join('')}</dl></div>` },
            { id: 'blogs', label: 'Blogs', content: '<div id="brand-blogs-table"></div>', onActivate: loadBrandBlogs },
            { id: 'seo', label: 'SEO', content: `<div class="space-y-4"><button id="run-cannibal-btn" class="px-4 py-2 text-sm bg-amber-50 text-amber-700 border border-amber-200 rounded-lg hover:bg-amber-100 font-medium">Check Cannibalization</button><button id="run-topical-btn" class="px-4 py-2 text-sm bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-lg hover:bg-indigo-100 font-medium ml-2">Generate Topical Map</button><div id="seo-results" class="mt-4 max-h-[min(85vh,1400px)] overflow-y-auto overscroll-contain pr-1"></div></div>`, onActivate: () => bindSeoButtons() },
            { id: 'local', label: 'Local SEO', content: `<div class="space-y-4"><button id="gen-lb-schema" class="px-4 py-2 text-sm bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-lg hover:bg-emerald-100 font-medium">Generate LocalBusiness Schema</button><pre id="lb-schema-output" class="mt-4 bg-slate-50 p-4 rounded-lg text-xs overflow-auto max-h-96 hidden json-viewer"></pre></div>`, onActivate: () => bindLocalSeo() },
        ]);

        async function loadBrandBlogs() {
            LoadingSpinner.show('brand-blogs-table');
            const res = await API.get(`brands/${BRAND_ID}/blogs`);
            DataTable.render('brand-blogs-table', {
                columns: [
                    { key: 'title', label: 'Title', render: (v) => `<span class="font-medium text-slate-800">${v || 'Untitled'}</span>` },
                    { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
                    { key: 'seo_score', label: 'SEO', render: (v) => SeoScoreBar(v) },
                ],
                data: API.items(res),
                onRowClick: (r) => { window.location = `/admin/blogs/${r.id}/edit`; },
                emptyText: 'No blogs for this brand yet.',
            });
        }

        let seoBound = false;
        function bindSeoButtons() {
            if (seoBound) return;
            seoBound = true;
            document.getElementById('run-cannibal-btn')?.addEventListener('click', async () => {
                LoadingSpinner.show('seo-results', 'Running cannibalization check...');
                const res = await API.post('seo/cannibalization-check', { brand_id: BRAND_ID });
                document.getElementById('seo-results').innerHTML = `<pre class="bg-slate-50 p-4 rounded-lg text-xs overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
            });
            document.getElementById('run-topical-btn')?.addEventListener('click', () => {
                const suggested = [brand.name, brand.industry].filter(Boolean).join(' — ') || (brand.name || '');
                const locDefault = [brand.city, brand.emirate].filter(Boolean).join(', ');
                Modal.show('Generate topical map', `${FormBuilder.html([
                    { name: 'topic', label: 'Topic / pillar theme', required: true, value: suggested, placeholder: 'Main theme to cluster content around' },
                    { name: 'location', label: 'Location (optional)', value: locDefault, placeholder: 'e.g. Dubai, or leave blank' },
                ])}<p class="text-[10px] text-slate-500 mt-2">Uses this brand’s blogs as context. You can edit the suggested topic before generating.</p>`, {
                    width: 'max-w-lg',
                    footer: `<button type="button" onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                             <button type="button" id="brand-topical-go" class="px-4 py-2 text-sm font-medium bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg shadow-sm">Generate</button>`,
                });
                document.getElementById('brand-topical-go')?.addEventListener('click', async () => {
                    const vals = FormBuilder.getValues(Modal.getBody());
                    if (!(vals.topic || '').trim()) { Toast.error('Enter a topic'); return; }
                    const body = { brand_id: BRAND_ID, topic: vals.topic.trim() };
                    if ((vals.location || '').trim()) body.location = vals.location.trim();
                    Modal.hide();
                    LoadingSpinner.show('seo-results', 'Generating topical map...');
                    const res = await API.post('seo/topical-map', body, { silent: true });
                    const out = document.getElementById('seo-results');
                    if (res.ok) {
                        const meta = { topic: body.topic, location: body.location };
                        out.innerHTML = typeof TopicalMapViz !== 'undefined'
                            ? TopicalMapViz.render(res.data, meta)
                            : `<pre class="bg-slate-50 p-4 rounded-lg text-xs overflow-auto max-h-96 json-viewer">${JSON.stringify(res.data, null, 2)}</pre>`;
                    } else {
                        const err = res.data?.error || res.error || 'Topical map failed';
                        out.innerHTML = typeof TopicalMapViz !== 'undefined'
                            ? TopicalMapViz.render({ error: err }, { topic: body.topic, location: body.location })
                            : `<p class="text-sm text-rose-600">${err}</p>`;
                        Toast.error(err);
                    }
                });
            });
        }

        let localSeoBound = false;
        function bindLocalSeo() {
            if (localSeoBound) return;
            localSeoBound = true;
            document.getElementById('gen-lb-schema')?.addEventListener('click', async () => {
                const res = await API.post(`schema/local-business/${BRAND_ID}`);
                const out = document.getElementById('lb-schema-output');
                out.textContent = JSON.stringify(res.data, null, 2);
                out.classList.remove('hidden');
            });
        }
    })();
}

