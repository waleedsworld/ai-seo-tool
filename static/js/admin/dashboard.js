/**
 * Dashboard page logic
 */
(async function () {
    function escDash(s) {
        return (s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    // KPI Cards
    const [blogStats, seoScoresRes, sitemapStats] = await Promise.all([
        API.get('blogs/stats', null, { silent: true }),
        API.get('seo/scores', null, { silent: true }),
        API.get('sitemap/stats', null, { silent: true }),
    ]);

    const stats = blogStats.data || {};
    const seoScores = Array.isArray(seoScoresRes.data) ? seoScoresRes.data : [];
    const avgScore = seoScores.length ? Math.round(seoScores.reduce((a, b) => a + (parseFloat(b.seo_score) || 0), 0) / seoScores.length) : '--';
    const sm = sitemapStats.data || {};

    document.getElementById('kpi-cards').innerHTML = [
        KpiCard('Total Blogs', stats.total || 0, 'solar:document-add-linear', 'bg-indigo-50 text-indigo-600'),
        KpiCard('Published', stats.published || 0, 'solar:check-circle-linear', 'bg-emerald-50 text-emerald-600'),
        KpiCard('Avg SEO Score', avgScore, 'solar:test-tube-linear', 'bg-amber-50 text-amber-600'),
        KpiCard('Sitemap URLs', sm.total_entries || 0, 'solar:sitemap-linear', 'bg-blue-50 text-blue-600'),
    ].join('');

    // Recent blogs
    const blogsRes = await API.get('blogs', { per_page: 8 }, { silent: true });
    const blogsArr = API.items(blogsRes);

    DataTable.render('recent-blogs', {
        columns: [
            { key: 'title', label: 'Title', render: (v) => `<span class="font-medium text-slate-800">${v || 'Untitled'}</span>` },
            { key: 'status', label: 'Status', render: (v) => StatusBadge(v) },
            { key: 'seo_score', label: 'SEO', render: (v) => SeoScoreBar(v) },
            { key: 'updated_at', label: 'Updated', render: (v) => `<span class="text-xs text-slate-400">${v ? new Date(v).toLocaleDateString() : '--'}</span>` },
        ],
        data: blogsArr.slice(0, 8),
        onRowClick: (row) => { window.location = `/admin/blogs/${row.id}/edit`; },
        emptyText: 'No blogs yet. Create your first blog!',
    });

    // Sitemap stats
    const smEl = document.getElementById('sitemap-stats');
    if (smEl) {
        smEl.innerHTML = `
            <div class="flex justify-between"><span>Total URLs</span><span class="font-medium text-slate-800">${sm.total_entries || 0}</span></div>
            <div class="flex justify-between"><span>Indexed</span><span class="font-medium text-slate-800">${sm.indexed_entries || 0}</span></div>
            <a href="/sitemap.xml" target="_blank" class="inline-flex items-center gap-1 text-brand-600 hover:text-brand-700 text-xs font-medium mt-2"><iconify-icon icon="solar:link-round-linear" width="12"></iconify-icon>View sitemap.xml</a>`;
    }

    // Worst SEO pages
    const lowEl = document.getElementById('low-seo');
    if (lowEl) {
        const low = seoScores.filter(b => (parseFloat(b.seo_score) || 0) < 60).slice(0, 5);
        if (low.length === 0) {
            lowEl.innerHTML = '<p class="text-xs text-slate-400">All pages score 60+. Great job!</p>';
        } else {
            lowEl.innerHTML = low.map((b) => {
                const hint = Array.isArray(b.improvements) && b.improvements[0] && b.improvements[0].hint
                    ? `<div class="text-[10px] text-slate-500 mt-1 line-clamp-2">${escDash(b.improvements[0].hint)}</div>`
                    : '';
                return `
                <a href="/admin/blogs/${b.blog_id || b.id}/edit" class="block p-2 rounded-lg hover:bg-slate-50 transition-colors">
                    <div class="flex items-start justify-between gap-2">
                        <div class="min-w-0 flex-1">
                            <div class="text-xs text-slate-700 truncate">${escDash(b.title || 'Untitled')}</div>
                            ${hint}
                        </div>
                        <div class="flex-shrink-0">${SeoScoreBar(b.seo_score)}</div>
                    </div>
                </a>`;
            }).join('');
        }
    }
})();

