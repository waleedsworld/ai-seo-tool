"""
Shared helpers for Selenium E2E tests.
SeleniumHelper wraps common Selenium operations.
TestResult tracks pass/fail/console-errors.
"""

import os
import time
import json
import requests as _requests
from datetime import datetime
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException,
    ElementClickInterceptedException, ElementNotInteractableException,
    StaleElementReferenceException,
)

# Recorder is optional — only used when --record is passed
_recorder = None

def set_recorder(recorder):
    """Set the global recorder instance (called from runner.py)."""
    global _recorder
    _recorder = recorder

def get_recorder():
    return _recorder


def section_title(title, subtitle="", duration=4):
    """Insert a sub-section title card if recording is active."""
    rec = get_recorder()
    if rec:
        rec.title_card(title, subtitle, duration=duration)

# ── Config ────────────────────────────────────────────────────────────────────
BASE_URL = "http://localhost:5051"
TIMEOUT = 12
LONG_TIMEOUT = 90
SCREENSHOT_DIR = "tests/screenshots"
LOG_FILE = "tests/selenium_error_log.json"


def set_base_url(url):
    global BASE_URL
    BASE_URL = url.rstrip("/")


# ── TestResult ────────────────────────────────────────────────────────────────

class TestResult:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.console_errors = []
        self.screenshots = []
        self.start_time = datetime.now()

    def ok(self, name, detail=""):
        self.passed.append({"test": name, "detail": detail, "time": datetime.now().isoformat()})
        print(f"  ✅ {name}" + (f" — {detail}" if detail else ""))

    def fail(self, name, error, driver=None):
        entry = {"test": name, "error": str(error), "time": datetime.now().isoformat()}
        self.failed.append(entry)
        print(f"  ❌ {name} — {error}")
        if driver:
            self._screenshot(driver, name)
            self._collect_console(driver)

    def _screenshot(self, driver, name):
        try:
            Path(SCREENSHOT_DIR).mkdir(parents=True, exist_ok=True)
            safe = name.replace(" ", "_").replace("/", "-").replace(":", "-")[:80]
            fname = f"{SCREENSHOT_DIR}/{safe}_{int(time.time())}.png"
            driver.save_screenshot(fname)
            self.screenshots.append(fname)
        except Exception:
            pass

    def _collect_console(self, driver):
        try:
            for entry in driver.get_log("browser"):
                if entry.get("level") in ("SEVERE", "WARNING"):
                    self.console_errors.append({
                        "level": entry["level"],
                        "message": entry.get("message", "")[:500],
                        "source": entry.get("source", ""),
                    })
        except Exception:
            pass

    def summary(self):
        elapsed = (datetime.now() - self.start_time).total_seconds()
        return {
            "total": len(self.passed) + len(self.failed),
            "passed": len(self.passed),
            "failed": len(self.failed),
            "elapsed_seconds": round(elapsed, 1),
            "console_errors": self.console_errors,
            "failed_tests": self.failed,
            "screenshots": self.screenshots,
        }


# ── SeleniumHelper ────────────────────────────────────────────────────────────

class SeleniumHelper:
    """Wraps common Selenium operations with error handling."""

    def __init__(self, driver, result):
        self.driver = driver
        self.result = result

    # ── Recording helpers ──

    def _highlight(self, element, action_text=""):
        """Highlight element if recorder is active."""
        rec = get_recorder()
        if rec and element is not None:
            rec.highlight_element(element, action_text)
            time.sleep(0.35)  # hold for capture

    def _unhighlight(self):
        """Remove highlight if recorder is active."""
        rec = get_recorder()
        if rec:
            rec.remove_highlight()

    # ── Navigation ──

    def navigate(self, path):
        rec = get_recorder()
        if rec:
            # Brief label on page before navigating
            try:
                self.driver.execute_script("""
                    var old = document.getElementById('__sel_nav_label');
                    if (old) old.remove();
                    var d = document.createElement('div');
                    d.id = '__sel_nav_label';
                    d.style.cssText = 'position:fixed;top:10px;left:50%;transform:translateX(-50%);padding:6px 20px;background:#FF3366;color:white;font-size:14px;font-weight:600;font-family:system-ui;border-radius:8px;z-index:2147483647;pointer-events:none;box-shadow:0 4px 15px rgba(255,51,102,0.3);';
                    d.textContent = 'Navigating to """ + path.replace("'", "\\'") + """';
                    document.body.appendChild(d);
                """)
                time.sleep(0.3)
            except Exception:
                pass
        self.driver.get(f"{BASE_URL}{path}")
        time.sleep(0.6)
        return self

    def current_path(self):
        return self.driver.current_url.replace(BASE_URL, "")

    # ── Waits ──

    def wait_for(self, by, value, timeout=None):
        return WebDriverWait(self.driver, timeout or TIMEOUT).until(
            EC.presence_of_element_located((by, value))
        )

    def wait_clickable(self, by, value, timeout=None):
        return WebDriverWait(self.driver, timeout or TIMEOUT).until(
            EC.element_to_be_clickable((by, value))
        )

    def wait_visible(self, by, value, timeout=None):
        return WebDriverWait(self.driver, timeout or TIMEOUT).until(
            EC.visibility_of_element_located((by, value))
        )

    def wait_gone(self, by, value, timeout=None):
        return WebDriverWait(self.driver, timeout or TIMEOUT).until(
            EC.invisibility_of_element_located((by, value))
        )

    # ── Element checks ──

    def exists(self, by, value):
        try:
            self.driver.find_element(by, value)
            return True
        except NoSuchElementException:
            return False

    def get_text(self, by, value):
        return self.wait_for(by, value).text

    def get_value(self, by, value):
        return self.wait_for(by, value).get_attribute("value")

    # ── Clicks ──

    def click(self, by, value, timeout=None):
        el = self.wait_clickable(by, value, timeout)
        self._highlight(el, f"Click: {value}")
        try:
            el.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click()", el)
        time.sleep(0.3)
        self._unhighlight()
        return el

    def click_if_exists(self, by, value):
        try:
            el = self.driver.find_element(by, value)
            self._highlight(el, f"Click: {value}")
            el.click()
            time.sleep(0.3)
            self._unhighlight()
            return True
        except Exception:
            return False

    def click_tab(self, tab_id):
        self.click(By.CSS_SELECTOR, f'button[data-tab="{tab_id}"]')
        time.sleep(0.5)

    # ── Form filling ──

    def fill(self, by, value, text):
        el = self.wait_for(by, value)
        self._highlight(el, f"Type: {str(text)[:30]}")
        try:
            el.clear()
            el.send_keys(str(text))
        except (ElementNotInteractableException, Exception):
            self.driver.execute_script(
                "arguments[0].value = arguments[1]; "
                "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));",
                el, str(text),
            )
        time.sleep(0.1)
        self._unhighlight()
        return el

    def fill_by_name(self, name, text):
        return self.fill(By.CSS_SELECTOR, f'[name="{name}"]', text)

    def fill_by_id(self, el_id, text):
        return self.fill(By.ID, el_id, text)

    def select_by_name(self, name, value=None, index=None):
        el = self.wait_for(By.CSS_SELECTOR, f'select[name="{name}"]')
        self._highlight(el, f"Select: {name}")
        sel = Select(el)
        if value is not None:
            sel.select_by_value(str(value))
        elif index is not None:
            sel.select_by_index(index)
        time.sleep(0.1)
        self._unhighlight()
        return el

    def select_by_id(self, el_id, value):
        el = self.wait_for(By.ID, el_id)
        self._highlight(el, f"Select: {el_id}")
        Select(el).select_by_value(str(value))
        time.sleep(0.1)
        self._unhighlight()
        return el

    def set_contenteditable(self, by, value, html):
        el = self.wait_for(by, value)
        self._highlight(el, "Edit content")
        self.driver.execute_script("arguments[0].innerHTML = arguments[1]; arguments[0].dispatchEvent(new Event('input',{bubbles:true}));", el, html)
        time.sleep(0.1)
        self._unhighlight()

    # ── Modal ──

    def modal_visible(self):
        return self.exists(By.ID, "global-modal-overlay")

    def close_modal(self):
        try:
            overlay = self.driver.find_element(By.ID, "global-modal-overlay")
            close_btns = overlay.find_elements(By.CSS_SELECTOR, "button[onclick='Modal.hide()']")
            if close_btns:
                close_btns[0].click()
            else:
                self.driver.execute_script("Modal.hide()")
            time.sleep(0.3)
        except Exception:
            self.driver.execute_script("try{Modal.hide()}catch(e){}")
            time.sleep(0.2)

    def modal_submit(self, btn_id=None):
        """Click the primary action button in the modal footer."""
        if btn_id:
            self.click(By.ID, btn_id)
        else:
            # Click the last .bg-brand-600 button in the modal
            btns = self.driver.find_elements(By.CSS_SELECTOR, "#global-modal-overlay button.bg-brand-600")
            if btns:
                self._highlight(btns[-1], "Submit")
                btns[-1].click()
                time.sleep(0.5)
                self._unhighlight()

    # ── Toast ──

    def wait_for_toast(self, expected_text=None, timeout=8):
        """Wait for toast and optionally check text."""
        try:
            toast = WebDriverWait(self.driver, timeout).until(
                lambda d: d.find_element(By.ID, "global-toast")
            )
            time.sleep(0.6)
            msg_el = toast.find_elements(By.CSS_SELECTOR, ".toast-msg")
            msg = msg_el[0].text if msg_el else ""
            if expected_text and expected_text.lower() not in msg.lower():
                return False, msg
            return True, msg
        except Exception:
            return False, ""

    def assert_toast_success(self, r, test_name, expected_text=None):
        found, msg = self.wait_for_toast(expected_text)
        if found:
            r.ok(test_name, msg)
        else:
            r.fail(test_name, f"Toast not found or wrong text: '{msg}'", self.driver)

    # ── Table ──

    def count_table_rows(self, table_id):
        return len(self.driver.find_elements(By.CSS_SELECTOR, f"#{table_id} tr[data-row-idx]"))

    def wait_for_table_rows(self, table_id, min_rows=1, timeout=None):
        try:
            WebDriverWait(self.driver, timeout or TIMEOUT).until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, f"#{table_id} tr[data-row-idx]")) >= min_rows
            )
            return True
        except TimeoutException:
            return False

    def table_has_text(self, table_id, text):
        """Check if any cell in the table contains the given text."""
        cells = self.driver.find_elements(By.CSS_SELECTOR, f"#{table_id} td")
        return any(text.lower() in c.text.lower() for c in cells)

    def click_table_action(self, table_id, row_idx, action_idx):
        """Click an action button on a specific row."""
        btn = self.driver.find_element(
            By.CSS_SELECTOR,
            f"#{table_id} tr[data-row-idx='{row_idx}'] button[data-action-idx='{action_idx}']"
        )
        self._highlight(btn, "Table action")
        self.driver.execute_script("arguments[0].click()", btn)
        time.sleep(0.5)
        self._unhighlight()

    def click_first_row(self, table_id):
        rows = self.driver.find_elements(By.CSS_SELECTOR, f"#{table_id} tr[data-row-idx]")
        if rows:
            self._highlight(rows[0], "Click row")
            rows[0].click()
            time.sleep(1)
            self._unhighlight()
            return True
        return False

    # ── Loading ──

    def wait_loading_done(self, timeout=None):
        time.sleep(0.5)
        try:
            WebDriverWait(self.driver, timeout or TIMEOUT).until(
                EC.invisibility_of_element_located((By.CSS_SELECTOR, ".animate-spin"))
            )
        except TimeoutException:
            pass

    # ── API via requests library (reliable, no browser context needed) ──

    def api_get(self, path):
        """GET /api/{path} via requests library (reliable, no browser context needed)."""
        resp = _requests.get(f"{BASE_URL}/api/{path}", timeout=15)
        return resp.json()

    def api_post(self, path, data=None):
        """POST /api/{path} via requests library."""
        resp = _requests.post(f"{BASE_URL}/api/{path}", json=data or {}, timeout=15)
        return resp.json()

    def api_put(self, path, data):
        """PUT /api/{path} via requests library."""
        resp = _requests.put(f"{BASE_URL}/api/{path}", json=data, timeout=15)
        return resp.json()

    def api_delete(self, path):
        """DELETE /api/{path} via requests library."""
        resp = _requests.delete(f"{BASE_URL}/api/{path}", timeout=15)
        return resp.json()

    def api_status(self, method, path):
        """Check status code of any endpoint via requests library."""
        resp = _requests.request(method, f"{BASE_URL}{path}", timeout=15)
        return resp.status_code

    # ── Console ──

    def collect_console_errors(self):
        self.result._collect_console(self.driver)

    # ── Confirm dialog ──

    def confirm_action(self):
        """Click the confirm button in a ConfirmDialog."""
        try:
            el = self.wait_clickable(By.ID, "confirm-action-btn", timeout=3)
            self._highlight(el, "Confirm")
            el.click()
            time.sleep(0.5)
            self._unhighlight()
        except Exception:
            pass

    # ── Page checks ──

    def no_500_error(self):
        body = self.driver.find_element(By.TAG_NAME, "body").text
        return "Internal Server Error" not in body

    # ── Path change wait ──

    def wait_for_path_change(self, old_path, timeout=None):
        """Wait until the URL path changes from old_path."""
        try:
            WebDriverWait(self.driver, timeout or TIMEOUT).until(
                lambda d: old_path not in d.current_url
            )
            return True
        except TimeoutException:
            return False

