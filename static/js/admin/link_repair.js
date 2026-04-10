/**
 * Link repair — list posts with dead on-site routes (ISS-05 option A: open in editor).
 */
(function () {
    const container = document.getElementById('lr-results');
    const meta = document.getElementById('lr-scan-meta');
    const btn = document.getElementById('lr-scan-btn');
    if (!container || !btn) return;

    function esc(s) {
        return String(s ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    async function runScan() {
        btn.disabled = true;
        meta.textContent = 'Scanning…';
        container.innerHTML = '<div class="p-8 text-center text-slate-400 text-sm">Loading…</div>';
        const res = await API.post('seo/audit-hosted-links', {});
        btn.disabled = false;
        if (!res.ok) {
            meta.textContent = '';
            container.innerHTML = `<div class="p-6 text-sm text-rose-600">${esc(res.data?.error || res.error || 'Scan failed')}</div>`;
            Toast.error(res.data?.error || 'Scan failed');
            return;
        }
        const rows = res.data?.blogs_with_dead_routes || [];
        const scanned = res.data?.scanned ?? 0;
        meta.textContent = rows.length
            ? `Found ${rows.length} post(s) with issues (scanned ${scanned}).`
            : `No issues — scanned ${scanned} published post(s).`;

        if (!rows.length) {
            container.innerHTML = `<div class="p-10 text-center text-slate-500 text-sm">All clear. When you add CTAs, use real routes: brand index, <code class="text-slate-600">/brand/slug</code>, <code class="text-slate-600">/category/…</code>, or <code class="text-slate-600">/location/…</code>.</div>`;
            return;
        }

        container.innerHTML = `
            <div class="divide-y divide-slate-100">
                ${rows.map((row) => {
                    const bl = row.broken_links || [];
                    const editUrl = `/admin/blogs/${esc(row.blog_id)}/edit#links`;
                    return `
                    <div class="p-4 hover:bg-slate-50/80 transition-colors">
                        <div class="flex flex-wrap items-start justify-between gap-3 mb-2">
                            <div class="min-w-0">
                                <div class="font-medium text-slate-900">${esc(row.title || 'Untitled')}</div>
                                <div class="text-[11px] text-slate-400 mt-0.5">Blog ID: <code class="text-slate-500">${esc(row.blog_id)}</code></div>
                            </div>
                            <a href="${editUrl}" class="shrink-0 inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-brand-600 text-white rounded-lg hover:bg-brand-700 shadow-sm">
                                <iconify-icon icon="solar:pen-linear" width="14"></iconify-icon>Open in editor
                            </a>
                        </div>
                        <ul class="space-y-1.5 pl-0 list-none">
                            ${bl.map((b) => `
                                <li class="text-xs text-slate-700 border border-slate-100 rounded-lg px-2.5 py-1.5 bg-slate-50/80">
                                    <code class="text-rose-700 font-mono text-[11px]">${esc(b.path || '')}</code>
                                    <span class="text-slate-400 mx-1">—</span>
                                    <span class="text-slate-600">${esc(b.reason || '')}</span>
                                </li>`).join('')}
                        </ul>
                    </div>`;
                }).join('')}
            </div>`;
    }

    btn.addEventListener('click', () => { runScan(); });

    runScan();
})();
