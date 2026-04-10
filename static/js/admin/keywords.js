/**
 * Keywords hub – 7 tabs: Saved, Research, LSI, Long-tail, Cluster, Local, Gaps
 */
(function () {
    if (!document.getElementById('keyword-tabs')) return;

    TabPanel.init('keyword-tabs', [
        { id: 'saved', label: 'Saved', content: '<div id="kw-saved"></div>', onActivate: loadSaved },
        { id: 'research', label: 'Research', content: researchPanel(), onActivate: bindResearch },
        { id: 'lsi', label: 'LSI', content: toolPanel('lsi', 'Seed Keyword', 'Find LSI Keywords'), onActivate: () => bindTool('lsi', 'keywords/suggest') },
        { id: 'longtail', label: 'Long-tail', content: toolPanel('longtail', 'Seed Keyword', 'Generate Long-tail'), onActivate: () => bindTool('longtail', 'keywords/long-tail') },
        { id: 'cluster', label: 'Cluster', content: toolPanel('cluster', 'Keywords (comma-separated)', 'Cluster Keywords'), onActivate: () => bindTool('cluster', 'keywords/cluster', true) },
        { id: 'local', label: 'Local', content: localPanel(), onActivate: bindLocal },
        { id: 'gaps', label: 'Gaps', content: '<div id="kw-gaps"></div>', onActivate: loadGaps },
    ]);

    async function loadSaved() {
        LoadingSpinner.show('kw-saved');
        const res = await API.get('keywords');
        DataTable.render('kw-saved', {
            columns: [
                { key: 'keyword', label: 'Keyword', render: (v) => `<span class="font-medium text-slate-800">${v}</span>` },
                { key: 'search_volume', label: 'Volume' },
                { key: 'difficulty', label: 'Difficulty' },
                { key: 'intent', label: 'Intent', render: (v) => v ? `<span class="text-xs bg-blue-50 text-blue-700 px-2 py-0.5 rounded">${v}</span>` : '' },
            ],
            data: API.items(res),
            actions: [
                { label: 'Delete', icon: 'solar:trash-bin-2-linear', danger: true, onClick: async (r) => { await API.del(`keywords/${r.id}`); loadSaved(); } },
            ],
            emptyText: 'No keywords saved yet.',
        });
    }

    function researchPanel() {
        return `<div class="space-y-4">
            ${FormBuilder.html([
                { name: 'topic', label: 'Topic', required: true, placeholder: 'e.g. plumbing services' },
                { name: 'location', label: 'Location', placeholder: 'e.g. Dubai' },
                { name: 'industry', label: 'Industry', placeholder: 'e.g. home services' },
            ])}
            <button id="research-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm flex items-center gap-2"><iconify-icon icon="solar:magnifer-linear" width="16"></iconify-icon>Research</button>
            <div id="research-result"></div>
        </div>`;
    }

    function bindResearch() {
        document.getElementById('research-btn')?.addEventListener('click', async () => {
            const vals = FormBuilder.getValues(document.querySelector('[data-tab-panel="research"]'));
            if (!vals.topic) { Toast.error('Topic is required'); return; }
            LoadingSpinner.show('research-result', 'Researching keywords...');
            const r = await API.post('keywords/research', vals);
            const kws = r.data?.keywords || r.data || [];
            document.getElementById('research-result').innerHTML = Array.isArray(kws) && kws.length
                ? `<div class="space-y-1">${kws.map(k => `<div class="flex items-center justify-between p-2 border-b border-slate-100 text-sm"><span>${typeof k === 'string' ? k : k.keyword || JSON.stringify(k)}</span></div>`).join('')}</div>`
                : `<pre class="text-xs bg-slate-50 p-3 rounded-lg overflow-auto max-h-60 json-viewer">${JSON.stringify(r.data, null, 2)}</pre>`;
        });
    }

    function toolPanel(id, inputLabel, btnLabel) {
        return `<div class="space-y-4">
            <div><label class="block text-xs font-medium text-slate-700 mb-1.5">${inputLabel}</label>
            <input id="${id}-input" type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500" placeholder="Enter value..."></div>
            <button id="${id}-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">${btnLabel}</button>
            <div id="${id}-result"></div>
        </div>`;
    }

    function bindTool(id, endpoint, isMulti) {
        document.getElementById(`${id}-btn`)?.addEventListener('click', async () => {
            const val = document.getElementById(`${id}-input`)?.value;
            if (!val) { Toast.error('Input is required'); return; }
            LoadingSpinner.show(`${id}-result`, 'Processing...');
            const body = isMulti ? { keywords: val.split(',').map(k => k.trim()) } : { keyword: val, seed_keyword: val };
            const r = await API.post(endpoint, body);
            document.getElementById(`${id}-result`).innerHTML = `<pre class="text-xs bg-slate-50 p-3 rounded-lg overflow-auto max-h-80 json-viewer">${JSON.stringify(r.data, null, 2)}</pre>`;
        });
    }

    function localPanel() {
        return `<div class="space-y-4">
            ${FormBuilder.html([
                { name: 'keyword', label: 'Keyword', required: true, placeholder: 'e.g. plumber' },
                { name: 'location', label: 'Location', placeholder: 'e.g. Dubai Marina' },
            ])}
            <button id="local-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Generate Local Variants</button>
            <div id="local-result"></div>
        </div>`;
    }

    function bindLocal() {
        document.getElementById('local-btn')?.addEventListener('click', async () => {
            const vals = FormBuilder.getValues(document.querySelector('[data-tab-panel="local"]'));
            if (!vals.keyword) { Toast.error('Keyword is required'); return; }
            LoadingSpinner.show('local-result', 'Generating...');
            const r = await API.post('keywords/local', vals);
            document.getElementById('local-result').innerHTML = `<pre class="text-xs bg-slate-50 p-3 rounded-lg overflow-auto max-h-80 json-viewer">${JSON.stringify(r.data, null, 2)}</pre>`;
        });
    }

    async function loadGaps() {
        LoadingSpinner.show('kw-gaps');
        const r = await API.get('keywords/gaps', null, { silent: true });
        document.getElementById('kw-gaps').innerHTML = `<pre class="text-xs bg-slate-50 p-3 rounded-lg overflow-auto max-h-80 json-viewer">${JSON.stringify(r.data, null, 2)}</pre>`;
    }

    window.openCreateKeyword = function () {
        const fields = [
            { name: 'keyword', label: 'Keyword', required: true, placeholder: 'best plumber dubai' },
            { name: 'search_volume', label: 'Search Volume', type: 'number', placeholder: '1000' },
            { name: 'difficulty', label: 'Difficulty (0-100)', type: 'number', placeholder: '50' },
            { name: 'intent', label: 'Intent', type: 'select', options: ['', 'informational', 'commercial', 'transactional', 'navigational'] },
        ];
        Modal.show('Add Keyword', FormBuilder.html(fields), {
            footer: `<button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                     <button id="save-kw-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm">Save</button>`,
        });
        document.getElementById('save-kw-btn').addEventListener('click', async () => {
            const vals = FormBuilder.getValues(Modal.getBody());
            if (!vals.keyword) { Toast.error('Keyword is required'); return; }
            const res = await API.post('keywords', vals);
            if (res.ok) { Toast.success('Keyword saved!'); Modal.hide(); loadSaved(); }
        });
    };
})();

