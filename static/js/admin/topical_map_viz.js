/**
 * Topical authority map — full-field visualization (pillar → clusters, calendar, support, extras, raw JSON).
 * Renders every top-level key; unknown structures appear in "Additional data" + raw JSON details.
 */
const TopicalMapViz = (function () {
    function esc(s) {
        if (s == null || s === undefined) return '';
        return String(s)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function fmtNum(n) {
        if (n == null || n === '') return '—';
        const x = Number(n);
        return Number.isFinite(x) ? x.toLocaleString() : esc(n);
    }

    /** @returns {{ weekNum: number, body: string, raw: string }[]} */
    function normalizeCalendar(entries) {
        if (!Array.isArray(entries)) return [];
        const parsed = entries.map((raw, idx) => {
            if (raw !== null && typeof raw === 'object') {
                const wn = raw.week ?? raw.week_number ?? raw.weekNum ?? idx + 1;
                const weekNum = parseInt(String(wn), 10) || idx + 1;
                const body =
                    raw.title ||
                    raw.article ||
                    raw.summary ||
                    raw.description ||
                    raw.task ||
                    JSON.stringify(raw);
                return { weekNum, body: String(body), raw: JSON.stringify(raw) };
            }
            const str = String(raw);
            let weekNum = idx + 1;
            let body = str.trim();
            const m = str.match(/^\s*week\s*(\d+)\s*[:\-–—]\s*(.+)$/i);
            if (m) {
                weekNum = parseInt(m[1], 10) || idx + 1;
                body = m[2].trim();
            }
            return { weekNum, body, raw: str };
        });
        parsed.sort((a, b) => a.weekNum - b.weekNum);
        return parsed;
    }

    const KNOWN_TOP = new Set([
        'pillar_pages',
        'support_articles',
        'total_articles_needed',
        'estimated_time_to_authority',
        'content_calendar_suggestion',
        'content_calendar',
        'error',
    ]);

    function pickCalendarArray(data) {
        const a = data.content_calendar_suggestion;
        const b = data.content_calendar;
        if (Array.isArray(a) && a.length) return a;
        if (Array.isArray(b) && b.length) return b;
        if (Array.isArray(a)) return a;
        if (Array.isArray(b)) return b;
        return [];
    }

    function extraTopLevelBlocks(data) {
        const keys = Object.keys(data).filter((k) => !KNOWN_TOP.has(k));
        if (!keys.length) return '';
        const rows = keys
            .map((k) => {
                const v = data[k];
                const display =
                    v !== null && typeof v === 'object'
                        ? `<pre class="text-[11px] text-slate-600 whitespace-pre-wrap break-all font-mono bg-white/60 rounded-lg p-2 mt-1 border border-slate-100">${esc(JSON.stringify(v, null, 2))}</pre>`
                        : `<span class="text-sm text-slate-700">${esc(v)}</span>`;
                return `<div class="border-b border-slate-100 pb-3 mb-3 last:border-0 last:pb-0 last:mb-0">
                    <div class="text-[10px] font-semibold uppercase tracking-wider text-slate-400">${esc(k)}</div>
                    ${display}
                </div>`;
            })
            .join('');
        return `<section class="rounded-2xl border border-slate-200/80 bg-white shadow-float p-5 mt-6">
            <h3 class="text-xs font-semibold uppercase tracking-widest text-slate-500 flex items-center gap-2">
                <iconify-icon icon="solar:database-linear" width="16" class="text-violet-500"></iconify-icon>
                Additional response fields
            </h3>
            <div class="mt-4">${rows}</div>
        </section>`;
    }

    function metaHeader(meta) {
        const parts = [];
        if (meta.topic) parts.push(`<span class="text-indigo-100/90">${esc(meta.topic)}</span>`);
        if (meta.location) parts.push(`<span class="text-indigo-200/80 text-sm"> · ${esc(meta.location)}</span>`);
        if (!parts.length) return '';
        return `<div class="text-sm font-medium text-white/95 mb-4 flex flex-wrap items-baseline gap-1">${parts.join('')}</div>`;
    }

    function statCard(label, value) {
        return `<div class="rounded-xl bg-white/10 backdrop-blur-sm border border-white/15 px-4 py-3 min-w-[140px]">
            <div class="text-[10px] uppercase tracking-wider text-indigo-200/90 font-medium">${esc(label)}</div>
            <div class="text-lg font-semibold text-white mt-0.5">${value}</div>
        </div>`;
    }

    function renderClusterRow(c, pi, ci) {
        const title = esc(c.title || 'Untitled cluster');
        const kw = esc(c.target_keyword || '');
        const wc = fmtNum(c.word_count);
        const anchor = esc(c.internal_link_to_pillar || '');
        const typ = esc(c.type || 'cluster');
        const extra = Object.keys(c || {})
            .filter((k) => !['title', 'target_keyword', 'type', 'word_count', 'internal_link_to_pillar'].includes(k))
            .map((k) => `${esc(k)}: ${esc(typeof c[k] === 'object' ? JSON.stringify(c[k]) : c[k])}`)
            .join(' · ');
        return `<div class="relative flex gap-3 group" data-cluster="${pi}-${ci}">
            <div class="flex flex-col items-center w-5 flex-shrink-0 pt-2">
                <span class="w-2.5 h-2.5 rounded-full bg-gradient-to-br from-violet-400 to-indigo-500 ring-4 ring-violet-100 shadow-sm"></span>
                <div class="w-px flex-1 min-h-[12px] bg-gradient-to-b from-violet-200 to-transparent mt-1"></div>
            </div>
            <div class="flex-1 rounded-xl border border-slate-200/90 bg-gradient-to-br from-white to-slate-50/90 p-4 shadow-subtle mb-2 hover:border-violet-200/80 transition-colors">
                <div class="flex flex-wrap items-start justify-between gap-2">
                    <div>
                        <span class="text-[10px] font-semibold uppercase tracking-wider text-violet-600">${typ}</span>
                        <h5 class="text-sm font-semibold text-slate-900 mt-0.5 leading-snug">${title}</h5>
                    </div>
                    <span class="text-[11px] font-mono text-slate-500 bg-slate-100 px-2 py-0.5 rounded-md">${wc} words</span>
                </div>
                <p class="text-xs text-slate-600 mt-2"><span class="text-slate-400 font-medium">Keyword:</span> ${kw || '—'}</p>
                <p class="text-xs text-slate-600 mt-1"><span class="text-slate-400 font-medium">Link to pillar:</span> ${anchor ? `<span class="text-violet-700 font-medium">${anchor}</span>` : '—'}</p>
                ${extra ? `<p class="text-[10px] text-slate-500 mt-2 border-t border-slate-100 pt-2">${extra}</p>` : ''}
            </div>
        </div>`;
    }

    function renderPillar(p, pi) {
        const clusters = Array.isArray(p.cluster_articles) ? p.cluster_articles : [];
        const title = esc(p.title || 'Pillar');
        const kw = esc(p.target_keyword || '');
        const wc = fmtNum(p.word_count);
        const typ = esc(p.type || 'pillar');
        const pillarExtras = Object.keys(p || {})
            .filter((k) => !['title', 'target_keyword', 'type', 'word_count', 'cluster_articles'].includes(k))
            .map((k) => `${esc(k)}: ${esc(typeof p[k] === 'object' ? JSON.stringify(p[k]) : p[k])}`)
            .join(' · ');
        const clusterHtml = clusters.length
            ? clusters.map((c, ci) => renderClusterRow(c, pi, ci)).join('')
            : `<p class="text-xs text-slate-500 italic pl-8">No cluster articles in this pillar.</p>`;

        return `<article class="rounded-2xl border border-slate-200/80 bg-white shadow-float overflow-hidden">
            <div class="relative px-6 py-5 bg-gradient-to-br from-slate-900 via-indigo-950 to-violet-950 text-white">
                <div class="absolute inset-0 opacity-[0.07] pointer-events-none" style="background-image:url('data:image/svg+xml,%3Csvg width=\'60\' height=\'60\' viewBox=\'0 0 60 60\' xmlns=\'http://www.w3.org/2000/svg\'%3E%3Cg fill=\'none\' fill-rule=\'evenodd\'%3E%3Cg fill=\'%23ffffff\' fill-opacity=\'1\'%3E%3Cpath d=\'M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z\'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E');"></div>
                <div class="relative flex flex-wrap items-start justify-between gap-3">
                    <div>
                        <span class="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-widest text-amber-300/95">${typ}</span>
                        <h4 class="text-xl font-semibold tracking-tight mt-1 font-serif">${title}</h4>
                        <p class="text-sm text-indigo-200/90 mt-2"><span class="text-indigo-300/80">Target keyword:</span> ${kw || '—'}</p>
                    </div>
                    <div class="rounded-lg bg-white/10 border border-white/20 px-3 py-2 text-right">
                        <div class="text-[10px] uppercase text-indigo-200/80 tracking-wide">Pillar length</div>
                        <div class="text-lg font-semibold">${wc}</div>
                        <div class="text-[10px] text-indigo-200/70">words</div>
                    </div>
                </div>
                ${pillarExtras ? `<p class="relative text-[10px] text-indigo-200/80 mt-3 pt-3 border-t border-white/10">${pillarExtras}</p>` : ''}
            </div>
            <div class="px-4 py-5 bg-slate-50/50">
                <div class="text-[10px] font-semibold uppercase tracking-widest text-slate-400 mb-3 pl-8">Cluster articles (${clusters.length})</div>
                <div class="space-y-0">${clusterHtml}</div>
            </div>
        </article>`;
    }

    function renderSupportCard(s, i) {
        const title = esc(s.title || `Support ${i + 1}`);
        const kw = esc(s.target_keyword || '');
        const typ = esc(s.type || 'support');
        const linksTo = esc(s.links_to || '');
        const extra = Object.keys(s || {})
            .filter((k) => !['title', 'target_keyword', 'type', 'links_to'].includes(k))
            .map((k) => `${esc(k)}: ${esc(typeof s[k] === 'object' ? JSON.stringify(s[k]) : s[k])}`)
            .join(' · ');
        return `<div class="rounded-xl border border-emerald-200/60 bg-gradient-to-br from-emerald-50/80 to-white p-4 shadow-subtle hover:shadow-md transition-shadow">
            <span class="text-[10px] font-bold uppercase tracking-wider text-emerald-700">${typ}</span>
            <h5 class="text-sm font-semibold text-slate-900 mt-1 leading-snug">${title}</h5>
            <p class="text-xs text-slate-600 mt-2"><span class="text-slate-400">Keyword:</span> ${kw || '—'}</p>
            <p class="text-xs text-slate-600 mt-1"><span class="text-slate-400">Links to pillar:</span> ${linksTo ? `<span class="text-emerald-800 font-medium">${linksTo}</span>` : '—'}</p>
            ${extra ? `<p class="text-[10px] text-slate-500 mt-2">${extra}</p>` : ''}
        </div>`;
    }

    function renderCalendar(cal) {
        const items = normalizeCalendar(cal);
        if (!items.length) {
            return `<p class="text-sm text-slate-500 italic">No content calendar entries returned.</p>`;
        }
        return `<div class="flex gap-4 overflow-x-auto pb-2 snap-x snap-mandatory scrollbar-thin" style="scrollbar-width:thin;">
            ${items
                .map(
                    (w) => `<div class="snap-start flex-shrink-0 w-[min(100%,260px)] rounded-2xl border border-amber-200/70 bg-gradient-to-b from-amber-50/90 to-white p-4 shadow-subtle">
                <div class="flex items-center justify-between gap-2 mb-2">
                    <span class="text-[10px] font-bold uppercase tracking-widest text-amber-800/90">Week ${w.weekNum}</span>
                    <iconify-icon icon="solar:calendar-mark-linear" width="18" class="text-amber-600/80"></iconify-icon>
                </div>
                <p class="text-sm text-slate-800 leading-relaxed font-medium">${esc(w.body)}</p>
                <p class="text-[10px] text-slate-400 mt-3 font-mono break-all border-t border-amber-100/80 pt-2">Raw: ${esc(w.raw)}</p>
            </div>`,
                )
                .join('')}
        </div>`;
    }

    function render(data, meta = {}) {
        if (data == null) {
            return `<div class="text-sm text-rose-600">No topical map data.</div>`;
        }
        if (typeof data !== 'object') {
            return `<div class="text-sm text-slate-600">${esc(String(data))}</div>`;
        }
        if (data.error) {
            return `<div class="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">${esc(data.error)}</div>`;
        }

        const pillars = Array.isArray(data.pillar_pages) ? data.pillar_pages : [];
        const support = Array.isArray(data.support_articles) ? data.support_articles : [];
        const cal = pickCalendarArray(data);
        const total = data.total_articles_needed;
        const eta = data.estimated_time_to_authority;

        const totalStr = total != null && total !== '' ? esc(String(total)) : '—';
        const etaStr = eta != null && eta !== '' ? esc(String(eta)) : '—';

        const pillarsHtml = pillars.length
            ? `<div class="grid gap-6 lg:grid-cols-1">${pillars.map((p, i) => renderPillar(p, i)).join('')}</div>`
            : `<p class="text-sm text-slate-500 italic">No pillar pages in this map.</p>`;

        const supportHtml = support.length
            ? `<div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">${support.map((s, i) => renderSupportCard(s, i)).join('')}</div>`
            : `<p class="text-sm text-slate-500 italic">No support articles in this map.</p>`;

        const rawJson = esc(JSON.stringify(data, null, 2));

        return `<div class="topical-map-viz space-y-6 text-left">
            <header class="rounded-2xl overflow-hidden border border-indigo-200/60 shadow-float bg-gradient-to-br from-indigo-600 via-violet-600 to-indigo-800 p-6 md:p-8">
                ${metaHeader(meta)}
                <div class="flex flex-wrap items-center gap-2 mb-5">
                    <h2 class="text-2xl md:text-3xl font-semibold tracking-tight text-white font-serif">Topical authority map</h2>
                    <span class="text-[10px] font-semibold uppercase tracking-widest bg-white/15 text-white/95 px-2 py-1 rounded-md border border-white/20">Full view</span>
                </div>
                <div class="flex flex-wrap gap-3">
                    ${statCard('Articles planned (total)', totalStr)}
                    ${statCard('Est. time to authority', etaStr)}
                    ${statCard('Pillars', String(pillars.length))}
                    ${statCard('Support pieces', String(support.length))}
                    ${statCard('Calendar rows', String(cal.length))}
                </div>
            </header>

            <section class="rounded-2xl border border-slate-200/80 bg-white shadow-float p-5 md:p-6">
                <h3 class="text-xs font-semibold uppercase tracking-widest text-slate-500 flex items-center gap-2 mb-4">
                    <iconify-icon icon="solar:calendar-minimalistic-linear" width="18" class="text-amber-500"></iconify-icon>
                    Content calendar <span class="text-slate-400 font-normal normal-case">(week by week, raw line preserved)</span>
                </h3>
                ${renderCalendar(Array.isArray(cal) ? cal : [])}
            </section>

            <section class="rounded-2xl border border-slate-200/80 bg-white shadow-float p-5 md:p-6">
                <h3 class="text-xs font-semibold uppercase tracking-widest text-slate-500 flex items-center gap-2 mb-4">
                    <iconify-icon icon="solar:graph-new-up-linear" width="18" class="text-indigo-500"></iconify-icon>
                    Pillar → cluster flow
                </h3>
                ${pillarsHtml}
            </section>

            <section class="rounded-2xl border border-slate-200/80 bg-white shadow-float p-5 md:p-6">
                <h3 class="text-xs font-semibold uppercase tracking-widest text-slate-500 flex items-center gap-2 mb-4">
                    <iconify-icon icon="solar:layers-minimalistic-linear" width="18" class="text-emerald-600"></iconify-icon>
                    Support articles
                </h3>
                ${supportHtml}
            </section>

            ${extraTopLevelBlocks(data)}

            <details class="group rounded-2xl border border-slate-200 bg-slate-50/80 overflow-hidden shadow-subtle">
                <summary class="cursor-pointer select-none px-5 py-3 text-xs font-semibold uppercase tracking-widest text-slate-500 flex items-center justify-between hover:bg-slate-100/80 transition-colors">
                    <span class="flex items-center gap-2">
                        <iconify-icon icon="solar:code-square-linear" width="16"></iconify-icon>
                        Complete JSON (nothing omitted)
                    </span>
                    <iconify-icon icon="solar:alt-arrow-down-linear" width="16" class="text-slate-400 group-open:rotate-180 transition-transform"></iconify-icon>
                </summary>
                <div class="px-4 pb-4 max-h-[min(70vh,560px)] overflow-auto border-t border-slate-200 bg-white">
                    <pre class="text-[11px] leading-relaxed text-slate-700 font-mono p-3 whitespace-pre-wrap break-words">${rawJson}</pre>
                </div>
            </details>
        </div>`;
    }

    return { render, esc };
})();
