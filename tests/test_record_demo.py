#!/usr/bin/env python3
"""
Isolated recording demo: opens httpbin form, fills each field
with a title card before each, then compiles to video.
"""

import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from tests.e2e.recorder import VideoRecorder


def main():
    # ── Setup browser (headless) ──
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-gpu")
    driver = webdriver.Chrome(options=opts)
    driver.implicitly_wait(3)

    recorder = VideoRecorder(driver, fps=4, window_size=(1440, 900))

    try:
        # ── Intro title card ──
        recorder.title_card("Recording Demo", "Filling httpbin.org form with highlights", duration=5)

        # ── Start capture ──
        recorder.start()

        # ── Navigate to form ──
        print("Navigating to httpbin form...")
        driver.get("https://httpbin.org/forms/post")
        time.sleep(2)

        # ── Field 1: Customer Name ──
        recorder.title_card("Field 1: Customer Name", "Typing into the customer name input", duration=3)
        time.sleep(0.5)

        el = driver.find_element(By.CSS_SELECTOR, 'input[name="custname"]')
        recorder.highlight_element(el, "Type: Customer Name")
        time.sleep(0.8)
        el.clear()
        el.send_keys("John Doe")
        time.sleep(1)
        recorder.remove_highlight()

        # ── Field 2: Telephone ──
        recorder.title_card("Field 2: Telephone", "Entering phone number", duration=3)
        time.sleep(0.5)

        el = driver.find_element(By.CSS_SELECTOR, 'input[name="custtel"]')
        recorder.highlight_element(el, "Type: Phone")
        time.sleep(0.8)
        el.clear()
        el.send_keys("+971-50-123-4567")
        time.sleep(1)
        recorder.remove_highlight()

        # ── Field 3: Email ──
        recorder.title_card("Field 3: Email", "Entering email address", duration=3)
        time.sleep(0.5)

        el = driver.find_element(By.CSS_SELECTOR, 'input[name="custemail"]')
        recorder.highlight_element(el, "Type: Email")
        time.sleep(0.8)
        el.clear()
        el.send_keys("john@example.com")
        time.sleep(1)
        recorder.remove_highlight()

        # ── Field 4: Pizza Size (radio) ──
        recorder.title_card("Field 4: Pizza Size", "Selecting a radio button", duration=3)
        time.sleep(0.5)

        el = driver.find_element(By.CSS_SELECTOR, 'input[value="large"]')
        recorder.highlight_element(el, "Click: Large")
        time.sleep(0.8)
        el.click()
        time.sleep(1)
        recorder.remove_highlight()

        # ── Field 5: Toppings (checkboxes) ──
        recorder.title_card("Field 5: Toppings", "Checking multiple checkboxes", duration=3)
        time.sleep(0.5)

        for topping in ["cheese", "mushroom"]:
            el = driver.find_element(By.CSS_SELECTOR, f'input[value="{topping}"]')
            recorder.highlight_element(el, f"Check: {topping}")
            time.sleep(0.8)
            el.click()
            time.sleep(0.6)
            recorder.remove_highlight()
            time.sleep(0.3)

        # ── Field 6: Delivery Time ──
        recorder.title_card("Field 6: Delivery Time", "Selecting from dropdown", duration=3)
        time.sleep(0.5)

        el = driver.find_element(By.CSS_SELECTOR, 'select[name="delivery"]')
        recorder.highlight_element(el, "Select: Delivery Time")
        time.sleep(0.8)
        from selenium.webdriver.support.ui import Select
        Select(el).select_by_visible_text("19:00")
        time.sleep(1)
        recorder.remove_highlight()

        # ── Field 7: Comments ──
        recorder.title_card("Field 7: Comments", "Typing into textarea", duration=3)
        time.sleep(0.5)

        el = driver.find_element(By.CSS_SELECTOR, 'textarea[name="comments"]')
        recorder.highlight_element(el, "Type: Comments")
        time.sleep(0.8)
        el.clear()
        el.send_keys("Extra crispy please! This is a Selenium recording test.")
        time.sleep(1)
        recorder.remove_highlight()

        # ── Submit ──
        recorder.title_card("Submitting Form", "Clicking the submit button", duration=3)
        time.sleep(0.5)

        el = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        recorder.highlight_element(el, "Click: Submit")
        time.sleep(1)
        el.click()
        time.sleep(2)
        recorder.remove_highlight()

        # ── Done ──
        recorder.title_card("Done!", "Form submitted successfully", duration=4)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        recorder.stop()
        print(f"\nFrames captured: {recorder.frame_count}")
        print(f"Estimated duration: {recorder.estimated_duration:.0f}s")

        video_path = recorder.compile("tests/recordings/demo_httpbin.mp4")
        if video_path:
            print(f"\n✅ Video: {video_path}")
        else:
            print("\n❌ Video compilation failed")

        driver.quit()


if __name__ == "__main__":
    main()

