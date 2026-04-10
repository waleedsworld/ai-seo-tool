/**
 * Analytics page logic – global dashboard + per-blog drilldown
 */

function analyticsEscAttr(s) {
    return String(s || '')
        .replace(/&/g, '&amp;')
        .replace(/"/g, '&quot;')
        .replace(/</g, '&lt;');
}

function analyticsEventLabel(type) {
    const map = {
        pageview: 'Page views',
        click: 'Clicks',
        scroll: 'Scroll milestones',
        swipe: 'Swipes',
        time_on_page: 'Time on page',
        bounce: 'Bounces',
        cta_click: 'CTA clicks',
        form_submit: 'Form submits',
        video_play: 'Video plays',
        share: 'Shares',
        print: 'Prints',
        copy: 'Copy',
        hover: 'Hovers',
        focus: 'Focus',
        resize: 'Resize',
    };
    return map[type] || String(type || '').replace(/_/g, ' ');
}

function renderScrollFunnel(containerId, scroll) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const s = scroll && typeof scroll === 'object' ? scroll : {};
    const depths = [
        { pct: '25%', val: Number(s['25_pct_reached'] || s['25'] || s.depth_25 || 0) || 0 },
        { pct: '50%', val: Number(s['50_pct_reached'] || s['50'] || s.depth_50 || 0) || 0 },
        { pct: '75%', val: Number(s['75_pct_reached'] || s['75'] || s.depth_75 || 0) || 0 },
        { pct: '100%', val: Number(s['100_pct_reached'] || s['100'] || s.depth_100 || 0) || 0 },
    ];
    const avg = s.avg_depth != null ? s.avg_depth : s.avg;
    const total = s.total_scroll_events != null ? s.total_scroll_events : null;
    const header = (avg != null && avg !== '')
        ? `<p class="text-[11px] text-slate-500 mb-3">Avg depth: <strong>${avg}%</strong>${total != null ? ` · ${total} scroll events` : ''}</p>`
        : (total != null ? `<p class="text-[11px] text-slate-500 mb-3">${total} scroll events</p>` : '');
    const max = Math.max(...depths.map((d) => d.val), 1);
    el.innerHTML = header + depths.map((d) => `
        <div class="flex items-center gap-3 mb-2">
            <span class="text-xs font-medium text-slate-600 w-12">${d.pct}</span>
            <div class="flex-1 h-5 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-gradient-to-r from-indigo-400 to-brand-600 rounded-full" style="width:${(d.val / max) * 100}%"></div></div>
            <span class="text-xs font-medium text-slate-800 w-10 text-right">${d.val}</span>
        </div>`).join('');
}

function renderSwipeBars(containerId, swipeByDir) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const o = swipeByDir && typeof swipeByDir === 'object' && !Array.isArray(swipeByDir) ? swipeByDir : {};
    const entries = Object.entries(o);
    if (!entries.length) {
        el.innerHTML = '<p class="text-xs text-slate-400">No swipe events recorded yet.</p>';
        return;
    }
    const max = Math.max(...entries.map(([, v]) => parseInt(v, 10) || 0), 1);
    el.innerHTML = entries.map(([dir, count]) => `
        <div class="flex items-center gap-3 mb-2">
            <span class="text-xs text-slate-600 w-16 capitalize">${analyticsEscAttr(dir || '—')}</span>
            <div class="flex-1 h-4 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-violet-500 rounded-full" style="width:${((parseInt(count, 10) || 0) / max) * 100}%"></div></div>
            <span class="text-xs font-medium text-slate-800 w-10 text-right">${count}</span>
        </div>`).join('');
}

function renderEventTypeBars(containerEl, entries, activeFilter) {
    if (!containerEl) return;
    let list = entries;
    if (activeFilter && activeFilter !== 'all') {
        list = entries.filter(([t]) => t === activeFilter);
    } else if (activeFilter === 'interactions') {
        const set = new Set(['click', 'scroll', 'swipe', 'cta_click', 'form_submit', 'time_on_page', 'copy', 'hover']);
        list = entries.filter(([t]) => set.has(t));
    }
    if (!list.length) {
        containerEl.innerHTML = '<p class="text-xs text-slate-400">No rows for this filter.</p>';
        return;
    }
    const max = Math.max(...list.map((e) => parseInt(e[1], 10) || 0), 1);
    containerEl.innerHTML = list.map(([type, count]) => `
        <div class="flex items-center gap-3 mb-2" data-event-row="${analyticsEscAttr(type)}">
            <span class="text-xs text-slate-600 w-32 text-right truncate" title="${analyticsEscAttr(type)}">${analyticsEscAttr(analyticsEventLabel(type))}</span>
            <div class="flex-1 h-5 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-brand-500 rounded-full" style="width:${((parseInt(count, 10) || 0) / max) * 100}%"></div></div>
            <span class="text-xs font-medium text-slate-800 w-12">${count}</span>
        </div>`).join('');
}

function normalizeClickRow(c) {
    if (!c || typeof c !== 'object') return null;
    return {
        click_x: Number(c.click_x) || 0,
        click_y: Number(c.click_y) || 0,
        click_element: c.click_element || '',
        target_tag: c.target_tag || '',
        text_preview: c.text_preview || '',
        link_href: c.link_href || '',
        screen_width: c.screen_width,
        screen_height: c.screen_height,
        created_at: c.created_at || '',
    };
}

function normalizeHeatmapPayload(data) {
    if (!data) return { clicks: [], bounds: null, meta: {} };
    if (Array.isArray(data)) {
        const clicks = data.map(normalizeClickRow).filter(Boolean);
        return { clicks, bounds: null, meta: { count: clicks.length } };
    }
    if (typeof data === 'object' && Array.isArray(data.clicks)) {
        const clicks = data.clicks.map(normalizeClickRow).filter(Boolean);
        return {
            clicks,
            bounds: data.bounds && typeof data.bounds === 'object' ? data.bounds : null,
            meta: data.meta && typeof data.meta === 'object' ? data.meta : {},
        };
    }
    return { clicks: [], bounds: null, meta: {} };
}

function computeBoundsFromClicks(clicks) {
    const xs = clicks.map((c) => c.click_x).filter((n) => Number.isFinite(n));
    const ys = clicks.map((c) => c.click_y).filter((n) => Number.isFinite(n));
    if (!xs.length) return null;
    const pad = 40;
    let minX = Math.min(...xs) - pad;
    let maxX = Math.max(...xs) + pad;
    let minY = Math.min(...ys) - pad;
    let maxY = Math.max(...ys) + pad;
    if (maxX - minX < 120) {
        const mid = (minX + maxX) / 2;
        minX = mid - 220;
        maxX = mid + 220;
    }
    if (maxY - minY < 120) {
        const mid = (minY + maxY) / 2;
        minY = mid - 220;
        maxY = mid + 220;
    }
    return { min_x: minX, max_x: maxX, min_y: minY, max_y: maxY };
}

function renderClickHeatmapViz(containerId, apiPayload, opts) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const o = opts || {};
    const { clicks, bounds: payloadBounds } = normalizeHeatmapPayload(apiPayload);
    if (!clicks.length) {
        el.innerHTML = '<p class="text-xs text-slate-400">No click data yet.</p>';
        return;
    }
    const bounds = (payloadBounds && Number.isFinite(payloadBounds.min_x))
        ? payloadBounds
        : computeBoundsFromClicks(clicks);
    if (!bounds) {
        el.innerHTML = '<p class="text-xs text-slate-400">No coordinates to plot.</p>';
        return;
    }

    const cssW = Math.min(Math.max(el.clientWidth || 360, 260), 560);
    const cssH = o.compact ? 150 : 210;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const pad = 28;
    const innerW = cssW - pad * 2;
    const innerH = cssH - pad * 2;
    const spanX = Math.max(bounds.max_x - bounds.min_x, 1);
    const spanY = Math.max(bounds.max_y - bounds.min_y, 1);

    el.innerHTML = `<div class="rounded-lg border border-slate-200 bg-slate-50/90 overflow-hidden">
        <canvas class="block w-full heatmap-canvas" style="height:${cssH}px"></canvas>
        <div class="flex justify-between text-[10px] text-slate-500 px-2 py-1.5 border-t border-slate-100 bg-white/80">
            <span>x: ${Math.round(bounds.min_x)}–${Math.round(bounds.max_x)} px</span>
            <span>y: ${Math.round(bounds.min_y)}–${Math.round(bounds.max_y)} px</span>
        </div>
        <p class="text-[10px] text-slate-500 px-2 pb-2">Dots use clientX / clientY (viewport). Overlapping dots mean repeated clicks near the same spot.</p>
    </div>`;

    const canvas = el.querySelector('canvas.heatmap-canvas');
    if (!canvas) return;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    canvas.style.width = `${cssW}px`;
    canvas.style.height = `${cssH}px`;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = '#f8fafc';
    ctx.fillRect(0, 0, cssW, cssH);
    ctx.strokeStyle = '#e2e8f0';
    ctx.lineWidth = 1;
    for (let g = 0; g <= 4; g += 1) {
        const gx = pad + (innerW * g) / 4;
        const gy = pad + (innerH * g) / 4;
        ctx.beginPath();
        ctx.moveTo(gx, pad);
        ctx.lineTo(gx, pad + innerH);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(pad, gy);
        ctx.lineTo(pad + innerW, gy);
        ctx.stroke();
    }

    const toPx = (x, y) => ({
        x: pad + ((x - bounds.min_x) / spanX) * innerW,
        y: pad + ((y - bounds.min_y) / spanY) * innerH,
    });

    clicks.forEach((c) => {
        const p = toPx(c.click_x, c.click_y);
        ctx.beginPath();
        ctx.fillStyle = 'rgba(79, 70, 229, 0.42)';
        ctx.strokeStyle = 'rgba(255,255,255,0.95)';
        ctx.lineWidth = 1.5;
        ctx.arc(p.x, p.y, o.compact ? 5 : 7, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
    });
}

function renderClickHeatmapTable(containerId, apiPayload, opts) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const o = opts || {};
    const maxRows = o.maxRows != null ? o.maxRows : 40;
    const { clicks } = normalizeHeatmapPayload(apiPayload);
    if (!clicks.length) {
        el.innerHTML = '<p class="text-xs text-slate-400">No rows.</p>';
        return;
    }
    const slice = clicks.slice(0, maxRows);
    const rows = slice.map((c, i) => {
        const text = (c.text_preview || '').trim() || '—';
        const shortText = text.length > 72 ? `${text.slice(0, 72)}…` : text;
        const href = (c.link_href || '').trim();
        const linkCell = href
            ? `<a href="${analyticsEscAttr(href)}" target="_blank" rel="noopener noreferrer" class="text-brand-600 hover:underline break-all">${analyticsEscAttr(href.length > 48 ? `${href.slice(0, 48)}…` : href)}</a>`
            : '—';
        const path = (c.click_element || '').trim() || '—';
        const tag = (c.target_tag || '').trim() || '—';
        const wh = (c.screen_width && c.screen_height) ? `${c.screen_width}×${c.screen_height}` : '—';
        return `<tr class="border-t border-slate-100 align-top">
            <td class="py-2 pr-2 text-slate-500 tabular-nums">${i + 1}</td>
            <td class="py-2 pr-2 text-slate-700 font-mono text-[11px] whitespace-nowrap">${Math.round(c.click_x)}, ${Math.round(c.click_y)}</td>
            <td class="py-2 pr-2 text-slate-700 text-[11px] font-mono break-all" title="${analyticsEscAttr(path)}">${analyticsEscAttr(path)}</td>
            <td class="py-2 pr-2 text-slate-600 text-[11px]">${analyticsEscAttr(tag)}</td>
            <td class="py-2 pr-2 text-slate-700 text-[11px] max-w-[140px]" title="${analyticsEscAttr(text)}">${analyticsEscAttr(shortText)}</td>
            <td class="py-2 pr-2 text-[11px] max-w-[120px]">${linkCell}</td>
            <td class="py-2 text-[10px] text-slate-500 whitespace-nowrap">${analyticsEscAttr(wh)}</td>
        </tr>`;
    }).join('');
    const more = clicks.length > maxRows ? `<p class="text-[10px] text-slate-500 mt-2">Showing ${maxRows} of ${clicks.length} clicks.</p>` : '';
    el.innerHTML = `<table class="w-full text-left text-[11px] border-collapse">
        <thead class="text-slate-400 font-medium"><tr>
            <th class="pb-2 pr-2">#</th>
            <th class="pb-2 pr-2">Position</th>
            <th class="pb-2 pr-2">Selector</th>
            <th class="pb-2 pr-2">Tag</th>
            <th class="pb-2 pr-2">Visible text</th>
            <th class="pb-2 pr-2">Link</th>
            <th class="pb-2">Screen</th>
        </tr></thead><tbody>${rows}</tbody></table>${more}`;
}

function renderClickHeatmapPair(vizId, tableId, apiPayload, opts) {
    renderClickHeatmapViz(vizId, apiPayload, opts);
    renderClickHeatmapTable(tableId, apiPayload, opts);
}

// ===== GLOBAL ANALYTICS =====
if (document.getElementById('analytics-kpi')) {
    (async function () {
        const [dashRes, topBlogsRes, topLocsRes, topRefsRes, eventsRes, rtRes] = await Promise.all([
            API.get('analytics/dashboard', null, { silent: true }),
            API.get('analytics/top-blogs', null, { silent: true }),
            API.get('analytics/top-locations', null, { silent: true }),
            API.get('analytics/top-referrers', null, { silent: true }),
            API.get('analytics/events-by-type', null, { silent: true }),
            API.get('analytics/real-time', null, { silent: true }),
        ]);

        const dash = dashRes.data || {};
        document.getElementById('analytics-kpi').innerHTML = [
            KpiCard('Total events', dash.total_events || 0, 'solar:bolt-circle-linear', 'bg-indigo-50 text-indigo-600'),
            KpiCard('Pageviews', dash.total_pageviews || 0, 'solar:eye-linear', 'bg-blue-50 text-blue-600'),
            KpiCard('Clicks', dash.total_clicks || 0, 'solar:cursor-linear', 'bg-emerald-50 text-emerald-600'),
            KpiCard('Scroll events', dash.total_scrolls || 0, 'solar:double-alt-arrow-down-linear', 'bg-cyan-50 text-cyan-700'),
            KpiCard('Swipes', dash.total_swipes || 0, 'solar:smartphone-2-linear', 'bg-violet-50 text-violet-700'),
            KpiCard('Sessions', dash.unique_sessions || 0, 'solar:document-add-linear', 'bg-amber-50 text-amber-600'),
        ].join('');

        renderScrollFunnel('site-scroll-funnel', dash.site_wide_scroll_depth || {});
        renderSwipeBars('site-swipe-chart', dash.swipe_by_direction || {});

        const topBlogsRaw = topBlogsRes.data || [];
        const topBlogs = Array.isArray(topBlogsRaw) ? topBlogsRaw : [];
        renderBarList('top-blogs-list', topBlogs, 'title', 'views', 'blog_id', '/admin/analytics/');

        const pick = document.getElementById('analytics-blog-pick');
        const openLink = document.getElementById('analytics-blog-open');
        const preview = document.getElementById('analytics-blog-preview');
        if (pick && topBlogs.length) {
            topBlogs.forEach((b) => {
                const o = document.createElement('option');
                o.value = b.blog_id || '';
                o.textContent = (b.title || 'Untitled').slice(0, 80) || b.blog_id;
                pick.appendChild(o);
            });
        }

        async function loadBlogPreview(blogId) {
            if (!blogId || !preview || !openLink) return;
            openLink.href = `/admin/analytics/${blogId}`;
            openLink.classList.remove('hidden');
            preview.classList.remove('hidden');
            document.getElementById('analytics-preview-kpi').innerHTML = '<p class="text-xs text-slate-500 col-span-full">Loading…</p>';
            const [blogR, scrollR, heatR] = await Promise.all([
                API.get(`analytics/blogs/${blogId}`, null, { silent: true }),
                API.get(`analytics/scroll-depth/${blogId}`, null, { silent: true }),
                API.get(`analytics/heatmap/${blogId}`, null, { silent: true }),
            ]);
            const b = blogR.data || {};
            document.getElementById('analytics-preview-kpi').innerHTML = [
                KpiCard('Pageviews', b.pageviews || 0, 'solar:eye-linear', 'bg-blue-50 text-blue-600'),
                KpiCard('Clicks', b.clicks || 0, 'solar:cursor-linear', 'bg-emerald-50 text-emerald-600'),
                KpiCard('Scrolls', b.scroll_events || 0, 'solar:double-alt-arrow-down-linear', 'bg-cyan-50 text-cyan-700'),
                KpiCard('Swipes', b.swipes || 0, 'solar:smartphone-2-linear', 'bg-violet-50 text-violet-700'),
            ].join('');
            renderScrollFunnel('analytics-preview-scroll', scrollR.data || b.scroll_depth_funnel || {});
            renderSwipeBars('analytics-preview-swipe', b.swipe_by_direction || {});
            const vizEl = document.getElementById('analytics-preview-heatmap-viz');
            const tblEl = document.getElementById('analytics-preview-heatmap');
            if (vizEl && tblEl) {
                const has = normalizeHeatmapPayload(heatR.data).clicks.length > 0;
                if (has) {
                    renderClickHeatmapPair('analytics-preview-heatmap-viz', 'analytics-preview-heatmap', heatR.data, { compact: true, maxRows: 12 });
                } else {
                    vizEl.innerHTML = '';
                    tblEl.innerHTML = '<p class="text-xs text-slate-400">No click coordinates for this post yet.</p>';
                }
            }
        }

        if (pick && !pick.dataset.bound) {
            pick.dataset.bound = '1';
            pick.addEventListener('change', () => {
                const id = pick.value;
                if (!id) {
                    if (openLink) openLink.classList.add('hidden');
                    if (preview) preview.classList.add('hidden');
                    return;
                }
                loadBlogPreview(id);
            });
        }

        const topLocsRaw = topLocsRes.data || {};
        const topLocs = !Array.isArray(topLocsRaw) && typeof topLocsRaw === 'object'
            ? Object.entries(topLocsRaw).map(([k, v]) => ({ location: k || 'Unknown', views: v }))
            : topLocsRaw;
        renderBarList('top-locations-list', topLocs, 'location', 'views');

        const topRefsRaw = topRefsRes.data || {};
        const topRefs = !Array.isArray(topRefsRaw) && typeof topRefsRaw === 'object'
            ? Object.entries(topRefsRaw).map(([k, v]) => ({ referrer: k || 'Direct', count: v }))
            : topRefsRaw;
        renderBarList('top-referrers-list', topRefs, 'referrer', 'count');

        const events = eventsRes.data || {};
        const evEl = document.getElementById('event-types');
        const filterEl = document.getElementById('event-type-filters');
        const entries = typeof events === 'object' && !Array.isArray(events)
            ? Object.entries(events).sort((a, b) => (parseInt(b[1], 10) || 0) - (parseInt(a[1], 10) || 0))
            : (Array.isArray(events) ? events.map((e) => [e.type || e.event_type, e.count]) : []);

        let eventFilter = 'all';
        function applyEventFilter() {
            renderEventTypeBars(evEl, entries, eventFilter);
        }

        if (filterEl && entries.length) {
            const chips = [
                { id: 'all', label: 'All' },
                { id: 'interactions', label: 'Interactions' },
                { id: 'click', label: 'Clicks' },
                { id: 'scroll', label: 'Scrolls' },
                { id: 'swipe', label: 'Swipes' },
                { id: 'pageview', label: 'Page views' },
            ];
            filterEl.innerHTML = chips.map((c) => `
                <button type="button" data-ev-filter="${c.id}" class="px-2.5 py-1 text-[11px] font-medium rounded-lg border transition-colors border-slate-200 text-slate-600 hover:bg-slate-50">${c.label}</button>`).join('');
            filterEl.querySelectorAll('[data-ev-filter]').forEach((btn) => {
                btn.addEventListener('click', () => {
                    eventFilter = btn.getAttribute('data-ev-filter') || 'all';
                    filterEl.querySelectorAll('[data-ev-filter]').forEach((b) => {
                        b.classList.remove('bg-brand-50', 'border-brand-200', 'text-brand-800');
                        b.classList.add('border-slate-200', 'text-slate-600');
                    });
                    btn.classList.add('bg-brand-50', 'border-brand-200', 'text-brand-800');
                    btn.classList.remove('border-slate-200', 'text-slate-600');
                    applyEventFilter();
                });
            });
            filterEl.querySelector('[data-ev-filter="all"]')?.classList.add('bg-brand-50', 'border-brand-200', 'text-brand-800');
            filterEl.querySelector('[data-ev-filter="all"]')?.classList.remove('border-slate-200', 'text-slate-600');
        }

        if (evEl) {
            if (entries.length) {
                applyEventFilter();
            } else {
                evEl.innerHTML = '<p class="text-xs text-slate-400">No events recorded.</p>';
            }
        }

        const rtData = rtRes.data || {};
        const rtEl = document.getElementById('realtime-events');
        if (rtEl) {
            const pagesViewed = rtData.pages_viewed || {};
            const rtEntries = typeof pagesViewed === 'object' && !Array.isArray(pagesViewed)
                ? Object.entries(pagesViewed).map(([url, count]) => ({ page_url: url, count }))
                : (Array.isArray(pagesViewed) ? pagesViewed : []);
            const rtByType = rtData.events_by_type || {};
            const rtTypeLines = Object.keys(rtByType).length
                ? `<div class="mb-3 text-[11px] text-slate-600"><span class="font-medium text-slate-700">Last window by type:</span> ${Object.entries(rtByType).slice(0, 8).map(([t, n]) => `${analyticsEscAttr(analyticsEventLabel(t))} ${n}`).join(' · ')}</div>`
                : '';
            const summary = `<div class="mb-2 text-xs text-slate-500">Active users: <strong>${rtData.active_users || 0}</strong> · Events: <strong>${rtData.events_count || 0}</strong> · Interaction events: <strong>${rtData.interaction_events ?? '—'}</strong></div>`;
            if (rtEntries.length || Object.keys(rtByType).length) {
                rtEl.innerHTML = summary + rtTypeLines + (rtEntries.length ? rtEntries.slice(0, 20).map((e) => `
                    <div class="flex items-center justify-between py-1.5 border-b border-slate-50 text-xs">
                        <span class="text-slate-600 truncate flex-1 mr-2">${analyticsEscAttr(e.page_url || '')}</span>
                        <span class="font-medium text-slate-800">${e.count || 0}</span>
                    </div>`).join('') : '<p class="text-xs text-slate-400 mt-2">No pageviews in this window — see type mix above.</p>');
            } else {
                rtEl.innerHTML = '<p class="text-xs text-slate-400">No recent activity.</p>';
            }
        }
    })();
}

function renderBarList(containerId, items, labelKey, valueKey, idKey, linkPrefix) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const arr = Array.isArray(items) ? items : [];
    if (!arr.length) { el.innerHTML = '<p class="text-xs text-slate-400">No data.</p>'; return; }
    const max = Math.max(...arr.map((i) => parseInt(i[valueKey], 10) || 0), 1);
    el.innerHTML = arr.slice(0, 10).map((item) => {
        const label = item[labelKey] || 'Unknown';
        const val = parseInt(item[valueKey], 10) || 0;
        const link = idKey && linkPrefix ? ` onclick="window.location='${linkPrefix}${item[idKey]}'" style="cursor:pointer"` : '';
        return `<div class="flex items-center gap-3 mb-2"${link}>
            <span class="text-xs text-slate-600 w-32 truncate" title="${analyticsEscAttr(label)}">${analyticsEscAttr(label)}</span>
            <div class="flex-1 h-4 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-indigo-400 rounded-full" style="width:${(val / max) * 100}%"></div></div>
            <span class="text-xs font-medium text-slate-800 w-12 text-right">${val}</span>
        </div>`;
    }).join('');
}

// ===== PER-BLOG ANALYTICS =====
if (typeof ANALYTICS_BLOG_ID !== 'undefined') {
    (async function () {
        const [blogRes, scrollRes, heatRes] = await Promise.all([
            API.get(`analytics/blogs/${ANALYTICS_BLOG_ID}`, null, { silent: true }),
            API.get(`analytics/scroll-depth/${ANALYTICS_BLOG_ID}`, null, { silent: true }),
            API.get(`analytics/heatmap/${ANALYTICS_BLOG_ID}`, null, { silent: true }),
        ]);

        const blog = blogRes.data || {};
        const titleEl = document.getElementById('blog-title');
        if (titleEl) {
            titleEl.textContent = blog.title || `Blog ${ANALYTICS_BLOG_ID}`;
        }

        document.getElementById('blog-analytics-kpi').innerHTML = [
            KpiCard('Pageviews', blog.pageviews || 0, 'solar:eye-linear', 'bg-blue-50 text-blue-600'),
            KpiCard('Clicks', blog.clicks || 0, 'solar:cursor-linear', 'bg-emerald-50 text-emerald-600'),
            KpiCard('Scroll events', blog.scroll_events || 0, 'solar:double-alt-arrow-down-linear', 'bg-cyan-50 text-cyan-700'),
            KpiCard('Swipes', blog.swipes || 0, 'solar:smartphone-2-linear', 'bg-violet-50 text-violet-700'),
            KpiCard('Visitors', blog.unique_visitors || 0, 'solar:users-group-rounded-linear', 'bg-amber-50 text-amber-600'),
            KpiCard('Avg time', blog.avg_time_on_page ? `${blog.avg_time_on_page}s` : '—', 'solar:clock-circle-linear', 'bg-indigo-50 text-indigo-600'),
        ].join('');

        const evBlog = document.getElementById('blog-events-by-type');
        if (evBlog) {
            const byType = blog.events_by_type && typeof blog.events_by_type === 'object' ? blog.events_by_type : {};
            const ent = Object.entries(byType).sort((a, b) => (parseInt(b[1], 10) || 0) - (parseInt(a[1], 10) || 0));
            renderEventTypeBars(evBlog, ent, 'all');
        }

        renderSwipeBars('blog-swipe-chart', blog.swipe_by_direction || {});

        renderScrollFunnel('scroll-depth', scrollRes.data || blog.scroll_depth_funnel || {});

        const vizId = 'click-heatmap-viz';
        const tblId = 'click-heatmap-table';
        if (document.getElementById(vizId) && document.getElementById(tblId)) {
            if (normalizeHeatmapPayload(heatRes.data).clicks.length > 0) {
                renderClickHeatmapPair(vizId, tblId, heatRes.data, { compact: false, maxRows: 80 });
            } else {
                document.getElementById(vizId).innerHTML = '<p class="text-xs text-slate-400">No click data recorded.</p>';
                document.getElementById(tblId).innerHTML = '';
            }
        }
    })();
}
