"""
Video recorder for Selenium E2E tests.

Captures browser screenshots continuously in a background thread,
highlights interacted elements with bounding boxes, inserts title
cards between test phases, and compiles everything into an MP4 video.
"""

import os
import time
import shutil
import subprocess
import tempfile
import threading
import numpy as np
import cv2
from io import BytesIO
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


# ── Constants ────────────────────────────────────────────────────────────────

DEFAULT_FPS = 4
TITLE_DURATION = 6          # seconds for title cards
ACTION_LABEL_DURATION = 0.6 # seconds to hold after highlight
VIDEO_DIR = "tests/recordings"

# Colors (BGR for OpenCV)
HIGHLIGHT_COLOR_CSS = "#FF3366"
HIGHLIGHT_BG_CSS = "rgba(255,51,102,0.08)"
LABEL_BG = (30, 30, 30)     # dark grey


def _find_font(size=42):
    """Try to find a nice font, fall back to default."""
    font_paths = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _find_font_small(size=22):
    return _find_font(size)


# ── VideoRecorder ────────────────────────────────────────────────────────────

class VideoRecorder:
    """
    Records browser interactions into an MP4 video.

    Usage:
        recorder = VideoRecorder(driver)
        recorder.start()
        recorder.title_card("Phase 1: Brands", "Creating and editing brands")
        # ... selenium actions happen (helper auto-highlights) ...
        recorder.stop()
        recorder.compile("tests/recordings/e2e_test.mp4")
    """

    def __init__(self, driver, fps=DEFAULT_FPS, window_size=(1440, 900)):
        self.driver = driver
        self.fps = fps
        self.frames = []          # list of numpy arrays (BGR)
        self.recording = False
        self._thread = None
        self._lock = threading.Lock()
        self.width, self.height = window_size
        self._action_label = None  # current label text
        self._highlight_active = False

    # ── Background capture ────────────────────────────────────────────────

    def start(self):
        """Start continuous background screenshot capture."""
        self.recording = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop background capture."""
        self.recording = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    def _capture_loop(self):
        interval = 1.0 / self.fps
        while self.recording:
            try:
                frame = self._grab_frame()
                if frame is not None:
                    with self._lock:
                        self.frames.append(frame)
            except Exception:
                pass
            time.sleep(interval)

    def _grab_frame(self):
        """Take a screenshot and return as numpy BGR array."""
        try:
            png_data = self.driver.get_screenshot_as_png()
            pil_img = Image.open(BytesIO(png_data)).convert("RGB")
            # Resize to consistent dimensions
            if pil_img.size != (self.width, self.height):
                pil_img = pil_img.resize((self.width, self.height), Image.LANCZOS)
            frame = np.array(pil_img)
            # RGB -> BGR for OpenCV
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            return frame
        except Exception:
            return None

    # ── Element highlighting ──────────────────────────────────────────────

    def highlight_element(self, element, action_text=""):
        """
        Draw a bounding box + label on the target element via JS injection.
        """
        if not self.recording:
            return
        self._action_label = action_text
        try:
            self.driver.execute_script("""
                (function() {
                    // Remove previous highlight
                    var old = document.getElementById('__sel_highlight');
                    if (old) old.remove();
                    var oldLabel = document.getElementById('__sel_label');
                    if (oldLabel) oldLabel.remove();

                    var el = arguments[0];
                    var actionText = arguments[1];
                    var rect = el.getBoundingClientRect();

                    // Bounding box overlay
                    var overlay = document.createElement('div');
                    overlay.id = '__sel_highlight';
                    overlay.style.cssText = [
                        'position: fixed',
                        'left: ' + (rect.left - 4) + 'px',
                        'top: ' + (rect.top - 4) + 'px',
                        'width: ' + (rect.width + 8) + 'px',
                        'height: ' + (rect.height + 8) + 'px',
                        'border: 3px solid #FF3366',
                        'background: rgba(255,51,102,0.08)',
                        'z-index: 2147483647',
                        'pointer-events: none',
                        'border-radius: 6px',
                        'box-shadow: 0 0 12px rgba(255,51,102,0.4)',
                    ].join(';');
                    document.body.appendChild(overlay);

                    // Action label
                    if (actionText) {
                        var label = document.createElement('div');
                        label.id = '__sel_label';
                        var labelTop = rect.top - 30;
                        if (labelTop < 5) labelTop = rect.bottom + 6;
                        label.style.cssText = [
                            'position: fixed',
                            'left: ' + Math.max(4, rect.left - 4) + 'px',
                            'top: ' + labelTop + 'px',
                            'padding: 3px 10px',
                            'background: #FF3366',
                            'color: white',
                            'font-size: 12px',
                            'font-weight: 600',
                            'font-family: system-ui, -apple-system, sans-serif',
                            'border-radius: 4px',
                            'z-index: 2147483647',
                            'pointer-events: none',
                            'white-space: nowrap',
                            'box-shadow: 0 2px 8px rgba(0,0,0,0.2)',
                        ].join(';');
                        label.textContent = actionText;
                        document.body.appendChild(label);
                    }

                    // Scroll element into view if needed
                    el.scrollIntoView({behavior: 'instant', block: 'nearest'});
                })();
            """, element, action_text)
            self._highlight_active = True
        except Exception:
            pass

    def remove_highlight(self):
        """Remove the bounding box highlight."""
        if not self.recording:
            return
        try:
            self.driver.execute_script("""
                var el = document.getElementById('__sel_highlight');
                if (el) el.remove();
                var lb = document.getElementById('__sel_label');
                if (lb) lb.remove();
            """)
            self._highlight_active = False
            self._action_label = None
        except Exception:
            pass

    # ── Title cards ───────────────────────────────────────────────────────

    def title_card(self, title, subtitle="", duration=None):
        """
        Insert a title card: black screen with centered text.
        Pauses capture, inserts frames, then resumes.
        """
        dur = duration or TITLE_DURATION
        frame = self._make_title_frame(title, subtitle)
        num_frames = int(dur * self.fps)
        with self._lock:
            for _ in range(num_frames):
                self.frames.append(frame.copy())

    def _make_title_frame(self, title, subtitle=""):
        """Create a black frame with title text using Pillow."""
        pil_img = Image.new("RGB", (self.width, self.height), (10, 10, 15))
        draw = ImageDraw.Draw(pil_img)

        font_title = _find_font(48)
        font_sub = _find_font(28)
        font_small = _find_font_small(18)

        # Get text bounding boxes for centering
        title_bbox = draw.textbbox((0, 0), title, font=font_title)
        title_w = title_bbox[2] - title_bbox[0]
        title_h = title_bbox[3] - title_bbox[1]

        # Center title
        title_x = (self.width - title_w) // 2
        title_y = (self.height // 2) - title_h - 20

        # Draw title
        draw.text((title_x, title_y), title, fill=(255, 255, 255), font=font_title)

        # Draw decorative line under title
        line_y = title_y + title_h + 15
        line_half = min(200, title_w // 2 + 40)
        center_x = self.width // 2
        draw.line(
            [(center_x - line_half, line_y), (center_x + line_half, line_y)],
            fill=(255, 51, 102), width=3
        )

        # Draw subtitle
        if subtitle:
            sub_bbox = draw.textbbox((0, 0), subtitle, font=font_sub)
            sub_w = sub_bbox[2] - sub_bbox[0]
            sub_x = (self.width - sub_w) // 2
            sub_y = line_y + 20
            draw.text((sub_x, sub_y), subtitle, fill=(160, 170, 190), font=font_sub)

        # Timestamp in bottom-right
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ts_bbox = draw.textbbox((0, 0), ts, font=font_small)
        ts_w = ts_bbox[2] - ts_bbox[0]
        draw.text(
            (self.width - ts_w - 30, self.height - 40),
            ts, fill=(80, 80, 100), font=font_small,
        )

        # "AI SEO Tool" branding in bottom-left
        draw.text((30, self.height - 40), "AI SEO Tool — E2E Test Suite", fill=(80, 80, 100), font=font_small)

        frame = np.array(pil_img)
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        return frame

    # ── Freeze / hold frames ──────────────────────────────────────────────

    def hold_frame(self, seconds=1.0):
        """Duplicate the last captured frame for N seconds (useful for pauses)."""
        if not self.frames:
            return
        with self._lock:
            last = self.frames[-1]
        num = int(seconds * self.fps)
        with self._lock:
            for _ in range(num):
                self.frames.append(last.copy())

    # ── Compile ───────────────────────────────────────────────────────────

    def compile(self, output_path=None):
        """
        Compile all captured frames into an MP4 video.
        Strategy:
          1. Try ffmpeg (produces perfect H.264 MP4) — preferred
          2. Fallback: OpenCV with avc1 codec
        Returns the output path.
        """
        if not self.frames:
            print("  ⚠️  No frames captured, skipping video compilation.")
            return None

        if output_path is None:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"{VIDEO_DIR}/e2e_test_{ts}.mp4"

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        h, w = self.frames[0].shape[:2]
        total = len(self.frames)
        duration = total / self.fps
        print(f"\n  🎬 Compiling video: {total} frames @ {self.fps} FPS ≈ {duration:.0f}s")
        print(f"     Output: {output_path}")

        # ── Strategy 1: ffmpeg (best quality, always works) ──
        ffmpeg_path = shutil.which("ffmpeg")
        if ffmpeg_path:
            result = self._compile_ffmpeg(output_path, w, h, total)
            if result:
                return result

        # ── Strategy 2: OpenCV avc1 / MJPG fallback ──
        print("     ⚠️  ffmpeg not found, using OpenCV fallback...")
        return self._compile_opencv(output_path, w, h, total)

    def _compile_ffmpeg(self, output_path, w, h, total):
        """Write frames to temp PNGs, compile with ffmpeg for perfect H.264."""
        tmpdir = tempfile.mkdtemp(prefix="e2e_frames_")
        try:
            print(f"     Writing {total} frames to temp dir...")
            for i, frame in enumerate(self.frames):
                if frame.shape[:2] != (h, w):
                    frame = cv2.resize(frame, (w, h))
                fpath = os.path.join(tmpdir, f"frame_{i:06d}.png")
                cv2.imwrite(fpath, frame)
                if (i + 1) % (self.fps * 30) == 0:
                    pct = (i + 1) / total * 100
                    print(f"     {pct:.0f}% frames written")

            print("     Running ffmpeg...")
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(self.fps),
                "-i", os.path.join(tmpdir, "frame_%06d.png"),
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                output_path,
            ]
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=300,
            )
            if proc.returncode == 0 and os.path.exists(output_path):
                file_size = os.path.getsize(output_path) / (1024 * 1024)
                duration = total / self.fps
                print(f"  ✅ Video saved (ffmpeg H.264): {output_path} ({file_size:.1f} MB, {duration:.0f}s)")
                return output_path
            else:
                print(f"     ⚠️  ffmpeg failed: {proc.stderr[:200]}")
                return None
        except Exception as e:
            print(f"     ⚠️  ffmpeg error: {e}")
            return None
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    def _compile_opencv(self, output_path, w, h, total):
        """Fallback: use OpenCV VideoWriter with avc1 or MJPG."""
        # Try avc1 (H.264) first, then MJPG as last resort
        codecs = [
            ("avc1", ".mp4"),
            ("MJPG", ".avi"),
        ]
        for codec_name, ext in codecs:
            try:
                out_file = output_path if ext == ".mp4" else output_path.replace(".mp4", ext)
                fourcc = cv2.VideoWriter_fourcc(*codec_name)
                writer = cv2.VideoWriter(out_file, fourcc, self.fps, (w, h))
                if not writer.isOpened():
                    continue

                for i, frame in enumerate(self.frames):
                    if frame.shape[:2] != (h, w):
                        frame = cv2.resize(frame, (w, h))
                    writer.write(frame)
                    if (i + 1) % (self.fps * 30) == 0:
                        pct = (i + 1) / total * 100
                        print(f"     {pct:.0f}% ({i + 1}/{total} frames)")

                writer.release()

                if os.path.exists(out_file) and os.path.getsize(out_file) > 1000:
                    file_size = os.path.getsize(out_file) / (1024 * 1024)
                    duration = total / self.fps
                    print(f"  ✅ Video saved (OpenCV {codec_name}): {out_file} ({file_size:.1f} MB, {duration:.0f}s)")
                    return out_file
            except Exception as e:
                print(f"     ⚠️  OpenCV {codec_name} failed: {e}")
                continue

        print("  ❌ All video codecs failed. Install ffmpeg for reliable recording:")
        print("     brew install ffmpeg")
        return None

    # ── Cleanup ───────────────────────────────────────────────────────────

    def clear(self):
        """Clear all frames from memory."""
        with self._lock:
            self.frames.clear()

    @property
    def frame_count(self):
        return len(self.frames)

    @property
    def estimated_duration(self):
        return len(self.frames) / self.fps if self.fps else 0
