/**
 * Blog Editor – 3-panel editor with SEO assistant, auto-save, AI actions.
 * Human-in-the-loop: All AI actions show previews before applying changes.
 */
(async function () {
    if (typeof BLOG_ID === 'undefined') return;

    let blog = {};
    let isDirty = false;
    let autoSaveTimer = null;

    // Load blog
    const res = await API.get(`blogs/${BLOG_ID}`);
    if (!res.ok) { Toast.error('Failed to load blog'); return; }
    blog = res.data || {};

    // Populate editor
    const titleEl = document.getElementById('editor-title');
    const metaTitleEl = document.getElementById('editor-meta-title');
    const metaDescEl = document.getElementById('editor-meta-desc');
    const contentEl = document.getElementById('editor-content');
    const imageAltEl = document.getElementById('editor-image-alt');
    let featuredImageUrl = String(blog.featured_image || '').trim();

    titleEl.value = blog.title || '';
    metaTitleEl.value = blog.meta_title || '';
    metaDescEl.value = blog.meta_description || '';
    contentEl.innerHTML = blog.content_html || '<p>Start writing your blog content...</p>';
    if (imageAltEl) imageAltEl.value = blog.image_alt_text || '';

    updateOutline();
    updateWordCount();
    updateFeaturedPreview();
    updateChecklist();
    updatePublishButton();
    document.getElementById('autosave-status').textContent = 'Loaded';

    // ─── Auto-save ───
    function markDirty() {
        isDirty = true;
        document.getElementById('autosave-status').textContent = 'Unsaved changes';
        clearTimeout(autoSaveTimer);
        autoSaveTimer = setTimeout(autoSave, 3000);
    }

    async function autoSave() {
        if (!isDirty) return;
        document.getElementById('autosave-status').textContent = 'Saving...';
        const data = {
            title: titleEl.value,
            meta_title: metaTitleEl.value,
            meta_description: metaDescEl.value,
            content_html: contentEl.innerHTML,
            featured_image: featuredImageUrl,
            image_alt_text: imageAltEl ? imageAltEl.value : '',
        };
        const r = await API.put(`blogs/${BLOG_ID}`, data, { silent: true });
        if (r.ok) {
            isDirty = false;
            blog = { ...blog, ...data, ...(r.data || {}) };
            document.getElementById('autosave-status').textContent = 'Saved';
            updateOutline();
            updateWordCount();
            updateChecklist();
        } else {
            document.getElementById('autosave-status').textContent = 'Save failed';
        }
    }

    titleEl.addEventListener('input', markDirty);
    metaTitleEl.addEventListener('input', markDirty);
    metaDescEl.addEventListener('input', markDirty);
    if (imageAltEl) imageAltEl.addEventListener('input', markDirty);
    contentEl.addEventListener('input', () => { markDirty(); updateOutline(); updateWordCount(); });

    // ─── Helpers ───
    function updateOutline() {
        const el = document.getElementById('outline-list');
        if (!el) return;
        const headings = contentEl.querySelectorAll('h1,h2,h3,h4,h5');
        if (headings.length === 0) {
            el.innerHTML = `<div class="flex flex-col items-center justify-center py-6 text-center">
                <iconify-icon icon="solar:document-text-linear" width="28" class="text-slate-200 mb-2"></iconify-icon>
                <p class="text-[11px] text-slate-400">No headings yet</p>
                <p class="text-[10px] text-slate-300 mt-0.5">Add H1-H4 tags to see structure</p>
            </div>`;
            return;
        }
        const tagColors = { H1: 'brand', H2: 'indigo', H3: 'slate', H4: 'slate', H5: 'slate' };
        const tagDots = { H1: 'w-2 h-2 rounded-full', H2: 'w-1.5 h-1.5 rounded-full', H3: 'w-1 h-1 rounded-full', H4: 'w-0.5 h-0.5 rounded-full', H5: 'w-0.5 h-0.5 rounded-full' };
        el.innerHTML = Array.from(headings).map((h, i) => {
            const level = parseInt(h.tagName[1]);
            const indent = (level - 1) * 14;
            const color = tagColors[h.tagName] || 'slate';
            const dot = tagDots[h.tagName] || 'w-1 h-1 rounded-full';
            const weight = level <= 2 ? 'font-medium' : '';
            const opacity = level >= 4 ? 'opacity-60' : '';
            const text = h.textContent.trim();
            return `<div class="group flex items-start gap-2 py-1.5 px-2 -mx-2 rounded-lg hover:bg-slate-50 cursor-pointer transition-colors ${opacity}" style="padding-left:${indent + 8}px" data-outline-idx="${i}" title="${text}">
                <div class="${dot} bg-${color}-400 flex-shrink-0 mt-[6px]"></div>
                <div class="flex-1 min-w-0">
                    <span class="text-[11px] text-slate-600 group-hover:text-brand-600 ${weight} line-clamp-2 leading-tight">${text}</span>
                    <span class="text-[9px] text-slate-300 ml-1">${h.tagName}</span>
                </div>
            </div>`;
        }).join('');
        // Click to scroll to heading in editor
        el.querySelectorAll('[data-outline-idx]').forEach(item => {
            item.addEventListener('click', () => {
                const idx = parseInt(item.dataset.outlineIdx);
                const target = contentEl.querySelectorAll('h1,h2,h3,h4,h5')[idx];
                if (target) target.scrollIntoView({ behavior: 'smooth', block: 'center' });
            });
        });
    }

    function updateWordCount() {
        const text = contentEl.innerText || '';
        const words = text.trim().split(/\s+/).filter(Boolean).length;
        const el = document.getElementById('word-count');
        if (el) el.textContent = words.toLocaleString();
        const rtEl = document.getElementById('reading-time');
        if (rtEl) {
            const minutes = Math.max(1, Math.ceil(words / 200));
            rtEl.textContent = `${minutes} min read`;
        }
    }

    function updateChecklist() {
        const el = document.getElementById('checklist');
        if (!el) return;
        const checks = [
            { label: 'Title set', done: !!titleEl.value },
            { label: 'Meta title', done: !!metaTitleEl.value },
            { label: 'Meta description', done: !!metaDescEl.value },
            { label: 'Featured image', done: !!featuredImageUrl },
            { label: 'Image alt text', done: !!(imageAltEl && imageAltEl.value.trim()) },
            { label: 'Content > 300 words', done: (contentEl.innerText?.split(/\s+/).length || 0) > 300 },
            { label: 'Has FAQs', done: !!(blog.faq_json && blog.faq_json.length > 2) },
            { label: 'Has Schema', done: !!(blog.schema_json && blog.schema_json.length > 2) },
        ];
        el.innerHTML = checks.map(c => `
            <div class="flex items-center gap-2">
                <iconify-icon icon="${c.done ? 'solar:check-circle-bold' : 'solar:close-circle-linear'}" class="${c.done ? 'text-emerald-500' : 'text-slate-300'}" width="14"></iconify-icon>
                <span class="${c.done ? 'text-slate-700' : 'text-slate-400'}">${c.label}</span>
            </div>`).join('');
    }

    function updatePublishButton() {
        const btn = document.getElementById('btn-publish');
        if (blog.status === 'published') {
            btn.textContent = 'Unpublish';
            btn.className = 'px-3 py-1.5 text-xs bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg font-medium';
        } else {
            btn.textContent = 'Publish';
            btn.className = 'px-3 py-1.5 text-xs bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg font-medium shadow-sm';
        }
    }

    function escHtml(s) { return (s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
    function escAttr(s) { return escHtml(s); }

    function updateFeaturedPreview() {
        const img = document.getElementById('editor-featured-preview');
        const ph = document.getElementById('editor-featured-placeholder');
        if (!img || !ph) return;
        if (featuredImageUrl) {
            img.src = featuredImageUrl;
            img.classList.remove('hidden');
            ph.classList.add('hidden');
            img.alt = (imageAltEl && imageAltEl.value.trim()) || 'Featured image preview';
        } else {
            img.removeAttribute('src');
            img.classList.add('hidden');
            ph.classList.remove('hidden');
        }
    }

    function sanitizeWebUrl(raw) {
        const u = (raw || '').trim();
        if (!u) return '';
        if (/^https?:\/\//i.test(u)) return u;
        return '';
    }

    function extractYoutubeId(input) {
        const s = (input || '').trim();
        const m = s.match(/(?:youtu\.be\/|youtube\.com\/(?:embed\/|watch\?v=))([a-zA-Z0-9_-]{11})/);
        if (m) return m[1];
        if (/^[a-zA-Z0-9_-]{11}$/.test(s)) return s;
        return null;
    }

    function insertHtmlAtCursor(html) {
        contentEl.focus();
        const sel = window.getSelection();
        if (!sel || sel.rangeCount === 0 || !contentEl.contains(sel.anchorNode)) {
            contentEl.insertAdjacentHTML('beforeend', html);
        } else {
            const range = sel.getRangeAt(0);
            range.deleteContents();
            const frag = range.createContextualFragment(String(html).trim());
            range.insertNode(frag);
            range.collapse(false);
            sel.removeAllRanges();
            sel.addRange(range);
        }
        markDirty();
        updateOutline();
        updateWordCount();
    }

    document.getElementById('editor-featured-upload-btn')?.addEventListener('click', () => {
        document.getElementById('editor-featured-file')?.click();
    });
    document.getElementById('editor-featured-file')?.addEventListener('change', async (e) => {
        const f = e.target.files && e.target.files[0];
        e.target.value = '';
        if (!f) return;
        const fd = new FormData();
        fd.append('file', f);
        Toast.info('Uploading…');
        const r = await API.postForm(`blogs/${BLOG_ID}/upload-image`, fd);
        if (r.ok && r.data && r.data.url) {
            featuredImageUrl = r.data.url;
            updateFeaturedPreview();
            markDirty();
            Toast.success('Image uploaded');
        }
    });
    document.getElementById('editor-featured-url-btn')?.addEventListener('click', () => {
        Modal.show('Featured image URL', `
            <p class="text-xs text-slate-500 mb-3">Use a direct <code class="text-slate-700">https://</code> link to an image (CDN or your host).</p>
            <label class="block text-xs font-medium text-slate-700 mb-1">Image URL</label>
            <input id="feat-url-input" type="url" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" placeholder="https://example.com/banner.jpg">`, {
            width: 'max-w-md',
            footer: `
                <button type="button" onclick="Modal.hide()" class="px-4 py-2 text-sm font-medium text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button type="button" id="feat-url-save" class="px-4 py-2 text-sm font-medium bg-brand-600 text-white rounded-lg shadow-sm">Save</button>`,
        });
        const fin = document.getElementById('feat-url-input');
        if (fin) fin.value = featuredImageUrl;
        document.getElementById('feat-url-save')?.addEventListener('click', () => {
            const v = sanitizeWebUrl(document.getElementById('feat-url-input')?.value || '');
            if (!v) { Toast.error('Enter a valid https image URL'); return; }
            featuredImageUrl = v;
            updateFeaturedPreview();
            markDirty();
            Modal.hide();
        });
    });
    document.getElementById('editor-featured-clear')?.addEventListener('click', () => {
        featuredImageUrl = '';
        if (imageAltEl) imageAltEl.value = '';
        updateFeaturedPreview();
        markDirty();
    });

    document.getElementById('editor-insert-link')?.addEventListener('click', () => {
        Modal.show('Insert link', `
            <div class="space-y-3 text-left">
                <div>
                    <label class="block text-xs font-medium text-slate-700 mb-1">URL</label>
                    <input id="ins-link-href" type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" placeholder="https://… or mailto:…">
                </div>
                <div>
                    <label class="block text-xs font-medium text-slate-700 mb-1">Link text</label>
                    <input id="ins-link-text" type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" placeholder="Visible label">
                </div>
            </div>`, {
            width: 'max-w-md',
            footer: `
                <button type="button" onclick="Modal.hide()" class="px-4 py-2 text-sm font-medium text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button type="button" id="ins-link-go" class="px-4 py-2 text-sm font-medium bg-brand-600 text-white rounded-lg shadow-sm">Insert</button>`,
        });
        document.getElementById('ins-link-go')?.addEventListener('click', () => {
            const raw = (document.getElementById('ins-link-href')?.value || '').trim();
            let href = sanitizeWebUrl(raw);
            if (!href && /^mailto:/i.test(raw)) href = raw.split('?', 1)[0];
            const text = (document.getElementById('ins-link-text')?.value || '').trim() || href;
            if (!href) { Toast.error('Enter a valid http(s) or mailto: URL'); return; }
            insertHtmlAtCursor(`<a href="${escAttr(href)}">${escHtml(text)}</a>`);
            Modal.hide();
        });
    });

    document.getElementById('editor-insert-image')?.addEventListener('click', () => {
        Modal.show('Insert image', `
            <p class="text-xs text-slate-500 mb-3">Use <code class="text-slate-700">https://</code> image URLs, or upload a file (stored on this server) and we will fill the URL for you.</p>
            <div class="space-y-3 text-left">
                <div>
                    <label class="block text-xs font-medium text-slate-700 mb-1">Image URL</label>
                    <input id="ins-img-src" type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" placeholder="https://…">
                </div>
                <div>
                    <label class="block text-xs font-medium text-slate-700 mb-1">Upload file</label>
                    <input type="file" id="ins-img-file" accept="image/jpeg,image/png,image/gif,image/webp,.jpg,.jpeg,.png,.gif,.webp" class="block w-full text-xs text-slate-600 file:mr-2 file:py-1 file:px-2 file:rounded file:border-0 file:bg-slate-100 file:text-slate-700">
                </div>
                <div>
                    <label class="block text-xs font-medium text-slate-700 mb-1">Alt text</label>
                    <input id="ins-img-alt" type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" placeholder="Describe the image">
                </div>
            </div>`, {
            width: 'max-w-md',
            footer: `
                <button type="button" onclick="Modal.hide()" class="px-4 py-2 text-sm font-medium text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button type="button" id="ins-img-go" class="px-4 py-2 text-sm font-medium bg-brand-600 text-white rounded-lg shadow-sm">Insert</button>`,
        });
        document.getElementById('ins-img-file')?.addEventListener('change', async (ev) => {
            const fi = ev.target.files && ev.target.files[0];
            ev.target.value = '';
            if (!fi) return;
            const fd = new FormData();
            fd.append('file', fi);
            Toast.info('Uploading…');
            const r = await API.postForm(`blogs/${BLOG_ID}/upload-image`, fd);
            if (r.ok && r.data && r.data.url) {
                const srcIn = document.getElementById('ins-img-src');
                if (srcIn) srcIn.value = r.data.url;
                Toast.success('URL filled — add alt text, then Insert');
            }
        });
        document.getElementById('ins-img-go')?.addEventListener('click', () => {
            const src = sanitizeWebUrl(document.getElementById('ins-img-src')?.value || '');
            const alt = (document.getElementById('ins-img-alt')?.value || '').trim();
            if (!src) { Toast.error('Enter a valid https image URL'); return; }
            if (!alt) { Toast.error('Alt text is required for accessibility'); return; }
            insertHtmlAtCursor(`<figure class="my-4"><img src="${escAttr(src)}" alt="${escHtml(alt)}" class="rounded-lg max-w-full h-auto" loading="lazy" /></figure>`);
            Modal.hide();
        });
    });

    document.getElementById('editor-insert-youtube')?.addEventListener('click', () => {
        Modal.show('Embed YouTube', `
            <p class="text-xs text-slate-500 mb-3">Paste a YouTube watch URL, youtu.be link, or the 11-character video ID.</p>
            <label class="block text-xs font-medium text-slate-700 mb-1">URL or video ID</label>
            <input id="ins-yt-id" type="text" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg" placeholder="https://www.youtube.com/watch?v=…">`, {
            width: 'max-w-md',
            footer: `
                <button type="button" onclick="Modal.hide()" class="px-4 py-2 text-sm font-medium text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button type="button" id="ins-yt-go" class="px-4 py-2 text-sm font-medium bg-brand-600 text-white rounded-lg shadow-sm">Insert embed</button>`,
        });
        document.getElementById('ins-yt-go')?.addEventListener('click', () => {
            const id = extractYoutubeId(document.getElementById('ins-yt-id')?.value || '');
            if (!id) { Toast.error('Could not read a YouTube video ID from that input'); return; }
            insertHtmlAtCursor(
                `<div class="my-6 aspect-video max-w-full rounded-lg overflow-hidden border border-slate-200 bg-black/5">`
                + `<iframe class="w-full h-full min-h-[220px]" src="https://www.youtube-nocookie.com/embed/${escAttr(id)}" title="YouTube video" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen loading="lazy"></iframe>`
                + `</div>`,
            );
            Modal.hide();
        });
    });

    /** Reload blog from server (e.g. after server-side HTML mutation like auto-link). */
    async function syncEditorFromServer(statusMsg) {
        const r = await API.get(`blogs/${BLOG_ID}`, null, { silent: true });
        if (!r.ok || !r.data) return;
        blog = { ...blog, ...r.data };
        contentEl.innerHTML = blog.content_html || contentEl.innerHTML;
        featuredImageUrl = String(blog.featured_image || '').trim();
        if (imageAltEl) imageAltEl.value = blog.image_alt_text || '';
        updateFeaturedPreview();
        updateOutline();
        updateWordCount();
        updateChecklist();
        isDirty = false;
        const st = document.getElementById('autosave-status');
        if (st) st.textContent = statusMsg || 'Saved';
    }

    // helper: build a custom-prompt textarea
    function customPromptField(placeholder) {
        return `<div>
            <label class="block text-xs font-medium text-slate-700 mb-1.5">Custom Instructions for AI <span class="text-slate-400">(optional)</span></label>
            <textarea id="ai-custom-prompt" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500" rows="3" placeholder="${escHtml(placeholder)}"></textarea>
        </div>`;
    }

    // ─── Publish ───
    document.getElementById('btn-publish').addEventListener('click', async () => {
        await autoSave();
        const action = blog.status === 'published' ? 'unpublish' : 'publish';
        if (action === 'unpublish') {
            const r = await API.post(`blogs/${BLOG_ID}/${action}`);
            if (r.ok) { blog.status = 'draft'; updatePublishButton(); Toast.success('Blog unpublished!'); }
            return;
        }
        let r = await API.post(`blogs/${BLOG_ID}/publish`, {});
        if (r.status === 409 && r.data?.blocked && (r.data?.broken_links || []).length) {
            const lines = (r.data.broken_links || []).map((b) => `${escHtml(b.path || '')} — ${escHtml(b.reason || '')}`).join('<br/>');
            ConfirmDialog.show(
                `These links in the article body are not valid public routes (they would 404):<br/><br/>${lines}<br/><br/>Publish anyway?`,
                async () => {
                    const r2 = await API.post(`blogs/${BLOG_ID}/publish`, { force: true });
                    if (r2.ok) {
                        blog.status = 'published';
                        updatePublishButton();
                        Toast.success('Blog published (forced).');
                    } else {
                        Toast.error(r2.data?.error || r2.error || 'Publish failed');
                    }
                },
                { title: 'Dead links in content', confirmText: 'Publish anyway', danger: true },
            );
            return;
        }
        if (r.ok) {
            blog.status = 'published';
            updatePublishButton();
            Toast.success('Blog published!');
        } else if (r.status === 409) {
            Toast.error(r.data?.message || 'Publish blocked');
        }
    });

    // ─── Preview (draft-safe: public /brand/slug only resolves published posts) ───
    document.getElementById('btn-preview')?.addEventListener('click', async () => {
        await autoSave();
        window.open(`/admin/blogs/${BLOG_ID}/preview`, '_blank');
    });

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // ✨ OPTIMIZE — Preview + Custom Prompt
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    document.getElementById('btn-optimize').addEventListener('click', async () => {
        await autoSave();
        Modal.show('Optimize Blog with AI', `
            <div class="space-y-4">
                ${customPromptField('e.g. Improve keyword density, add more H2 subheadings, make the intro more engaging...')}
                <div id="optimize-preview" class="hidden">
                    <div class="flex items-center justify-between mb-2">
                        <h4 class="text-xs font-semibold text-slate-700">AI Optimized Preview</h4>
                        <span id="optimize-score-change" class="text-xs"></span>
                    </div>
                    <div id="optimize-preview-content" class="text-xs bg-slate-50 border border-slate-200 p-4 rounded-lg max-h-72 overflow-auto prose prose-slate prose-xs max-w-none"></div>
                </div>
            </div>`, {
            width: 'max-w-3xl',
            footer: `
                <button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button id="preview-optimize-btn" class="px-4 py-2 text-sm font-medium bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-lg hover:bg-indigo-100 flex items-center gap-2"><iconify-icon icon="solar:eye-linear" width="16"></iconify-icon>Preview Changes</button>
                <button id="apply-optimize-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm hidden flex items-center gap-2"><iconify-icon icon="solar:check-circle-linear" width="16"></iconify-icon>Apply Changes</button>`,
        });

        let previewedHtml = null;

        document.getElementById('preview-optimize-btn').addEventListener('click', async () => {
            const prompt = document.getElementById('ai-custom-prompt').value;
            const btn = document.getElementById('preview-optimize-btn');
            btn.disabled = true;
            btn.innerHTML = '<iconify-icon icon="solar:refresh-linear" width="16" class="animate-spin"></iconify-icon>Generating...';
            const r = await API.post(`blogs/${BLOG_ID}/optimize`, { custom_prompt: prompt, preview: true });
            btn.disabled = false;
            btn.innerHTML = '<iconify-icon icon="solar:eye-linear" width="16"></iconify-icon>Preview Changes';
            if (r.ok && r.data) {
                previewedHtml = r.data.optimized_html;
                document.getElementById('optimize-preview').classList.remove('hidden');
                document.getElementById('optimize-preview-content').innerHTML = previewedHtml;
                const oldScore = r.data.old_score?.score || 0;
                document.getElementById('optimize-score-change').innerHTML = `<span class="text-slate-400">Current score: ${oldScore}</span>`;
                document.getElementById('apply-optimize-btn').classList.remove('hidden');
            }
        });

        document.getElementById('apply-optimize-btn').addEventListener('click', async () => {
            if (!previewedHtml) { Toast.error('No preview to apply'); return; }
            const btn = document.getElementById('apply-optimize-btn');
            btn.disabled = true;
            btn.innerHTML = '<iconify-icon icon="solar:refresh-linear" width="16" class="animate-spin"></iconify-icon>Applying...';
            const r = await API.post(`blogs/${BLOG_ID}/apply-content`, { content_html: previewedHtml });
            if (r.ok) {
                Toast.success(`Blog optimized! New SEO score: ${r.data?.seo_score?.score || 'N/A'}`);
                Modal.hide();
                location.reload();
            }
        });
    });

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // ✨ REWRITE — Style + Custom Prompt + Preview
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    document.getElementById('btn-rewrite').addEventListener('click', async () => {
        await autoSave();
        Modal.show('Rewrite Blog with AI', `
            <div class="space-y-4">
                <div>
                    <label class="block text-xs font-medium text-slate-700 mb-1.5">Rewrite Style</label>
                    <select id="rewrite-style" class="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20">
                        <option value="improve">Improve (better readability &amp; engagement)</option>
                        <option value="simplify">Simplify (easier language)</option>
                        <option value="professional">Professional (formal tone)</option>
                        <option value="casual">Casual (conversational tone)</option>
                        <option value="unique">Unique (completely rephrase)</option>
                    </select>
                </div>
                ${customPromptField('e.g. Make it sound more local to Dubai, add humor, include more statistics...')}
                <div id="rewrite-preview" class="hidden">
                    <h4 class="text-xs font-semibold text-slate-700 mb-2">AI Rewritten Preview</h4>
                    <div id="rewrite-preview-content" class="text-xs bg-slate-50 border border-slate-200 p-4 rounded-lg max-h-72 overflow-auto prose prose-slate prose-xs max-w-none"></div>
                </div>
            </div>`, {
            width: 'max-w-3xl',
            footer: `
                <button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button id="preview-rewrite-btn" class="px-4 py-2 text-sm font-medium bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-lg hover:bg-indigo-100 flex items-center gap-2"><iconify-icon icon="solar:eye-linear" width="16"></iconify-icon>Preview Rewrite</button>
                <button id="apply-rewrite-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm hidden flex items-center gap-2"><iconify-icon icon="solar:check-circle-linear" width="16"></iconify-icon>Apply Rewrite</button>`,
        });

        let rewrittenHtml = null;

        document.getElementById('preview-rewrite-btn').addEventListener('click', async () => {
            const style = document.getElementById('rewrite-style').value;
            const prompt = document.getElementById('ai-custom-prompt').value;
            const btn = document.getElementById('preview-rewrite-btn');
            btn.disabled = true;
            btn.innerHTML = '<iconify-icon icon="solar:refresh-linear" width="16" class="animate-spin"></iconify-icon>Generating...';
            const r = await API.post(`blogs/${BLOG_ID}/rewrite`, { style, custom_prompt: prompt, preview: true });
            btn.disabled = false;
            btn.innerHTML = '<iconify-icon icon="solar:eye-linear" width="16"></iconify-icon>Preview Rewrite';
            if (r.ok && r.data) {
                rewrittenHtml = r.data.rewritten_html;
                document.getElementById('rewrite-preview').classList.remove('hidden');
                document.getElementById('rewrite-preview-content').innerHTML = rewrittenHtml;
                document.getElementById('apply-rewrite-btn').classList.remove('hidden');
            }
        });

        document.getElementById('apply-rewrite-btn').addEventListener('click', async () => {
            if (!rewrittenHtml) { Toast.error('No preview to apply'); return; }
            const btn = document.getElementById('apply-rewrite-btn');
            btn.disabled = true;
            btn.innerHTML = '<iconify-icon icon="solar:refresh-linear" width="16" class="animate-spin"></iconify-icon>Applying...';
            const r = await API.post(`blogs/${BLOG_ID}/apply-content`, { content_html: rewrittenHtml });
            if (r.ok) {
                Toast.success('Blog rewritten!');
                Modal.hide();
                location.reload();
            }
        });
    });

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // ✨ TRANSLATE — Custom Prompt + Side-by-Side Preview
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    document.getElementById('btn-translate').addEventListener('click', async () => {
        await autoSave();
        const targetLang = blog.language === 'ar' ? 'en' : 'ar';
        const targetLabel = targetLang === 'ar' ? 'Arabic' : 'English';
        Modal.show(`Translate to ${targetLabel}`, `
            <div class="space-y-4">
                ${customPromptField(`e.g. Use Gulf Arabic dialect, keep brand names in English, simplify complex sentences...`)}
                <div id="translate-preview" class="hidden">
                    <h4 class="text-xs font-semibold text-slate-700 mb-2">Translation Preview</h4>
                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <div class="text-[10px] font-medium text-slate-400 uppercase mb-1">Original</div>
                            <div id="translate-original" class="text-xs bg-slate-50 border border-slate-200 p-3 rounded-lg max-h-60 overflow-auto prose prose-slate prose-xs"></div>
                        </div>
                        <div>
                            <div class="text-[10px] font-medium text-slate-400 uppercase mb-1">${targetLabel}</div>
                            <div id="translate-translated" class="text-xs bg-slate-50 border border-slate-200 p-3 rounded-lg max-h-60 overflow-auto prose prose-slate prose-xs" ${targetLang === 'ar' ? 'dir="rtl"' : ''}></div>
                        </div>
                    </div>
                    <div id="translate-meta-preview" class="mt-3"></div>
                </div>
            </div>`, {
            width: 'max-w-5xl',
            footer: `
                <button onclick="Modal.hide()" class="px-4 py-2 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50">Cancel</button>
                <button id="preview-translate-btn" class="px-4 py-2 text-sm font-medium bg-blue-50 text-blue-700 border border-blue-200 rounded-lg hover:bg-blue-100 flex items-center gap-2"><iconify-icon icon="solar:eye-linear" width="16"></iconify-icon>Preview Translation</button>
                <button id="apply-translate-btn" class="px-4 py-2 text-sm font-medium bg-brand-600 hover:bg-brand-700 text-white rounded-lg shadow-sm hidden flex items-center gap-2"><iconify-icon icon="solar:check-circle-linear" width="16"></iconify-icon>Create Translation</button>`,
        });

        let translationApproved = false;

        document.getElementById('preview-translate-btn').addEventListener('click', async () => {
            const prompt = document.getElementById('ai-custom-prompt').value;
            const btn = document.getElementById('preview-translate-btn');
            btn.disabled = true;
            btn.innerHTML = '<iconify-icon icon="solar:refresh-linear" width="16" class="animate-spin"></iconify-icon>Translating...';
            const r = await API.post(`blogs/${BLOG_ID}/translate`, { target_lang: targetLang, custom_prompt: prompt, preview: true });
            btn.disabled = false;
            btn.innerHTML = '<iconify-icon icon="solar:eye-linear" width="16"></iconify-icon>Preview Translation';
            if (r.ok && r.data) {
                translationApproved = true;
                document.getElementById('translate-preview').classList.remove('hidden');
                document.getElementById('translate-original').innerHTML = (r.data.original_html || '').substring(0, 3000);
                document.getElementById('translate-translated').innerHTML = (r.data.translated_html || '').substring(0, 3000);
                if (r.data.translated_meta) {
                    const tm = r.data.translated_meta;
                    document.getElementById('translate-meta-preview').innerHTML = `
                        <div class="text-xs space-y-1 bg-blue-50 border border-blue-100 p-3 rounded-lg">
                            <div><span class="text-slate-400">Meta Title:</span> <span class="text-slate-700 font-medium">${escHtml(tm.meta_title || '')}</span></div>
                            <div><span class="text-slate-400">Meta Desc:</span> <span class="text-slate-700">${escHtml(tm.meta_description || '')}</span></div>
                        </div>`;
                }
                document.getElementById('apply-translate-btn').classList.remove('hidden');
            }
        });

        document.getElementById('apply-translate-btn').addEventListener('click', async () => {
            if (!translationApproved) return;
            const prompt = document.getElementById('ai-custom-prompt').value;
            const btn = document.getElementById('apply-translate-btn');
            btn.disabled = true;
            btn.innerHTML = '<iconify-icon icon="solar:refresh-linear" width="16" class="animate-spin"></iconify-icon>Creating...';
            const r = await API.post(`blogs/${BLOG_ID}/translate`, { target_lang: targetLang, custom_prompt: prompt });
            if (r.ok) {
                Toast.success('Translation created!');
                Modal.hide();
                if (r.data.translated_id) {
                    window.location = `/admin/blogs/${r.data.translated_id}/edit`;
                }
            }
        });
    });

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // SEO Assistant Tabs
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    TabPanel.init('seo-tabs', [
        { id: 'score', label: 'Score', icon: 'solar:chart-2-bold-duotone', content: '<div id="seo-score-panel"></div>', onActivate: loadSeoScore },
        { id: 'meta', label: 'Meta', icon: 'solar:tag-linear', content: metaTabContent(), onActivate: bindMeta },
        { id: 'readability', label: 'Read', icon: 'solar:glasses-linear', content: '<div id="readability-panel"></div>', onActivate: loadReadability },
        { id: 'density', label: 'Density', icon: 'solar:graph-linear', content: '<div id="density-panel"></div>', onActivate: loadDensity },
        { id: 'headings', label: 'H-Tags', icon: 'solar:text-bold-linear', content: '<div id="headings-panel"></div>', onActivate: loadHeadings },
        { id: 'serp', label: 'SERP', icon: 'solar:magnifer-linear', content: '<div id="serp-panel"></div>', onActivate: loadSerp },
        { id: 'faqs', label: 'FAQs', icon: 'solar:question-circle-linear', content: faqsTabContent(), onActivate: bindFaqs },
        { id: 'schema', label: 'Schema', icon: 'solar:code-linear', content: schemaTabContent(), onActivate: bindSchema },
        { id: 'links', label: 'Links', icon: 'solar:link-linear', content: linksTabContent(), onActivate: bindLinks },
    ]);

    const SEO_TAB_IDS = ['score', 'meta', 'readability', 'density', 'headings', 'serp', 'faqs', 'schema', 'links'];
    const hashTab = (window.location.hash || '').replace(/^#/, '');
    if (SEO_TAB_IDS.includes(hashTab)) {
        queueMicrotask(() => document.querySelector(`#seo-tabs button[data-tab="${hashTab}"]`)?.click());
    }

    // ─── Score Tab ───
    function seoBreakdownLabel(key) {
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

    async function loadSeoScore() {
        LoadingSpinner.show('seo-score-panel');
        const r = await API.get(`blogs/${BLOG_ID}/seo-score`, null, { silent: true });
        const d = r.data || {};
        const score = Number(d.score ?? d.seo_score);
        const safeScore = Number.isFinite(score) ? score : 0;
        const storedRaw = blog.seo_score != null ? parseFloat(String(blog.seo_score)) : NaN;
        const stored = Number.isFinite(storedRaw) ? storedRaw : null;
        const drift = stored != null ? Math.round(safeScore - stored) : 0;
        const syncHint = stored != null && Math.abs(drift) >= 2
            ? `<p class="text-[11px] text-amber-800 bg-amber-50 border border-amber-100 rounded-lg px-2 py-1.5 mt-3 text-left">The blog list shows <strong>${stored}</strong>; current content analyzes as <strong>${safeScore}</strong>. Saving the post updates the listing to match.</p>`
            : '';
        const color = safeScore >= 80 ? 'emerald' : safeScore >= 60 ? 'amber' : 'rose';
        const grade = d.grade ? `<div class="text-xs font-medium text-slate-500 mt-1">Grade ${escHtml(String(d.grade))}</div>` : '';
        const bd = d.breakdown && typeof d.breakdown === 'object' ? d.breakdown : {};
        const breakdownRows = Object.keys(bd).length
            ? `<div class="mt-4 border-t border-slate-100 pt-3">
                <div class="text-[10px] font-semibold text-slate-400 uppercase tracking-wide mb-2">Score breakdown (same engine as generator)</div>
                <div class="space-y-1.5 max-h-52 overflow-y-auto">${Object.entries(bd).map(([key, v]) => {
                    if (!v || typeof v !== 'object') return '';
                    const got = Number(v.score) || 0;
                    const max = Number(v.max) || 0;
                    const pct = max > 0 ? Math.min(100, Math.round((got / max) * 100)) : 0;
                    const bar = max > 0 ? `<div class="h-1 bg-slate-100 rounded-full overflow-hidden mt-0.5"><div class="h-full bg-brand-500 rounded-full" style="width:${pct}%"></div></div>` : '';
                    const extra = [];
                    if (v.word_count != null) extra.push(`${v.word_count} words`);
                    if (v.density != null) extra.push(`${Number(v.density).toFixed(2)}% kw`);
                    const extraStr = extra.length ? `<span class="text-slate-400 font-normal"> · ${extra.join(' · ')}</span>` : '';
                    return `<div class="text-[11px]">
                        <div class="flex justify-between gap-2"><span class="text-slate-600">${escHtml(seoBreakdownLabel(key))}${extraStr}</span><span class="text-slate-800 font-semibold tabular-nums">${got}<span class="text-slate-400 font-normal">/${max}</span></span></div>
                        ${bar}
                    </div>`;
                }).join('')}</div>`
            : '';
        document.getElementById('seo-score-panel').innerHTML = `
            <div class="text-center py-3">
                <div class="text-4xl font-bold text-${color}-600 mb-1">${safeScore}</div>
                <div class="text-xs text-slate-500">Overall SEO score (0–100)</div>
                ${grade}
                <div class="w-full h-2 bg-slate-100 rounded-full mt-3 overflow-hidden"><div class="h-full bg-${color}-500 rounded-full" style="width:${safeScore}%"></div></div>
            </div>
            ${syncHint}
            ${breakdownRows}
            ${Array.isArray(d.improvements) && d.improvements.length ? `<div class="mt-4 border-t border-slate-100 pt-3 text-left">
                <div class="text-[10px] font-semibold text-slate-400 uppercase tracking-wide mb-2">Prioritized next steps</div>
                <ol class="list-decimal list-inside space-y-1.5 text-[11px] text-slate-700">${d.improvements.map((it) => `<li>${escHtml(it.hint || '')}</li>`).join('')}</ol>
            </div>` : ''}
            ${d.issues ? `<div class="mt-4 space-y-1">${(d.issues||[]).map(i=>`<div class="text-xs text-rose-600 flex items-center gap-1"><iconify-icon icon="solar:danger-triangle-linear" width="12"></iconify-icon>${i}</div>`).join('')}</div>` : ''}`;
    }

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // ✨ META TAB — Custom Prompt + Editable Fields
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    function metaTabContent() {
        return `<div class="space-y-3">
            <textarea id="meta-custom-prompt" class="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20" rows="2" placeholder="Custom instructions: e.g. Make it more click-worthy, include pricing, emphasize 24/7..."></textarea>
            <button id="gen-meta-btn" class="w-full px-3 py-2 text-xs bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-lg hover:bg-indigo-100 font-medium flex items-center justify-center gap-2"><iconify-icon icon="solar:magic-stick-3-linear" width="14"></iconify-icon>Generate Meta</button>
            <div id="meta-result"></div>
        </div>`;
    }

    let metaBound = false;
    function bindMeta() {
        if (metaBound) return;
        metaBound = true;
        document.getElementById('gen-meta-btn')?.addEventListener('click', async () => {
            LoadingSpinner.show('meta-result', 'Generating...');
            const customPrompt = document.getElementById('meta-custom-prompt')?.value || '';
            const r = await API.post('seo/meta-generate', {
                keyword: blog.target_keyword || '',
                title: blog.title || '',
                custom_prompt: customPrompt,
            });
            if (r.ok && r.data) {
                const d = r.data;
                document.getElementById('meta-result').innerHTML = `
                    <div class="space-y-2">
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">Meta Title</label>
                            <input type="text" id="preview-meta-title" class="w-full px-2 py-1.5 text-xs border border-slate-200 rounded-lg" value="${escHtml(d.meta_title || '')}">
                            <div class="text-[10px] text-slate-400 mt-0.5">${(d.meta_title || '').length}/60 chars</div>
                        </div>
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">Meta Description</label>
                            <textarea id="preview-meta-desc" class="w-full px-2 py-1.5 text-xs border border-slate-200 rounded-lg" rows="3">${escHtml(d.meta_description || '')}</textarea>
                            <div class="text-[10px] text-slate-400 mt-0.5">${(d.meta_description || '').length}/160 chars</div>
                        </div>
                        ${d.title_variants && d.title_variants.length ? `
                        <div>
                            <label class="text-[10px] font-medium text-slate-400 uppercase">Title Variants (click to use)</label>
                            <div class="space-y-1 mt-1">${d.title_variants.map(v => `<div class="text-xs text-blue-600 hover:text-blue-800 cursor-pointer hover:bg-blue-50 px-2 py-1 rounded meta-variant" data-variant="${escHtml(v)}">${escHtml(v)}</div>`).join('')}</div>
                        </div>` : ''}
                        <button id="apply-meta-btn" class="w-full px-3 py-1.5 bg-brand-600 text-white rounded-lg text-xs font-medium mt-2 flex items-center justify-center gap-2"><iconify-icon icon="solar:check-circle-linear" width="14"></iconify-icon>Apply Edited Meta</button>
                    </div>`;
                // Bind variant clicks
                document.querySelectorAll('.meta-variant').forEach(el => {
                    el.addEventListener('click', () => {
                        document.getElementById('preview-meta-title').value = el.dataset.variant;
                    });
                });
                // Bind apply
                document.getElementById('apply-meta-btn')?.addEventListener('click', () => {
                    metaTitleEl.value = document.getElementById('preview-meta-title').value;
                    metaDescEl.value = document.getElementById('preview-meta-desc').value;
                    markDirty();
                    Toast.success('Meta applied!');
                });
            }
        });
    }

    // ─── Readability ───
    async function loadReadability() {
        LoadingSpinner.show('readability-panel');
        const r = await API.post(`seo/readability/${BLOG_ID}`, null, { silent: true });
        const d = r.data || {};
        const entries = Object.entries(d);
        if (!entries.length) {
            document.getElementById('readability-panel').innerHTML = '<p class="text-xs text-slate-400 py-4 text-center">No readability data</p>';
            return;
        }
        const storedFlesch = blog.readability_score != null && String(blog.readability_score).trim() !== ''
            ? `<p class="text-[10px] text-slate-500 mb-2 pb-2 border-b border-slate-100">Flesch at last save: <strong>${escHtml(String(blog.readability_score))}</strong> · below is a fresh pass on saved HTML (not the same scale as overall SEO score in the Score tab).</p>`
            : `<p class="text-[10px] text-slate-500 mb-2 pb-2 border-b border-slate-100">Readability metrics below are <strong>not</strong> the 0–100 SEO score; see the <strong>Score</strong> tab for that.</p>`;
        document.getElementById('readability-panel').innerHTML = `${storedFlesch}<div class="space-y-2">${entries.map(([k,v]) => {
            const label = k.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase());
            const isScore = typeof v === 'number';
            const scoreColor = isScore ? (v >= 70 ? 'emerald' : v >= 40 ? 'amber' : 'rose') : 'slate';
            return `<div class="flex items-center justify-between py-1.5 px-2 rounded-lg hover:bg-slate-50">
                <span class="text-[11px] text-slate-500">${label}</span>
                <span class="text-[11px] font-semibold text-${scoreColor}-600">${isScore ? v.toFixed(1) : v}</span>
            </div>`;
        }).join('')}</div>`;
    }

    // ─── Density ───
    async function loadDensity() {
        LoadingSpinner.show('density-panel');
        const el = document.getElementById('density-panel');
        const r = await API.post(`seo/keyword-density/${BLOG_ID}`, null, { silent: true });
        const d = r.data || {};

        if (d.error) {
            el.innerHTML = `<p class="text-xs text-rose-600 py-4 text-center">${escHtml(String(d.error))}</p>`;
            return;
        }

        // Future / alternate API: map of phrase -> density (%), numbers only (skip metadata keys)
        if (d.keywords && typeof d.keywords === 'object' && !Array.isArray(d.keywords)) {
            const numericEntries = Object.entries(d.keywords).filter(([, v]) => typeof v === 'number');
            if (numericEntries.length) {
                const maxVal = Math.max(...numericEntries.map(([, v]) => v), 0.1);
                el.innerHTML = `<div class="space-y-2">${numericEntries.slice(0, 15).map(([k, pct]) => {
                    const barW = Math.max(2, Math.min(100, (pct / maxVal) * 100));
                    const color = pct > 3 ? 'rose' : pct > 1.5 ? 'amber' : 'brand';
                    return `<div>
                        <div class="flex justify-between mb-0.5"><span class="text-[11px] text-slate-700 font-medium">${escHtml(k)}</span><span class="text-[10px] text-${color}-600 font-semibold">${pct.toFixed(2)}%</span></div>
                        <div class="h-1.5 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-${color}-400 rounded-full transition-all" style="width:${barW}%"></div></div>
                    </div>`;
                }).join('')}</div>`;
                return;
            }
        }

        // Default: SEOService.keyword_density_check — { blog_id, keyword, density, status, recommendation }
        const rawDensity = d.density;
        const density = typeof rawDensity === 'number' ? rawDensity : parseFloat(rawDensity);
        const hasDensity = Number.isFinite(density);
        const keyword = d.keyword != null ? String(d.keyword) : '';
        if (!hasDensity && !keyword) {
            el.innerHTML = '<p class="text-xs text-slate-400 py-4 text-center">No keyword data</p>';
            return;
        }

        const pct = hasDensity ? density : 0;
        const barW = Math.max(2, Math.min(100, (pct / 5) * 100));
        const barColor = pct > 3 ? 'rose' : pct > 1.5 ? 'amber' : 'brand';
        const status = String(d.status || '');
        const badgeMap = {
            good: 'bg-emerald-50 text-emerald-800 border-emerald-200',
            warning: 'bg-amber-50 text-amber-800 border-amber-200',
            bad: 'bg-rose-50 text-rose-800 border-rose-200',
        };
        const badgeClass = badgeMap[status] || 'bg-slate-50 text-slate-700 border-slate-200';
        const statusLabel = status ? status.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()) : '—';
        const rec = d.recommendation != null ? String(d.recommendation) : '';

        const storedKd = blog.keyword_density != null && String(blog.keyword_density).trim() !== ''
            ? `<p class="text-[10px] text-slate-500">Stored at last save: <strong>${escHtml(String(blog.keyword_density))}%</strong> — tab value is recalculated from current HTML.</p>`
            : '';
        el.innerHTML = `<div class="space-y-3">
            <div>
                <div class="text-[10px] font-medium text-slate-400 uppercase tracking-wide mb-1">Target keyword</div>
                <div class="text-sm font-medium text-slate-800">${keyword ? escHtml(keyword) : '<span class="text-slate-400 italic">(none)</span>'}</div>
            </div>
            ${storedKd}
            <div>
                <div class="flex justify-between items-baseline mb-0.5">
                    <span class="text-[10px] font-medium text-slate-400 uppercase tracking-wide">Density (live)</span>
                    <span class="text-sm font-semibold text-${barColor}-600">${pct.toFixed(2)}%</span>
                </div>
                <div class="h-2 bg-slate-100 rounded-full overflow-hidden"><div class="h-full bg-${barColor}-400 rounded-full transition-all" style="width:${barW}%"></div></div>
                <p class="text-[10px] text-slate-400 mt-1">Typical on-page range is about 1–3%.</p>
            </div>
            <div class="flex items-center gap-2 flex-wrap">
                <span class="text-[10px] font-medium text-slate-400 uppercase tracking-wide">Status</span>
                <span class="text-[10px] font-semibold px-2 py-0.5 rounded border ${badgeClass}">${escHtml(statusLabel)}</span>
            </div>
            ${rec ? `<div>
                <div class="text-[10px] font-medium text-slate-400 uppercase tracking-wide mb-1">Recommendation</div>
                <p class="text-xs text-slate-600 leading-relaxed">${escHtml(rec)}</p>
            </div>` : ''}
        </div>`;
    }

    // ─── Headings ───
    async function loadHeadings() {
        LoadingSpinner.show('headings-panel');
        const r = await API.post(`seo/heading-analysis/${BLOG_ID}`, null, { silent: true });
        const d = r.data || {};
        const headings = d.headings || [];
        const counts = d.counts || d.heading_counts || {};
        let html = '';

        // Counts summary
        if (Object.keys(counts).length) {
            html += `<div class="grid grid-cols-3 gap-2 mb-3">${Object.entries(counts).map(([tag, cnt]) =>
                `<div class="bg-slate-50 rounded-lg px-2 py-1.5 text-center">
                    <div class="text-[10px] font-bold text-slate-400 uppercase">${tag}</div>
                    <div class="text-sm font-semibold text-slate-800">${cnt}</div>
                </div>`).join('')}</div>`;
        }

        // Heading list
        if (Array.isArray(headings) && headings.length) {
            html += `<div class="space-y-1 max-h-52 overflow-y-auto">${headings.map(h => {
                const level = parseInt((h.tag || 'h2').replace(/\D/g,'')) || 2;
                const indent = (level - 1) * 12;
                return `<div class="flex items-center gap-2 text-[11px] py-1 px-2 rounded hover:bg-slate-50" style="padding-left:${indent}px">
                    <span class="text-[9px] font-bold text-slate-400 uppercase w-5 flex-shrink-0">${h.tag || 'H?'}</span>
                    <span class="text-slate-700 truncate">${escHtml(h.text || '')}</span>
                </div>`;
            }).join('')}</div>`;
        } else if (!Object.keys(counts).length) {
            html = `<pre class="text-[11px] bg-slate-50 p-3 rounded-lg overflow-auto max-h-52 leading-relaxed">${JSON.stringify(d, null, 2)}</pre>`;
        }
        document.getElementById('headings-panel').innerHTML = html;
    }

    // ─── SERP Preview ───
    async function loadSerp() {
        LoadingSpinner.show('serp-panel');
        const r = await API.get(`seo/serp-preview/${BLOG_ID}`, null, { silent: true });
        const d = r.data || {};
        document.getElementById('serp-panel').innerHTML = `
            <div class="bg-white border border-slate-200 rounded-lg p-4 space-y-1">
                <div class="text-blue-700 text-sm font-medium truncate">${d.title || blog.meta_title || blog.title || 'Title'}</div>
                <div class="text-emerald-700 text-xs truncate">${d.url || 'example.com/blog-slug'}</div>
                <div class="text-xs text-slate-500 line-clamp-2">${d.description || blog.meta_description || 'Meta description...'}</div>
            </div>`;
    }

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // ✨ FAQs TAB — Preview + Edit/Remove Per Q&A
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    function faqsTabContent() {
        return `<div class="space-y-3">
            <textarea id="faq-custom-prompt" class="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20" rows="2" placeholder="Custom instructions: e.g. Include pricing questions, focus on customer concerns..."></textarea>
            <button id="gen-faqs-btn" class="w-full px-3 py-2 text-xs bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-lg hover:bg-emerald-100 font-medium flex items-center justify-center gap-2"><iconify-icon icon="solar:magic-stick-3-linear" width="14"></iconify-icon>Generate FAQs</button>
            <div id="faqs-panel"></div>
        </div>`;
    }

    let faqsBound = false;
    let pendingFaqs = [];

    function renderFaqCards(faqs, container) {
        const el = typeof container === 'string' ? document.getElementById(container) : container;
        if (!el) return;
        if (!faqs || !faqs.length) {
            el.innerHTML = `<div class="flex flex-col items-center py-6 text-center">
                <iconify-icon icon="solar:question-circle-linear" width="28" class="text-slate-200 mb-2"></iconify-icon>
                <p class="text-[11px] text-slate-400">No FAQs yet</p>
            </div>`;
            return;
        }
        el.innerHTML = `<div class="text-[10px] text-slate-400 mb-2 font-medium">${faqs.length} question${faqs.length !== 1 ? 's' : ''}</div>
            <div class="space-y-2 max-h-[320px] overflow-y-auto pr-1">` + faqs.map((f, i) => `
            <div class="bg-slate-50 border border-slate-200/80 rounded-lg p-2.5 faq-card group hover:border-brand-200 transition-colors" data-idx="${i}">
                <div class="flex items-start gap-2 mb-1.5">
                    <span class="text-[10px] font-bold text-brand-500 mt-0.5 flex-shrink-0">Q${i + 1}</span>
                    <input type="text" class="faq-q flex-1 text-[11px] font-medium text-slate-800 bg-transparent border-none p-0 focus:outline-none focus:ring-0 leading-tight" value="${escHtml(f.question)}">
                    <button class="faq-remove text-slate-300 hover:text-rose-500 flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" data-idx="${i}" title="Remove"><iconify-icon icon="solar:close-circle-linear" width="14"></iconify-icon></button>
                </div>
                <textarea class="faq-a w-full text-[11px] text-slate-500 bg-transparent border-none p-0 pl-5 resize-none focus:outline-none focus:ring-0 leading-relaxed" rows="2">${escHtml(f.answer)}</textarea>
            </div>`).join('') + `</div>
            <div class="flex gap-2 mt-3">
                <button id="faq-add-custom" class="flex-1 px-3 py-1.5 text-[11px] border border-dashed border-slate-300 rounded-lg text-slate-400 hover:text-slate-600 hover:border-slate-400 flex items-center justify-center gap-1 transition-colors"><iconify-icon icon="solar:add-circle-linear" width="13"></iconify-icon>Add Q&A</button>
                <button id="save-faqs-btn" class="flex-1 px-3 py-1.5 bg-brand-600 text-white rounded-lg text-[11px] font-medium flex items-center justify-center gap-1.5 shadow-sm"><iconify-icon icon="solar:check-circle-linear" width="13"></iconify-icon>Save FAQs</button>
            </div>`;

        // Bind remove
        el.querySelectorAll('.faq-remove').forEach(btn => {
            btn.addEventListener('click', () => {
                pendingFaqs.splice(parseInt(btn.dataset.idx), 1);
                renderFaqCards(pendingFaqs, container);
            });
        });

        // Bind add custom
        el.querySelector('#faq-add-custom')?.addEventListener('click', () => {
            pendingFaqs.push({ question: 'New question?', answer: 'Answer here...' });
            renderFaqCards(pendingFaqs, container);
        });

        // Bind save - collect edited values
        el.querySelector('#save-faqs-btn')?.addEventListener('click', async () => {
            const cards = el.querySelectorAll('.faq-card');
            const editedFaqs = Array.from(cards).map(card => ({
                question: card.querySelector('.faq-q').value,
                answer: card.querySelector('.faq-a').value,
            })).filter(f => f.question.trim());

            const r = await API.post(`blogs/${BLOG_ID}/save-faqs`, { faqs: editedFaqs });
            if (r.ok) {
                blog.faq_json = JSON.stringify(editedFaqs);
                updateChecklist();
                Toast.success(`Saved ${editedFaqs.length} FAQs!`);
            }
        });
    }

    function bindFaqs() {
        if (faqsBound) return;
        faqsBound = true;

        // Show existing FAQs
        if (blog.faq_json) {
            try {
                const existing = typeof blog.faq_json === 'string' ? JSON.parse(blog.faq_json) : blog.faq_json;
                if (Array.isArray(existing) && existing.length) {
                    pendingFaqs = [...existing];
                    renderFaqCards(pendingFaqs, 'faqs-panel');
                }
            } catch(e) {}
        }

        document.getElementById('gen-faqs-btn')?.addEventListener('click', async () => {
            const customPrompt = document.getElementById('faq-custom-prompt')?.value || '';
            LoadingSpinner.show('faqs-panel', 'Generating FAQs...');
            const r = await API.post(`blogs/${BLOG_ID}/add-faqs`, { custom_prompt: customPrompt, preview: true });
            if (r.ok) {
                pendingFaqs = r.data?.faqs || [];
                renderFaqCards(pendingFaqs, 'faqs-panel');
                Toast.info('Review and edit FAQs below, then click Save');
            }
        });
    }

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // ✨ SCHEMA TAB — Preview + Editable JSON
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    function schemaTabContent() {
        return `<div class="space-y-3">
            <button id="gen-schema-btn" class="w-full px-3 py-2 text-xs bg-purple-50 text-purple-700 border border-purple-200 rounded-lg hover:bg-purple-100 font-medium flex items-center justify-center gap-2"><iconify-icon icon="solar:magic-stick-3-linear" width="14"></iconify-icon>Generate Schema</button>
            <div id="schema-edit-area" class="hidden">
                <div class="flex items-center justify-between mb-1.5">
                    <label class="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Edit Schema JSON-LD</label>
                    <span id="schema-size-badge" class="text-[9px] text-slate-300 bg-slate-100 px-1.5 py-0.5 rounded"></span>
                </div>
                <div class="relative rounded-lg border border-slate-200 overflow-hidden">
                    <div class="absolute top-0 left-0 w-8 h-full bg-slate-50 border-r border-slate-100"></div>
                    <textarea id="schema-json-editor" class="w-full px-3 py-2 pl-10 text-[11px] font-mono leading-relaxed bg-white border-none rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 resize-y" rows="10" style="max-height:280px; min-height:80px;"></textarea>
                </div>
                <div id="schema-validation-msg" class="text-[11px] mt-1.5 min-h-[18px]"></div>
                <div class="flex gap-2 mt-2">
                    <button id="validate-schema-btn" class="flex-1 px-3 py-1.5 text-[11px] border border-slate-200 rounded-lg hover:bg-slate-50 font-medium flex items-center justify-center gap-1.5"><iconify-icon icon="solar:check-read-linear" width="13"></iconify-icon>Validate</button>
                    <button id="save-schema-btn" class="flex-1 px-3 py-1.5 bg-brand-600 text-white rounded-lg text-[11px] font-medium flex items-center justify-center gap-1.5 shadow-sm"><iconify-icon icon="solar:check-circle-linear" width="13"></iconify-icon>Save Schema</button>
                </div>
            </div>
            <pre id="schema-panel" class="text-[11px] bg-slate-50 p-3 rounded-lg overflow-auto json-viewer leading-relaxed" style="max-height:200px;"></pre>
        </div>`;
    }

    function updateSchemaSizeBadge() {
        const badge = document.getElementById('schema-size-badge');
        const editor = document.getElementById('schema-json-editor');
        if (badge && editor) {
            const bytes = new Blob([editor.value]).size;
            badge.textContent = bytes > 1024 ? `${(bytes/1024).toFixed(1)} KB` : `${bytes} bytes`;
        }
    }

    let schemaBound = false;
    function bindSchema() {
        if (schemaBound) return;
        schemaBound = true;

        // Show existing schema
        if (blog.schema_json) {
            try {
                const s = typeof blog.schema_json === 'string' ? JSON.parse(blog.schema_json) : blog.schema_json;
                document.getElementById('schema-panel').textContent = JSON.stringify(s, null, 2);
                document.getElementById('schema-json-editor').value = JSON.stringify(s, null, 2);
                document.getElementById('schema-edit-area').classList.remove('hidden');
                document.getElementById('schema-panel').classList.add('hidden');
                updateSchemaSizeBadge();
            } catch(e) {}
        }
        document.getElementById('schema-json-editor')?.addEventListener('input', updateSchemaSizeBadge);

        document.getElementById('gen-schema-btn')?.addEventListener('click', async () => {
            LoadingSpinner.show('schema-panel', 'Generating schema...');
            document.getElementById('schema-edit-area').classList.add('hidden');
            document.getElementById('schema-panel').classList.remove('hidden');
            const r = await API.post(`blogs/${BLOG_ID}/add-schema`, { preview: true });
            if (r.ok) {
                const schemas = r.data?.schemas || [];
                const jsonStr = JSON.stringify(schemas, null, 2);
                document.getElementById('schema-panel').textContent = jsonStr;
                document.getElementById('schema-json-editor').value = jsonStr;
                document.getElementById('schema-edit-area').classList.remove('hidden');
                document.getElementById('schema-panel').classList.add('hidden');
                Toast.info('Review and edit schema below, then click Save');
            }
        });

        document.getElementById('validate-schema-btn')?.addEventListener('click', () => {
            const msgEl = document.getElementById('schema-validation-msg');
            try {
                JSON.parse(document.getElementById('schema-json-editor').value);
                msgEl.innerHTML = '<span class="text-emerald-600">✓ Valid JSON</span>';
            } catch(e) {
                msgEl.innerHTML = `<span class="text-rose-600">✗ Invalid JSON: ${escHtml(e.message)}</span>`;
            }
        });

        document.getElementById('save-schema-btn')?.addEventListener('click', async () => {
            const jsonStr = document.getElementById('schema-json-editor').value;
            let schemas;
            try {
                schemas = JSON.parse(jsonStr);
            } catch(e) {
                Toast.error('Invalid JSON — please fix before saving');
                return;
            }
            const r = await API.post(`blogs/${BLOG_ID}/save-schema`, { schemas });
            if (r.ok) {
                blog.schema_json = jsonStr;
                updateChecklist();
                Toast.success('Schema saved!');
            }
        });
    }

    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    // ✨ LINKS TAB — Suggestions with Checkboxes
    // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    function linksTabContent() {
        return `<div class="space-y-3">
            <div id="applied-links-wrap" class="rounded-lg border border-slate-100 p-2.5 bg-slate-50/80">
                <div class="text-[10px] font-bold text-slate-400 uppercase tracking-wide mb-1">Recorded on this post</div>
                <p class="text-[10px] text-slate-400 mb-1.5">Links saved when you apply or auto-link. Open the live post and search for <code class="text-slate-500">&lt;a href</code> in the article body to verify HTML.</p>
                <div id="applied-links-body" class="text-[11px] text-slate-600 min-h-[1.5rem]">—</div>
            </div>
            <button id="suggest-links-btn" class="w-full px-3 py-2 text-xs bg-blue-50 text-blue-700 border border-blue-200 rounded-lg hover:bg-blue-100 font-medium flex items-center justify-center gap-2"><iconify-icon icon="solar:link-linear" width="14"></iconify-icon>Suggest Links</button>
            <div id="links-panel"></div>
            <button id="auto-link-btn" class="w-full px-3 py-2 text-xs border border-slate-200 rounded-lg hover:bg-slate-50 font-medium">Auto-Link All</button>
            <button id="audit-hosted-links-btn" type="button" class="w-full px-3 py-2 text-xs bg-amber-50 text-amber-900 border border-amber-200 rounded-lg hover:bg-amber-100 font-medium">Check public routes in HTML</button>
            <div id="hosted-audit-result" class="text-[11px] text-slate-600"></div>
        </div>`;
    }

    let linksBound = false;
    function bindLinks() {
        if (linksBound) return;
        linksBound = true;

        async function refreshAppliedLinksPanel() {
            const body = document.getElementById('applied-links-body');
            if (!body) return;
            body.innerHTML = '<span class="text-slate-400">Loading…</span>';
            const res = await API.get('internal-links', { source_blog_id: BLOG_ID, per_page: 100 }, { silent: true });
            const items = API.items(res);
            if (!items.length) {
                body.innerHTML = '<span class="text-slate-400">None yet. Run Suggest → Apply, or Auto-Link. After success, anchors appear in the main editor content above.</span>';
                return;
            }
            body.innerHTML = `<ul class="space-y-2 max-h-40 overflow-y-auto">${items.map((row) => `
                <li class="border-b border-slate-100 last:border-0 pb-1.5 last:pb-0">
                    <div class="text-blue-700 font-medium">${escHtml(row.anchor_text || '')}</div>
                    <a href="${escHtml(row.link_url || '#')}" target="_blank" rel="noopener noreferrer" class="text-[10px] text-slate-500 hover:text-brand-600 truncate block">${escHtml(row.link_url || '')}</a>
                </li>`).join('')}</ul>`;
        }

        refreshAppliedLinksPanel();

        document.getElementById('suggest-links-btn')?.addEventListener('click', async () => {
            LoadingSpinner.show('links-panel', 'Finding suggestions...');
            const r = await API.post('internal-links/suggest', { blog_id: BLOG_ID });
            const links = r.data?.suggestions || (Array.isArray(r.data) ? r.data : []);
            if (Array.isArray(links) && links.length) {
                document.getElementById('links-panel').innerHTML = `
                    <div class="space-y-1">${links.map((l, i) => {
                        const anchor = l.anchor_text || l.anchor || l.text || '';
                        const targetLabel = l.target_title || l.target || '';
                        const urlLine = l.url ? `<div class="text-[10px] text-slate-400 truncate mt-0.5" title="${escHtml(l.url)}">${escHtml(l.url)}</div>` : '';
                        return `
                        <label class="flex items-start gap-2 text-xs p-2 border border-slate-100 rounded-lg hover:bg-slate-50 cursor-pointer">
                            <input type="checkbox" class="link-check accent-brand-600 mt-0.5" data-idx="${i}" checked>
                            <div class="min-w-0 flex-1">
                                <div><span class="text-blue-600 font-medium">${escHtml(anchor) || '<span class="text-amber-600">(no anchor text)</span>'}</span>
                                <span class="text-slate-400"> → </span>
                                <span class="text-slate-600">${escHtml(targetLabel) || '<span class="text-slate-400">(no target)</span>'}</span></div>
                                ${urlLine}
                            </div>
                        </label>`;
                    }).join('')}
                    </div>
                    <button id="apply-links-btn" class="w-full mt-2 px-3 py-1.5 bg-brand-600 text-white rounded-lg text-xs font-medium flex items-center justify-center gap-2"><iconify-icon icon="solar:check-circle-linear" width="14"></iconify-icon>Apply Selected Links</button>`;

                document.getElementById('apply-links-btn')?.addEventListener('click', async () => {
                    const checked = Array.from(document.querySelectorAll('.link-check:checked')).map((c) => links[parseInt(c.dataset.idx, 10)]);
                    if (!checked.length) { Toast.error('No links selected'); return; }
                    const r2 = await API.post('internal-links/auto-link', { blog_id: BLOG_ID, links: checked }, { silent: true });
                    if (r2.ok) {
                        const inserted = r2.data?.links_inserted ?? (r2.data?.links?.length || 0);
                        if (!inserted) {
                            Toast.info(r2.data?.message || 'No links were inserted');
                            return;
                        }
                        Toast.success(`${inserted} link(s) applied!`);
                        await syncEditorFromServer('Links inserted');
                        await refreshAppliedLinksPanel();
                    } else {
                        Toast.error(r2.data?.error || r2.data?.message || r2.error || 'Apply failed');
                    }
                });
            } else {
                document.getElementById('links-panel').innerHTML = '<p class="text-xs text-slate-400">No suggestions found</p>';
            }
        });
        document.getElementById('auto-link-btn')?.addEventListener('click', async () => {
            const r = await API.post('internal-links/auto-link', { blog_id: BLOG_ID }, { silent: true });
            if (r.ok) {
                const inserted = r.data?.links_inserted ?? (r.data?.links?.length || 0);
                if (!inserted) {
                    Toast.info(r.data?.message || 'No links were inserted');
                    return;
                }
                Toast.success(`${inserted} internal link(s) inserted!`);
                await syncEditorFromServer('Links inserted');
                await refreshAppliedLinksPanel();
            } else {
                Toast.error(r.data?.error || r.data?.message || r.error || 'Auto-link failed');
            }
        });

        document.getElementById('audit-hosted-links-btn')?.addEventListener('click', async () => {
            const out = document.getElementById('hosted-audit-result');
            if (out) out.innerHTML = '<span class="text-slate-400">Checking…</span>';
            await autoSave();
            const r = await API.get(`blogs/${BLOG_ID}/hosted-link-audit`, null, { silent: true });
            if (!r.ok || !out) {
                if (out) out.innerHTML = '';
                Toast.error(r.data?.error || 'Audit failed');
                return;
            }
            const d = r.data || {};
            const broken = d.broken_links || [];
            if (!broken.length) {
                out.innerHTML = `<span class="text-emerald-700">OK — checked ${d.checked || 0} on-site path(s); none look like missing public routes.</span>`;
                return;
            }
            out.innerHTML = `<div class="rounded-lg border border-rose-200 bg-rose-50/80 px-2 py-2 text-rose-900">
                <div class="font-semibold text-[10px] uppercase tracking-wide mb-1">Would 404 on live site</div>
                <ul class="space-y-1 max-h-36 overflow-y-auto">${broken.map((b) => `<li><code class="text-[10px]">${escHtml(b.path || '')}</code> — ${escHtml(b.reason || '')}</li>`).join('')}</ul>
            </div>`;
        });
    }
})();
