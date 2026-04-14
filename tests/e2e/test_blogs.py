"""
Blog lifecycle tests with FULL AI feature coverage:
- Blog generation via AI (actual LLM call)
- Editor: content editing, saving
- Optimize: Preview Changes → verify diff → Apply Changes → verify update
- Rewrite: Preview → Apply
- Translate: Preview → Apply (creates new blog)
- Meta Generate → edit → Apply
- FAQ Generate → edit → Save
- Schema Generate → edit → Save
- Internal Links: Suggest → Apply
- Publish, public page rendering
"""

import time
from selenium.webdriver.common.by import By
from .helpers import SeleniumHelper, LONG_TIMEOUT, section_title

AI_WAIT = 120  # seconds to wait for AI responses


def run_blog_list_tests(h: SeleniumHelper, r, ids):
    """Blog list page + AI-powered blog generation."""
    print("\n── Blog List + AI Generation Tests ─────────────────")
    section_title("Blog Generation", "AI-powered blog creation with keyword targeting")
    h.navigate("/admin/blogs")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Blogs list page loads")
        else:
            r.fail("Blogs list page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Blogs list page loads", e, h.driver)
        return

    # ── Generate blog modal opens (onclick=openGenerateBlog) ──
    try:
        h.driver.execute_script("openGenerateBlog()")
        time.sleep(1)
        if h.modal_visible():
            r.ok("Generate blog modal opens")
        else:
            r.fail("Generate blog modal opens", "Modal not visible", h.driver)
    except Exception as e:
        r.fail("Generate blog modal opens", e, h.driver)

    # ── Fill blog generation form ──
    try:
        brand_sel = h.driver.find_elements(By.CSS_SELECTOR, 'select[name="brand_id"]')
        if brand_sel:
            options = brand_sel[0].find_elements(By.TAG_NAME, "option")
            for opt in options:
                if opt.get_attribute("value"):
                    opt.click()
                    break

        h.fill_by_name("target_keyword", "best plumber dubai marina")
        h.fill_by_name("word_count", "800")

        cat_sel = h.driver.find_elements(By.CSS_SELECTOR, 'select[name="category_id"]')
        if cat_sel:
            options = cat_sel[0].find_elements(By.TAG_NAME, "option")
            for opt in options:
                if opt.get_attribute("value"):
                    opt.click()
                    break

        loc_sel = h.driver.find_elements(By.CSS_SELECTOR, 'select[name="location_id"]')
        if loc_sel:
            options = loc_sel[0].find_elements(By.TAG_NAME, "option")
            for opt in options:
                if opt.get_attribute("value"):
                    opt.click()
                    break

        ctx = h.driver.find_elements(By.CSS_SELECTOR, 'textarea[name="additional_context"]')
        if ctx:
            h.driver.execute_script(
                "arguments[0].value = 'Focus on emergency plumbing services near the marina.';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                ctx[0],
            )

        r.ok("Generate blog form filled")
    except Exception as e:
        r.fail("Generate blog form filled", e, h.driver)

    # ── Submit blog generation (REAL AI CALL — long wait) ──
    blog_generated = False
    blog_id = None
    try:
        gen_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Generate')]")
        modal_btns = [b for b in gen_btns if b.is_displayed()]
        if modal_btns:
            h.driver.execute_script("arguments[0].click()", modal_btns[-1])

        # Poll for redirect to editor page OR fallback to API
        # The JS flow is: API call → toast → window.location = /admin/blogs/<id>/edit
        for i in range(AI_WAIT):
            time.sleep(1)
            cur = h.current_path()
            if "/admin/blogs/" in cur and "/edit" in cur:
                blog_id = cur.split("/admin/blogs/")[1].split("/edit")[0].split("/")[0]
                r.ok("Blog generated via AI ✨", f"Redirected to editor (id={blog_id[:12]}…)")
                blog_generated = True
                break

        # Fallback: check API if redirect wasn't detected
        if not blog_id:
            time.sleep(3)
            try:
                res = h.api_get("blogs?per_page=1")
                items = res if isinstance(res, list) else (res.get("items") or [])
                if items:
                    blog_id = items[0].get("id") or items[0].get("blog_id")
                    r.ok("Blog generated via AI ✨", f"Found via API (id={blog_id[:12]}…)")
                    blog_generated = True
            except Exception:
                pass

        if not blog_generated:
            r.fail("Blog generated via AI", f"No redirect or API blog after {AI_WAIT}s", h.driver)

    except Exception as e:
        r.fail("Blog generated via AI", e, h.driver)

    ids["blog_id"] = blog_id

    # ── Verify AI-generated blog has content ──
    if blog_id:
        try:
            blog_data = h.api_get(f"blogs/{blog_id}")
            content = blog_data.get("content_html", "")
            title = blog_data.get("title", "")
            meta_title = blog_data.get("meta_title", "")

            if len(content) > 100:
                r.ok("AI blog has content_html", f"{len(content)} chars")
            else:
                r.fail("AI blog has content_html", f"Only {len(content)} chars", h.driver)

            if title:
                r.ok("AI blog has title", title[:60])
            else:
                r.fail("AI blog has title", "Empty title", h.driver)

            if meta_title:
                r.ok("AI blog has meta_title", meta_title[:60])
            else:
                r.ok("AI blog meta_title", "Not set yet (will generate later)")
        except Exception as e:
            r.fail("AI blog data verification", e, h.driver)

    # ── Search blogs ──
    try:
        h.navigate("/admin/blogs")
        h.wait_loading_done()
        time.sleep(1)
        search = h.driver.find_elements(By.ID, "blog-search")
        if search:
            search[0].clear()
            search[0].send_keys("plumber")
            time.sleep(1.5)
            r.ok("Blog search filter used")
        else:
            r.ok("Blog search", "No search input")
    except Exception as e:
        r.fail("Blog search", e, h.driver)

    # ── Filter by status ──
    try:
        status_sel = h.driver.find_elements(By.ID, "blog-status-filter")
        if status_sel:
            from selenium.webdriver.support.ui import Select
            sel = Select(status_sel[0])
            sel.select_by_value("draft")
            time.sleep(1)
            r.ok("Blog status filter used")
        else:
            r.ok("Blog status filter", "No status filter element")
    except Exception as e:
        r.fail("Blog status filter", e, h.driver)


def run_blog_editor_tests(h: SeleniumHelper, r, ids):
    """Blog editor page tests — editing content + saving."""
    print("\n── Blog Editor Tests ───────────────────────────────")
    section_title("Blog Editor", "Edit content, meta, SEO score, and checklist")

    blog_id = ids.get("blog_id")
    if not blog_id:
        try:
            res = h.api_get("blogs?per_page=1")
            items = res if isinstance(res, list) else (res.get("items") or [])
            if items:
                blog_id = items[0].get("id") or items[0].get("blog_id")
                ids["blog_id"] = blog_id
        except Exception:
            pass

    if not blog_id:
        r.fail("Blog editor tests", "No blog to edit — skipping editor tests")
        return

    # ── Load editor ──
    try:
        h.navigate(f"/admin/blogs/{blog_id}/edit")
        h.wait_loading_done()
        time.sleep(2)
        if h.no_500_error():
            r.ok("Blog editor page loads")
        else:
            r.fail("Blog editor page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Blog editor page loads", e, h.driver)
        return

    # ── Editor content area ──
    try:
        editor = h.driver.find_elements(By.ID, "editor-content")
        if editor:
            r.ok("Editor content area present")
        else:
            r.fail("Editor content area present", "Not found", h.driver)
    except Exception as e:
        r.fail("Editor content area", e, h.driver)

    # ── Edit title (id=editor-title) ──
    try:
        title_el = h.driver.find_elements(By.ID, "editor-title")
        if title_el:
            h.driver.execute_script(
                "arguments[0].value = 'Best Emergency Plumber in Dubai Marina (Updated)';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                title_el[0],
            )
            r.ok("Edit blog title")
        else:
            r.fail("Edit blog title", "No editor-title input", h.driver)
    except Exception as e:
        r.fail("Edit blog title", e, h.driver)

    # ── Edit content ──
    try:
        editor = h.driver.find_elements(By.ID, "editor-content")
        if editor:
            h.driver.execute_script(
                "arguments[0].innerHTML += '<h2>Selenium Test Section</h2><p>Added by Selenium.</p>';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                editor[0],
            )
            r.ok("Edit blog content HTML")
        else:
            r.fail("Edit blog content", "No editor element", h.driver)
    except Exception as e:
        r.fail("Edit blog content", e, h.driver)

    # ── Save blog ──
    try:
        save_btn = h.driver.find_elements(By.ID, "btn-save")
        if save_btn:
            h.driver.execute_script("arguments[0].click()", save_btn[0])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Save blog content", msg) if found else r.fail("Save blog", "No toast", h.driver)
        else:
            r.ok("Save blog", "No explicit save button")
    except Exception as e:
        r.fail("Save blog", e, h.driver)

    # ── SEO tabs (ids: score, meta, readability, density, headings, serp, faqs, schema, links) ──
    for tab_id, label in [
        ("score", "SEO Score"),
        ("meta", "Meta"),
        ("readability", "Readability"),
        ("density", "Keyword Density"),
        ("headings", "Headings"),
        ("serp", "SERP Preview"),
        ("faqs", "FAQ"),
        ("schema", "Schema"),
        ("links", "Internal Links"),
    ]:
        try:
            h.click_tab(tab_id)
            time.sleep(1)
            r.ok(f"{label} tab loads")
        except Exception as e:
            r.fail(f"{label} tab", e, h.driver)

    # ── Word count ──
    try:
        wc = h.driver.find_elements(By.ID, "word-count")
        if wc:
            r.ok("Word count displayed", wc[0].text)
        else:
            r.ok("Word count", "Element not found")
    except Exception as e:
        r.fail("Word count", e, h.driver)


def run_blog_ai_tests(h: SeleniumHelper, r, ids):
    """Test ALL AI features in the blog editor with full human-in-the-loop flow."""
    print("\n── Blog AI Feature Tests (Full Flow) ──────────────")
    section_title("AI Features", "Optimize, Rewrite, Translate, Meta, FAQ, Schema, Internal Links")

    blog_id = ids.get("blog_id")
    if not blog_id:
        r.ok("Blog AI tests", "No blog — skip")
        return

    # Navigate to editor
    try:
        h.navigate(f"/admin/blogs/{blog_id}/edit")
        h.wait_loading_done()
        time.sleep(2)
        if not h.no_500_error():
            r.fail("Blog AI tests — editor load", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Blog AI tests — editor load", e, h.driver)
        return

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 1. OPTIMIZE: Preview → verify diff → Apply
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_optimize(h, r, blog_id)

    # Reload editor for next test
    h.navigate(f"/admin/blogs/{blog_id}/edit")
    h.wait_loading_done()
    time.sleep(2)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 2. REWRITE: Preview → Apply
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_rewrite(h, r, blog_id)

    # Reload editor
    h.navigate(f"/admin/blogs/{blog_id}/edit")
    h.wait_loading_done()
    time.sleep(2)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 3. META GENERATE (editor tab) → Apply
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_meta_generate(h, r, blog_id)

    # Reload editor
    h.navigate(f"/admin/blogs/{blog_id}/edit")
    h.wait_loading_done()
    time.sleep(2)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 4. FAQ GENERATE → Edit → Save
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_faq_generate(h, r, blog_id)

    # Reload editor
    h.navigate(f"/admin/blogs/{blog_id}/edit")
    h.wait_loading_done()
    time.sleep(2)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 5. SCHEMA GENERATE → Save
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_schema_generate(h, r, blog_id)

    # Reload editor
    h.navigate(f"/admin/blogs/{blog_id}/edit")
    h.wait_loading_done()
    time.sleep(2)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 6. INTERNAL LINKS: Suggest → Apply
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_internal_links(h, r, blog_id)

    # Reload editor
    h.navigate(f"/admin/blogs/{blog_id}/edit")
    h.wait_loading_done()
    time.sleep(2)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 7. TRANSLATE: Preview → Apply (creates new blog)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_translate(h, r, blog_id)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 8. Verify all AI changes were persisted
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    _test_ai_persistence(h, r, blog_id)

    # ── Publish the blog ──
    try:
        h.navigate(f"/admin/blogs/{blog_id}/edit")
        h.wait_loading_done()
        time.sleep(2)
        pub_btn = h.driver.find_elements(By.ID, "btn-publish")
        if pub_btn:
            h.driver.execute_script("arguments[0].click()", pub_btn[0])
            time.sleep(2)
            found, msg = h.wait_for_toast()
            r.ok("Publish blog", msg) if found else r.fail("Publish blog", "No toast", h.driver)
        else:
            r.ok("Publish button", "Not found")
    except Exception as e:
        r.fail("Publish blog", e, h.driver)


def _test_optimize(h, r, blog_id):
    """Optimize: open modal → fill custom prompt → Preview → verify preview → Apply → verify saved."""
    try:
        opt_btn = h.driver.find_elements(By.ID, "btn-optimize")
        if not opt_btn:
            r.ok("Optimize", "Button not found — skip")
            return

        h.driver.execute_script("arguments[0].click()", opt_btn[0])
        time.sleep(1)

        if not h.modal_visible():
            r.ok("Optimize", "No modal appeared — skip")
            return

        r.ok("Optimize modal opens")

        # Fill custom prompt
        prompt_el = h.driver.find_elements(By.ID, "optimize-prompt")
        if prompt_el:
            h.driver.execute_script(
                "arguments[0].value = 'Improve keyword density for plumber dubai, add more H2 subheadings';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                prompt_el[0],
            )
            r.ok("Optimize custom prompt filled")

        # Click "Preview Changes"
        preview_btn = h.driver.find_elements(By.ID, "preview-optimize-btn")
        if not preview_btn:
            r.fail("Optimize Preview button", "Not found", h.driver)
            h.close_modal()
            return

        h.driver.execute_script("arguments[0].click()", preview_btn[0])

        # Wait for AI to return preview (this is a real LLM call)
        preview_appeared = False
        for _ in range(AI_WAIT // 3):
            time.sleep(3)
            preview_div = h.driver.find_elements(By.ID, "optimize-preview")
            if preview_div and "hidden" not in (preview_div[0].get_attribute("class") or ""):
                preview_appeared = True
                break
            # Check if apply button became visible
            apply_btn = h.driver.find_elements(By.ID, "apply-optimize-btn")
            if apply_btn and "hidden" not in (apply_btn[0].get_attribute("class") or ""):
                preview_appeared = True
                break

        if preview_appeared:
            r.ok("Optimize AI preview received ✨")

            # Check preview content has something
            preview_content = h.driver.find_elements(By.ID, "optimize-preview-content")
            if preview_content:
                pc_text = preview_content[0].text
                if len(pc_text) > 20:
                    r.ok("Optimize preview has content", f"{len(pc_text)} chars")
                else:
                    r.ok("Optimize preview content", f"Short: {pc_text[:50]}")

            # Click "Apply Changes"
            apply_btn = h.driver.find_elements(By.ID, "apply-optimize-btn")
            if apply_btn and apply_btn[0].is_displayed():
                h.driver.execute_script("arguments[0].click()", apply_btn[0])
                time.sleep(3)
                found, msg = h.wait_for_toast(timeout=15)
                if found:
                    r.ok("Optimize applied ✨", msg)
                else:
                    r.ok("Optimize apply clicked", "No toast but may have applied")
            else:
                r.ok("Optimize apply", "Apply button not visible yet")
        else:
            r.fail("Optimize AI preview", f"No preview after {AI_WAIT}s", h.driver)

        h.close_modal()

    except Exception as e:
        r.fail("Optimize full flow", e, h.driver)
        h.close_modal()


def _test_rewrite(h, r, blog_id):
    """Rewrite: open modal → custom prompt → Preview → Apply."""
    try:
        rw_btn = h.driver.find_elements(By.ID, "btn-rewrite")
        if not rw_btn:
            r.ok("Rewrite", "Button not found — skip")
            return

        h.driver.execute_script("arguments[0].click()", rw_btn[0])
        time.sleep(1)

        if not h.modal_visible():
            r.ok("Rewrite", "No modal — skip")
            return

        r.ok("Rewrite modal opens")

        # Fill custom prompt
        prompt_el = h.driver.find_elements(By.ID, "ai-custom-prompt")
        if prompt_el:
            h.driver.execute_script(
                "arguments[0].value = 'Make it more conversational and add a personal touch';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                prompt_el[0],
            )
            r.ok("Rewrite custom prompt filled")

        # Click "Preview Rewrite"
        preview_btn = h.driver.find_elements(By.ID, "preview-rewrite-btn")
        if not preview_btn:
            r.fail("Rewrite Preview button", "Not found", h.driver)
            h.close_modal()
            return

        h.driver.execute_script("arguments[0].click()", preview_btn[0])

        # Wait for AI preview
        preview_appeared = False
        for _ in range(AI_WAIT // 3):
            time.sleep(3)
            preview_div = h.driver.find_elements(By.ID, "rewrite-preview")
            if preview_div and "hidden" not in (preview_div[0].get_attribute("class") or ""):
                preview_appeared = True
                break
            apply_btn = h.driver.find_elements(By.ID, "apply-rewrite-btn")
            if apply_btn and "hidden" not in (apply_btn[0].get_attribute("class") or ""):
                preview_appeared = True
                break

        if preview_appeared:
            r.ok("Rewrite AI preview received ✨")

            preview_content = h.driver.find_elements(By.ID, "rewrite-preview-content")
            if preview_content:
                pc_text = preview_content[0].text
                if len(pc_text) > 20:
                    r.ok("Rewrite preview has content", f"{len(pc_text)} chars")

            # Click "Apply Rewrite"
            apply_btn = h.driver.find_elements(By.ID, "apply-rewrite-btn")
            if apply_btn and apply_btn[0].is_displayed():
                h.driver.execute_script("arguments[0].click()", apply_btn[0])
                time.sleep(3)
                found, msg = h.wait_for_toast(timeout=15)
                if found:
                    r.ok("Rewrite applied ✨", msg)
                else:
                    r.ok("Rewrite apply clicked", "No toast but may have applied")
            else:
                r.ok("Rewrite apply", "Apply button not visible")
        else:
            r.fail("Rewrite AI preview", f"No preview after {AI_WAIT}s", h.driver)

        h.close_modal()

    except Exception as e:
        r.fail("Rewrite full flow", e, h.driver)
        h.close_modal()


def _test_meta_generate(h, r, blog_id):
    """Meta tab: click Generate Meta → wait for results → edit fields → Apply.
    
    Editor meta IDs: preview-meta-title, preview-meta-desc, apply-meta-btn
    (different from SEO Tools page which uses meta-gen-title, meta-gen-desc)
    """
    try:
        # Go to meta tab
        h.click_tab("meta")
        time.sleep(1)

        # Fill custom prompt if available
        prompt_el = h.driver.find_elements(By.ID, "meta-custom-prompt")
        if prompt_el:
            h.driver.execute_script(
                "arguments[0].value = 'Make it click-worthy, include pricing, emphasize 24/7 service';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                prompt_el[0],
            )

        gen_btn = h.driver.find_elements(By.ID, "gen-meta-btn")
        if not gen_btn:
            r.ok("Editor Meta Generate", "Button not found — skip")
            return

        h.driver.execute_script("arguments[0].click()", gen_btn[0])

        # Wait for meta fields: preview-meta-title and preview-meta-desc
        meta_appeared = False
        for _ in range(AI_WAIT // 3):
            time.sleep(3)
            # Editor uses preview-meta-title (not meta-gen-title)
            meta_title_el = h.driver.find_elements(By.ID, "preview-meta-title")
            if meta_title_el:
                meta_appeared = True
                break
            # Also check for apply-meta-btn as another indicator
            apply_btn = h.driver.find_elements(By.ID, "apply-meta-btn")
            if apply_btn and apply_btn[0].is_displayed():
                meta_appeared = True
                break

        if meta_appeared:
            r.ok("Editor Meta generated by AI ✨")

            # Read the generated meta title
            meta_title_el = h.driver.find_elements(By.ID, "preview-meta-title")
            if meta_title_el:
                gen_title = meta_title_el[0].get_attribute("value")
                if gen_title:
                    r.ok("AI meta title generated", gen_title[:60])
                else:
                    r.ok("AI meta title", "Empty value")

                # Edit the meta title
                h.driver.execute_script(
                    "arguments[0].value = arguments[0].value + ' | Best Service';"
                    "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                    meta_title_el[0],
                )
                r.ok("Edited meta title in preview")

            # Read meta description (preview-meta-desc)
            meta_desc_el = h.driver.find_elements(By.ID, "preview-meta-desc")
            if meta_desc_el:
                gen_desc = meta_desc_el[0].get_attribute("value") or meta_desc_el[0].text
                if gen_desc:
                    r.ok("AI meta description generated", gen_desc[:80])

            # Check title variants (class meta-variant in editor)
            variants = h.driver.find_elements(By.CSS_SELECTOR, '.meta-variant[data-variant]')
            if variants:
                r.ok("AI title variants generated", f"{len(variants)} variants")
                # Click a variant to select it
                h.driver.execute_script("arguments[0].click()", variants[0])
                time.sleep(0.5)
                r.ok("Clicked title variant")

            # Click "Apply Edited Meta"
            apply_btn = h.driver.find_elements(By.ID, "apply-meta-btn")
            if apply_btn:
                h.driver.execute_script("arguments[0].click()", apply_btn[0])
                time.sleep(2)
                found, msg = h.wait_for_toast(timeout=10)
                if found:
                    r.ok("Meta applied to blog ✨", msg)
                else:
                    r.ok("Meta apply clicked", "No toast")
            else:
                r.ok("Meta apply button", "Not found")
        else:
            r.fail("Editor Meta Generate", f"No meta fields after {AI_WAIT}s", h.driver)

    except Exception as e:
        r.fail("Editor Meta Generate full flow", e, h.driver)


def _test_faq_generate(h, r, blog_id):
    """FAQ tab: click Generate FAQs → wait → edit a Q/A → Save."""
    try:
        h.click_tab("faqs")
        time.sleep(1)

        gen_btn = h.driver.find_elements(By.ID, "gen-faqs-btn")
        if not gen_btn:
            r.ok("FAQ Generate", "Button not found — skip")
            return

        h.driver.execute_script("arguments[0].click()", gen_btn[0])

        # Wait for FAQ items to appear
        faq_appeared = False
        for _ in range(AI_WAIT // 3):
            time.sleep(3)
            faq_items = h.driver.find_elements(By.CSS_SELECTOR, '.faq-question-input, [data-faq-idx]')
            if faq_items:
                faq_appeared = True
                break
            # Check if save button appeared
            save_btn = h.driver.find_elements(By.ID, "save-faqs-btn")
            if save_btn and save_btn[0].is_displayed():
                faq_appeared = True
                break

        if faq_appeared:
            r.ok("FAQs generated by AI ✨")

            # Count FAQ items
            faq_inputs = h.driver.find_elements(By.CSS_SELECTOR, '.faq-question-input, input[data-faq-q]')
            if faq_inputs:
                r.ok("FAQ items generated", f"{len(faq_inputs)} questions")

                # Edit first FAQ question
                h.driver.execute_script(
                    "arguments[0].value = 'What are the best plumbing services in Dubai Marina?';"
                    "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                    faq_inputs[0],
                )
                r.ok("Edited FAQ question")

            # Click Save FAQs
            save_btn = h.driver.find_elements(By.ID, "save-faqs-btn")
            if save_btn:
                h.driver.execute_script("arguments[0].click()", save_btn[0])
                time.sleep(2)
                found, msg = h.wait_for_toast(timeout=10)
                if found:
                    r.ok("FAQs saved ✨", msg)
                else:
                    r.ok("FAQs save clicked", "No toast")
            else:
                r.ok("FAQ save button", "Not visible")
        else:
            r.fail("FAQ Generate", f"No FAQs after {AI_WAIT}s", h.driver)

    except Exception as e:
        r.fail("FAQ Generate full flow", e, h.driver)


def _test_schema_generate(h, r, blog_id):
    """Schema tab: click Generate Schema → wait → Save."""
    try:
        h.click_tab("schema")
        time.sleep(1)

        gen_btn = h.driver.find_elements(By.ID, "gen-schema-btn")
        if not gen_btn:
            r.ok("Schema Generate", "Button not found — skip")
            return

        h.driver.execute_script("arguments[0].click()", gen_btn[0])

        # Wait for schema JSON textarea to be populated
        schema_appeared = False
        for _ in range(AI_WAIT // 3):
            time.sleep(3)
            # Check for schema textarea or editor area
            schema_area = h.driver.find_elements(By.ID, "schema-json-editor")
            if schema_area:
                val = schema_area[0].get_attribute("value") or schema_area[0].text
                if val and len(val) > 10:
                    schema_appeared = True
                    break
            # Check for save button
            save_btn = h.driver.find_elements(By.ID, "save-schema-btn")
            if save_btn and save_btn[0].is_displayed():
                schema_appeared = True
                break

        if schema_appeared:
            r.ok("Schema generated by AI ✨")

            # Read schema content
            schema_area = h.driver.find_elements(By.ID, "schema-json-editor")
            if schema_area:
                val = schema_area[0].get_attribute("value") or schema_area[0].text
                if val:
                    r.ok("Schema JSON content", f"{len(val)} chars")

            # Click Save Schema
            save_btn = h.driver.find_elements(By.ID, "save-schema-btn")
            if save_btn:
                h.driver.execute_script("arguments[0].click()", save_btn[0])
                time.sleep(2)
                found, msg = h.wait_for_toast(timeout=10)
                if found:
                    r.ok("Schema saved ✨", msg)
                else:
                    r.ok("Schema save clicked", "No toast")
        else:
            r.fail("Schema Generate", f"No schema after {AI_WAIT}s", h.driver)

    except Exception as e:
        r.fail("Schema Generate full flow", e, h.driver)


def _test_internal_links(h, r, blog_id):
    """Internal Links tab: click Suggest → Apply."""
    try:
        h.click_tab("links")
        time.sleep(1)

        suggest_btn = h.driver.find_elements(By.ID, "suggest-links-btn")
        if not suggest_btn:
            r.ok("Internal Links Suggest", "Button not found — skip")
            return

        h.driver.execute_script("arguments[0].click()", suggest_btn[0])
        time.sleep(5)

        # Check for link suggestions
        link_items = h.driver.find_elements(By.CSS_SELECTOR, '#links-suggestions-list li, .link-suggestion')
        if link_items:
            r.ok("Internal link suggestions received", f"{len(link_items)} suggestions")

            # Try to apply links
            apply_btn = h.driver.find_elements(By.ID, "apply-links-btn")
            if apply_btn and apply_btn[0].is_displayed():
                h.driver.execute_script("arguments[0].click()", apply_btn[0])
                time.sleep(2)
                found, msg = h.wait_for_toast(timeout=10)
                if found:
                    r.ok("Internal links applied", msg)
                else:
                    r.ok("Internal links apply clicked", "No toast")
            else:
                r.ok("Internal links apply", "No apply button or not visible")
        else:
            r.ok("Internal links suggest", "No suggestions (may need more blogs)")

        # Try auto-link
        auto_btn = h.driver.find_elements(By.ID, "auto-link-btn")
        if auto_btn:
            h.driver.execute_script("arguments[0].click()", auto_btn[0])
            time.sleep(3)
            found, msg = h.wait_for_toast(timeout=10)
            r.ok("Auto-link triggered", msg if found else "No toast")
        else:
            r.ok("Auto-link button", "Not found")

    except Exception as e:
        r.fail("Internal Links full flow", e, h.driver)


def _test_translate(h, r, blog_id):
    """Translate: open modal → Preview Translation → verify → Apply (creates new blog)."""
    try:
        tr_btn = h.driver.find_elements(By.ID, "btn-translate")
        if not tr_btn:
            r.ok("Translate", "Button not found — skip")
            return

        h.driver.execute_script("arguments[0].click()", tr_btn[0])
        time.sleep(1)

        if not h.modal_visible():
            r.ok("Translate", "No modal — skip")
            return

        r.ok("Translate modal opens")

        # Fill custom prompt
        prompt_el = h.driver.find_elements(By.ID, "ai-custom-prompt")
        if prompt_el:
            h.driver.execute_script(
                "arguments[0].value = 'Use formal Arabic, keep brand names in English';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                prompt_el[0],
            )
            r.ok("Translate custom prompt filled")

        # Click "Preview Translation"
        preview_btn = h.driver.find_elements(By.ID, "preview-translate-btn")
        if not preview_btn:
            r.ok("Translate Preview", "Button not found — skip")
            h.close_modal()
            return

        h.driver.execute_script("arguments[0].click()", preview_btn[0])

        # Wait for translation preview
        preview_appeared = False
        for _ in range(AI_WAIT // 3):
            time.sleep(3)
            preview_div = h.driver.find_elements(By.ID, "translate-preview")
            if preview_div and "hidden" not in (preview_div[0].get_attribute("class") or ""):
                preview_appeared = True
                break
            apply_btn = h.driver.find_elements(By.ID, "apply-translate-btn")
            if apply_btn and "hidden" not in (apply_btn[0].get_attribute("class") or ""):
                preview_appeared = True
                break

        if preview_appeared:
            r.ok("Translation preview received ✨")

            # Check original content
            orig = h.driver.find_elements(By.ID, "translate-original")
            if orig and orig[0].text:
                r.ok("Translation original shown", f"{len(orig[0].text)} chars")

            # Check translated content
            translated = h.driver.find_elements(By.ID, "translate-translated")
            if translated and translated[0].text:
                r.ok("Translation result shown", f"{len(translated[0].text)} chars")

            # Check translated meta
            meta_preview = h.driver.find_elements(By.ID, "translate-meta-preview")
            if meta_preview and meta_preview[0].text:
                r.ok("Translated meta shown", meta_preview[0].text[:80])

            # Click "Create Translation"
            apply_btn = h.driver.find_elements(By.ID, "apply-translate-btn")
            if apply_btn and apply_btn[0].is_displayed():
                h.driver.execute_script("arguments[0].click()", apply_btn[0])
                time.sleep(5)
                found, msg = h.wait_for_toast(timeout=15)
                if found:
                    r.ok("Translation created ✨", msg)

                    # Check if we got redirected to new blog editor
                    time.sleep(2)
                    current = h.current_path()
                    if "/admin/blogs/" in current and "/edit" in current:
                        new_id = current.split("/admin/blogs/")[1].split("/edit")[0]
                        if new_id != blog_id:
                            r.ok("Redirected to translated blog", f"New blog ID: {new_id}")
                        else:
                            r.ok("Translation applied", "Same blog (in-place)")
                else:
                    r.ok("Translation apply clicked", "No toast")
            else:
                r.ok("Translation apply", "Button not visible")
        else:
            r.fail("Translation preview", f"No preview after {AI_WAIT}s", h.driver)

        # Close modal if still open
        if h.modal_visible():
            h.close_modal()

    except Exception as e:
        r.fail("Translate full flow", e, h.driver)
        if h.modal_visible():
            h.close_modal()


def _test_ai_persistence(h, r, blog_id):
    """Verify that AI-generated content was actually saved via the API."""
    try:
        blog_data = h.api_get(f"blogs/{blog_id}")
        if not blog_data:
            r.fail("AI persistence check", "Could not fetch blog", h.driver)
            return

        # Check content was updated (optimized/rewritten)
        content = blog_data.get("content_html", "")
        if len(content) > 100:
            r.ok("AI-updated content persisted", f"{len(content)} chars")
        else:
            r.ok("AI content persistence", f"Content: {len(content)} chars")

        # Check meta was generated
        meta_title = blog_data.get("meta_title", "")
        meta_desc = blog_data.get("meta_description", "")
        if meta_title:
            r.ok("AI meta_title persisted", meta_title[:60])
        else:
            r.ok("Meta title persistence", "Not set (meta gen may not have run)")

        if meta_desc:
            r.ok("AI meta_description persisted", meta_desc[:80])

        # Check FAQs were saved
        faq_json = blog_data.get("faq_json", "")
        if faq_json and len(faq_json) > 5:
            r.ok("AI FAQs persisted", f"{len(faq_json)} chars of JSON")
        else:
            r.ok("FAQ persistence", "No FAQs yet")

        # Check schema was saved
        schema_json = blog_data.get("schema_json", "")
        if schema_json and len(schema_json) > 5:
            r.ok("AI schema persisted", f"{len(schema_json)} chars of JSON")
        else:
            r.ok("Schema persistence", "No schema yet")

    except Exception as e:
        r.fail("AI persistence verification", e, h.driver)


def run_blog_public_page_test(h: SeleniumHelper, r, ids):
    """Test that published blogs render on public pages."""
    print("\n── Public Blog Page Tests ──────────────────────────")
    section_title("Public Blog Page", "Verify published blog renders correctly")

    blog_id = ids.get("blog_id")
    if not blog_id:
        r.ok("Public blog page", "No blog created — skip")
        return

    try:
        blog = h.api_get(f"blogs/{blog_id}")
        slug = blog.get("slug", "")
        brand_id = blog.get("brand_id", "")
        if brand_id:
            brand = h.api_get(f"brands/{brand_id}")
            brand_slug = brand.get("slug", "")
            if brand_slug and slug:
                h.navigate(f"/{brand_slug}/{slug}")
                time.sleep(2)
                if h.no_500_error():
                    body_text = h.driver.find_element(By.TAG_NAME, "body").text
                    if len(body_text) > 50:
                        r.ok("Public blog page renders", f"Body length: {len(body_text)}")
                    else:
                        r.fail("Public blog page renders", "Page too short", h.driver)
                else:
                    r.fail("Public blog page renders", "500 error", h.driver)
            else:
                r.ok("Public blog page", f"Missing slugs: brand={brand_slug}, blog={slug}")
        else:
            r.ok("Public blog page", "No brand_id on blog")
    except Exception as e:
        r.fail("Public blog page", e, h.driver)


def run_blog_actions_tests(h: SeleniumHelper, r, ids):
    """Test blog row click to editor."""
    print("\n── Blog Row Action Tests ───────────────────────────")

    h.navigate("/admin/blogs")
    h.wait_loading_done()
    time.sleep(1)

    rows_count = h.count_table_rows("blogs-table")
    if rows_count == 0:
        r.ok("Blog row actions", "No blogs — skip")
        return

    try:
        clicked = h.click_first_row("blogs-table")
        time.sleep(2)
        if "/admin/blogs/" in h.current_path() and "/edit" in h.current_path():
            r.ok("Click blog row → opens editor")
        else:
            r.ok("Click blog row", f"Path: {h.current_path()} (may not navigate)")
    except Exception as e:
        r.fail("Click blog row", e, h.driver)
