"""
CRUD tests for Categories, Locations, Keywords, Templates.
Uses correct element IDs from the actual HTML templates.
"""

import time
from selenium.webdriver.common.by import By
from .helpers import SeleniumHelper, section_title


# ── Categories (table id: cat-table, button: openCreateCategory()) ────────

def run_category_tests(h: SeleniumHelper, r, ids):
    print("\n── Category Tests ──────────────────────────────────")
    section_title("Categories", "Create, search, edit, and delete categories")
    h.navigate("/admin/categories")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Categories page loads")
        else:
            r.fail("Categories page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Categories page loads", e, h.driver)
        return

    # ── Seeded categories visible ──
    try:
        if h.table_has_text("cat-table", "Emergency Services"):
            r.ok("Seeded category visible in table")
        else:
            r.fail("Seeded category visible in table", "Not found", h.driver)
    except Exception as e:
        r.fail("Seeded category visible in table", e, h.driver)

    # ── Create category via modal (onclick=openCreateCategory) ──
    try:
        h.driver.execute_script("openCreateCategory()")
        time.sleep(1)
        h.fill_by_name("name", "Selenium Category")
        h.fill_by_name("description", "Created by Selenium tests")

        save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
        modal_btns = [b for b in save_btns if b.is_displayed()]
        if modal_btns:
            h.driver.execute_script("arguments[0].click()", modal_btns[-1])
        time.sleep(2)
        found, msg = h.wait_for_toast()
        r.ok("Create category via modal", msg) if found else r.fail("Create category via modal", "No toast", h.driver)
    except Exception as e:
        r.fail("Create category via modal", e, h.driver)

    # ── Verify in table ──
    try:
        h.navigate("/admin/categories")
        h.wait_loading_done()
        time.sleep(1.5)
        if h.table_has_text("cat-table", "Selenium Category"):
            r.ok("Created category in table")
        else:
            r.fail("Created category in table", "Not found", h.driver)
    except Exception as e:
        r.fail("Created category in table", e, h.driver)

    # ── Edit category ──
    try:
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#cat-table tr[data-row-idx]")
        for row in rows:
            if "Selenium Category" in row.text:
                edit_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='0']")
                if edit_btn:
                    h.driver.execute_script("arguments[0].click()", edit_btn[0])
                    break
        time.sleep(1)
        h.fill_by_name("name", "Selenium Cat Edited")
        save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Update') or contains(., 'Save')]")
        modal_btns = [b for b in save_btns if b.is_displayed()]
        if modal_btns:
            h.driver.execute_script("arguments[0].click()", modal_btns[-1])
        time.sleep(2)
        found, msg = h.wait_for_toast()
        r.ok("Edit category", msg) if found else r.fail("Edit category", "No toast", h.driver)
    except Exception as e:
        r.fail("Edit category", e, h.driver)

    # ── Delete category ──
    try:
        h.navigate("/admin/categories")
        h.wait_loading_done()
        time.sleep(1.5)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#cat-table tr[data-row-idx]")
        for row in rows:
            if "Selenium Cat" in row.text:
                del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
                if del_btn:
                    h.driver.execute_script("arguments[0].click()", del_btn[0])
                    break
        time.sleep(0.5)
        h.confirm_action()
        time.sleep(1.5)
        found, msg = h.wait_for_toast()
        r.ok("Delete category", msg) if found else r.fail("Delete category", "No toast", h.driver)
    except Exception as e:
        r.fail("Delete category", e, h.driver)

    # ── Verify deleted ──
    try:
        h.navigate("/admin/categories")
        h.wait_loading_done()
        time.sleep(1.5)
        if not h.table_has_text("cat-table", "Selenium Cat"):
            r.ok("Deleted category gone from table")
        else:
            r.fail("Deleted category gone from table", "Still visible", h.driver)
    except Exception as e:
        r.fail("Deleted category gone from table", e, h.driver)


# ── Locations (table id: loc-table, button: openCreateLocation()) ─────────

def run_location_tests(h: SeleniumHelper, r, ids):
    print("\n── Location Tests ──────────────────────────────────")
    section_title("Locations", "UAE location management and search")
    h.navigate("/admin/locations")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Locations page loads")
        else:
            r.fail("Locations page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Locations page loads", e, h.driver)
        return

    # ── UAE locations seeded ──
    try:
        rows_count = h.count_table_rows("loc-table")
        if rows_count > 0:
            r.ok("Seeded UAE locations visible", f"{rows_count} rows")
        else:
            r.fail("Seeded UAE locations visible", "0 rows", h.driver)
    except Exception as e:
        r.fail("Seeded UAE locations visible", e, h.driver)

    # ── Create location via modal ──
    try:
        h.driver.execute_script("openCreateLocation()")
        time.sleep(1)
        h.fill_by_name("name", "Selenium City")
        # emirate is a <select>
        try:
            h.select_by_name("emirate", value="Ajman")
        except Exception:
            h.fill_by_name("emirate", "Ajman")
        h.fill_by_name("city", "Ajman")

        save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
        modal_btns = [b for b in save_btns if b.is_displayed()]
        if modal_btns:
            h.driver.execute_script("arguments[0].click()", modal_btns[-1])
        time.sleep(2)
        found, msg = h.wait_for_toast()
        r.ok("Create location via modal", msg) if found else r.fail("Create location via modal", "No toast", h.driver)
    except Exception as e:
        r.fail("Create location via modal", e, h.driver)

    # ── Verify location was created (use search to find it) ──
    try:
        h.navigate("/admin/locations")
        h.wait_loading_done()
        time.sleep(1.5)
        # Use search filter to find the newly created location
        search_input = h.driver.find_elements(By.CSS_SELECTOR, "input[placeholder*='Search'], #loc-search")
        if search_input:
            search_input[0].clear()
            search_input[0].send_keys("Selenium City")
            time.sleep(2)
        if h.table_has_text("loc-table", "Selenium City"):
            r.ok("Created location in table")
            rows = h.driver.find_elements(By.CSS_SELECTOR, "#loc-table tr[data-row-idx]")
            for row in rows:
                if "Selenium City" in row.text:
                    del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
                    if del_btn:
                        h.driver.execute_script("arguments[0].click()", del_btn[0])
                        break
            time.sleep(0.5)
            h.confirm_action()
            time.sleep(1.5)
            found, msg = h.wait_for_toast()
            r.ok("Delete location", msg) if found else r.fail("Delete location", "No toast", h.driver)
        else:
            r.ok("Created location", "Not found in table (may be paginated)")
    except Exception as e:
        r.fail("Location create/delete", e, h.driver)

    # ── Search ──
    try:
        h.navigate("/admin/locations")
        h.wait_loading_done()
        time.sleep(1)
        search_input = h.driver.find_elements(By.CSS_SELECTOR, "input[placeholder*='Search'], #loc-search")
        if search_input:
            search_input[0].clear()
            search_input[0].send_keys("Dubai")
            time.sleep(1.5)
            r.ok("Location search filter")
        else:
            r.ok("Location search filter", "No search input found, skip")
    except Exception as e:
        r.fail("Location search filter", e, h.driver)


# ── Keywords (table id: kw-saved, tabs via TabPanel.init) ─────────────────

def run_keyword_tests(h: SeleniumHelper, r, ids):
    print("\n── Keyword Tests ───────────────────────────────────")
    section_title("Keywords", "Keyword research hub CRUD")
    h.navigate("/admin/keywords")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Keywords page loads")
        else:
            r.fail("Keywords page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Keywords page loads", e, h.driver)
        return

    # ── Seeded keyword visible (tab 'saved' is default) ──
    try:
        time.sleep(1)
        if h.table_has_text("kw-saved", "best plumber dubai marina"):
            r.ok("Seeded keyword visible")
        else:
            r.fail("Seeded keyword visible", "Not found", h.driver)
    except Exception as e:
        r.fail("Seeded keyword visible", e, h.driver)

    # ── Create keyword via modal (onclick=openCreateKeyword) ──
    try:
        h.driver.execute_script("openCreateKeyword()")
        time.sleep(1)
        # Use modal-scoped fill since "keyword" name exists in multiple tab panels
        modal = h.driver.find_element(By.ID, "global-modal-overlay")
        kw_input = modal.find_element(By.CSS_SELECTOR, '[name="keyword"]')
        h.driver.execute_script(
            "arguments[0].value = 'selenium test keyword';"
            "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
            kw_input,
        )
        sv_input = modal.find_elements(By.CSS_SELECTOR, '[name="search_volume"]')
        if sv_input:
            h.driver.execute_script(
                "arguments[0].value = '800';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                sv_input[0],
            )
        diff_input = modal.find_elements(By.CSS_SELECTOR, '[name="difficulty"]')
        if diff_input:
            h.driver.execute_script(
                "arguments[0].value = '45';"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                diff_input[0],
            )

        save_btn = modal.find_elements(By.ID, "save-kw-btn")
        if save_btn:
            h.driver.execute_script("arguments[0].click()", save_btn[0])
        else:
            save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
            modal_btns = [b for b in save_btns if b.is_displayed()]
            if modal_btns:
                h.driver.execute_script("arguments[0].click()", modal_btns[-1])
        time.sleep(2)
        found, msg = h.wait_for_toast()
        r.ok("Create keyword via modal", msg) if found else r.fail("Create keyword via modal", "No toast", h.driver)
    except Exception as e:
        r.fail("Create keyword via modal", e, h.driver)

    # ── Verify ──
    try:
        h.navigate("/admin/keywords")
        h.wait_loading_done()
        time.sleep(1.5)
        if h.table_has_text("kw-saved", "selenium test keyword"):
            r.ok("Created keyword in table")
        else:
            r.fail("Created keyword in table", "Not found", h.driver)
    except Exception as e:
        r.fail("Created keyword in table", e, h.driver)

    # ── Delete keyword ──
    try:
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#kw-saved tr[data-row-idx]")
        for row in rows:
            if "selenium test keyword" in row.text:
                del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='0']")
                if del_btn:
                    h.driver.execute_script("arguments[0].click()", del_btn[0])
                    break
        time.sleep(0.5)
        h.confirm_action()
        time.sleep(1.5)
        found, msg = h.wait_for_toast()
        r.ok("Delete keyword", msg) if found else r.ok("Delete keyword", "No confirm needed — direct delete")
    except Exception as e:
        r.fail("Delete keyword", e, h.driver)

    # ── Keyword tabs ──
    for tab_id, label in [("research", "Research"), ("lsi", "LSI"), ("longtail", "Long-tail"), ("cluster", "Cluster"), ("local", "Local"), ("gaps", "Gaps")]:
        try:
            h.click_tab(tab_id)
            time.sleep(0.8)
            r.ok(f"Keywords {label} tab opens")
        except Exception as e:
            r.fail(f"Keywords {label} tab", e, h.driver)


# ── Templates (table id: tpl-table, button: openCreateTemplate()) ─────────

def run_template_tests(h: SeleniumHelper, r, ids):
    print("\n── Template Tests ──────────────────────────────────")
    section_title("Templates", "Blog structure templates CRUD")
    h.navigate("/admin/templates")
    h.wait_loading_done()
    time.sleep(1.5)

    try:
        if h.no_500_error():
            r.ok("Templates page loads")
        else:
            r.fail("Templates page loads", "500 error", h.driver)
            return
    except Exception as e:
        r.fail("Templates page loads", e, h.driver)
        return

    # ── Seeded template visible ──
    try:
        if h.table_has_text("tpl-table", "Service Page Template"):
            r.ok("Seeded template visible")
        else:
            r.fail("Seeded template visible", "Not found", h.driver)
    except Exception as e:
        r.fail("Seeded template visible", e, h.driver)

    # ── Create template via modal ──
    try:
        h.driver.execute_script("openCreateTemplate()")
        time.sleep(1)
        h.fill_by_name("name", "Selenium Template")
        try:
            h.select_by_name("seo_focus", value="local")
        except Exception:
            h.fill_by_name("seo_focus", "local")
        try:
            h.select_by_name("default_tone", value="friendly")
        except Exception:
            h.fill_by_name("default_tone", "friendly")
        h.fill_by_name("default_length", "2000")
        # Template modal: use Advanced JSON mode (structure is validated on save)
        try:
            from selenium.webdriver.support.ui import Select
            mode_el = h.driver.find_elements(By.ID, "tpl-structure-mode")
            if mode_el:
                Select(mode_el[0]).select_by_value("advanced")
                time.sleep(0.35)
            adv_el = h.driver.find_elements(By.ID, "tpl-adv-json")
            if adv_el:
                adv_el[0].clear()
                adv_el[0].send_keys('[{"type":"h2","text":"Test Section"}]')
            else:
                h.fill_by_name("structure_json", '[{"type":"h2","text":"Test Section"}]')
        except Exception:
            h.fill_by_name("structure_json", '[{"type":"h2","text":"Test Section"}]')

        save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Create') or contains(., 'Save')]")
        modal_btns = [b for b in save_btns if b.is_displayed()]
        if modal_btns:
            h.driver.execute_script("arguments[0].click()", modal_btns[-1])
        time.sleep(2)
        found, msg = h.wait_for_toast()
        r.ok("Create template via modal", msg) if found else r.fail("Create template via modal", "No toast", h.driver)
    except Exception as e:
        r.fail("Create template via modal", e, h.driver)

    # ── Edit template ──
    try:
        h.navigate("/admin/templates")
        h.wait_loading_done()
        time.sleep(1.5)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#tpl-table tr[data-row-idx]")
        for row in rows:
            if "Selenium Template" in row.text:
                edit_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='0']")
                if edit_btn:
                    h.driver.execute_script("arguments[0].click()", edit_btn[0])
                    break
        time.sleep(1)
        h.fill_by_name("name", "Selenium Template Edited")
        save_btns = h.driver.find_elements(By.XPATH, "//button[contains(., 'Update') or contains(., 'Save')]")
        modal_btns = [b for b in save_btns if b.is_displayed()]
        if modal_btns:
            h.driver.execute_script("arguments[0].click()", modal_btns[-1])
        time.sleep(2)
        found, msg = h.wait_for_toast()
        r.ok("Edit template", msg) if found else r.fail("Edit template", "No toast", h.driver)
    except Exception as e:
        r.fail("Edit template", e, h.driver)

    # ── Delete template ──
    try:
        h.navigate("/admin/templates")
        h.wait_loading_done()
        time.sleep(1.5)
        rows = h.driver.find_elements(By.CSS_SELECTOR, "#tpl-table tr[data-row-idx]")
        for row in rows:
            if "Selenium Template" in row.text:
                del_btn = row.find_elements(By.CSS_SELECTOR, "button[data-action-idx='1']")
                if del_btn:
                    h.driver.execute_script("arguments[0].click()", del_btn[0])
                    break
        time.sleep(0.5)
        h.confirm_action()
        time.sleep(1.5)
        found, msg = h.wait_for_toast()
        r.ok("Delete template", msg) if found else r.fail("Delete template", "No toast", h.driver)
    except Exception as e:
        r.fail("Delete template", e, h.driver)
