"""Automated end-to-end Playwright + FFmpeg demo video producer for PixelProof.

Records the live site (https://pixelproof-visual-task-factory.onrender.com), synchronizes
scene choreography to measured edge-tts audio durations, injects a smooth animated
cursor and high-contrast caption overlay, exports voiced + silent 1080p30 MP4s, builds
synchronized SRT + YouTube metadata + 1280x720 thumbnail, and extracts 3s QA frames.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import Browser, BrowserContext, Locator, Page, Playwright, sync_playwright

LIVE_URL = "https://pixelproof-visual-task-factory.onrender.com"
REPO_URL = "https://github.com/Shreyash463/pixelproof-visual-task-factory"
RELEASE_URL = "https://github.com/Shreyash463/pixelproof-visual-task-factory/releases/tag/v2.0.0"

ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = ROOT / "demo"
TMP_AUDIO_DIR = DEMO_DIR / "tmp_audio"
TMP_VIDEO_DIR = DEMO_DIR / "tmp_video"
TMP_QA_DIR = DEMO_DIR / "tmp_qa_frames"

WIDTH = 1920
HEIGHT = 1080
VOICE_PRIMARY = "en-IN-NeerjaNeural"
VOICE_FALLBACK = "en-US-AriaNeural"
TTS_RATE = "+8%"

OVERLAY_CSS = """
html, body {
  scrollbar-width: none !important;
  -ms-overflow-style: none !important;
}
html::-webkit-scrollbar, body::-webkit-scrollbar {
  display: none !important;
}
#pp-demo-cursor {
  position: fixed;
  left: -80px;
  top: -80px;
  width: 22px;
  height: 22px;
  margin-left: -11px;
  margin-top: -11px;
  border-radius: 9999px;
  background: radial-gradient(circle, rgba(249,115,22,0.95) 0%, rgba(59,130,246,0.9) 62%, rgba(59,130,246,0.2) 100%);
  border: 2px solid #ffffff;
  box-shadow: 0 0 18px rgba(59, 130, 246, 0.85), 0 2px 8px rgba(0, 0, 0, 0.65);
  pointer-events: none;
  z-index: 2147483647;
  transition: transform 110ms ease-out, opacity 200ms ease;
}
#pp-demo-cursor.clicking {
  transform: scale(0.75);
}
#pp-demo-ripple {
  position: fixed;
  left: -80px;
  top: -80px;
  width: 44px;
  height: 44px;
  margin-left: -22px;
  margin-top: -22px;
  border-radius: 9999px;
  border: 2.5px solid rgba(249, 115, 22, 0.95);
  opacity: 0;
  transform: scale(0.35);
  pointer-events: none;
  z-index: 2147483646;
}
#pp-demo-ripple.pop {
  animation: ppRipple 460ms ease-out forwards;
}
@keyframes ppRipple {
  0%   { opacity: 0.95; transform: scale(0.35); }
  100% { opacity: 0;    transform: scale(1.7); }
}
#pp-demo-caption-wrap {
  position: fixed;
  left: 50%;
  bottom: 18px;
  transform: translateX(-50%);
  max-width: min(1240px, 88vw);
  z-index: 2147483645;
  pointer-events: none;
  opacity: 0;
  transition: opacity 240ms ease;
}
#pp-demo-caption-wrap.visible {
  opacity: 1;
}
#pp-demo-caption-box {
  background: rgba(7, 11, 22, 0.90);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(96, 165, 250, 0.42);
  border-radius: 14px;
  padding: 11px 24px;
  color: #f8fafc;
  font-family: Inter, system-ui, -apple-system, sans-serif;
  font-size: 20px;
  font-weight: 500;
  line-height: 1.38;
  text-align: center;
  box-shadow: 0 14px 34px rgba(0, 0, 0, 0.6);
  letter-spacing: 0.01em;
}
"""

OVERLAY_INIT_JS = """
(() => {
  if (document.getElementById('pp-demo-cursor')) return;
  const cursor = document.createElement('div');
  cursor.id = 'pp-demo-cursor';
  const ripple = document.createElement('div');
  ripple.id = 'pp-demo-ripple';
  const wrap = document.createElement('div');
  wrap.id = 'pp-demo-caption-wrap';
  const box = document.createElement('div');
  box.id = 'pp-demo-caption-box';
  wrap.appendChild(box);
  document.addEventListener('DOMContentLoaded', () => {
    document.body.appendChild(cursor);
    document.body.appendChild(ripple);
    document.body.appendChild(wrap);
  });
  window.__ppMoveCursor = (x, y) => {
    cursor.style.left = x + 'px';
    cursor.style.top = y + 'px';
  };
  window.__ppClickRipple = (x, y) => {
    cursor.style.left = x + 'px';
    cursor.style.top = y + 'px';
    cursor.classList.add('clicking');
    setTimeout(() => cursor.classList.remove('clicking'), 140);
    ripple.style.left = x + 'px';
    ripple.style.top = y + 'px';
    ripple.classList.remove('pop');
    void ripple.offsetWidth;
    ripple.classList.add('pop');
  };
  window.__ppSetCaption = (text) => {
    if (!text) {
      wrap.classList.remove('visible');
      return;
    }
    box.textContent = text;
    wrap.classList.add('visible');
  };
  window.__ppSetCursorVisible = (vis) => {
    cursor.style.opacity = vis ? '1' : '0';
  };
})();
"""


def parse_narration_scenes() -> list[dict[str, str]]:
    """Load numbered scenes from demo/narration.txt."""
    raw = (DEMO_DIR / "narration.txt").read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    scenes = []
    for idx, block in enumerate(blocks, 1):
        lines = block.splitlines()
        title = lines[0].strip()
        text = " ".join(line.strip() for line in lines[1:]).strip()
        scenes.append({"index": idx, "title": title, "text": text})
    return scenes


def split_caption_phrases(text: str) -> list[str]:
    """Split a scene's narration into 2–3 short balanced readable caption blocks."""
    sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", text) if s.strip()]
    phrases: list[str] = []
    for s in sentences:
        if len(s) <= 105:
            phrases.append(s)
        else:
            # Split cleanly near a natural comma/colon/em-dash midpoint
            parts = re.split(r"(?<=[,:—])\s+", s)
            buf = ""
            for p in parts:
                if len(buf) + len(p) + 1 <= 105:
                    buf = f"{buf} {p}".strip()
                else:
                    if buf:
                        phrases.append(buf)
                    buf = p
            if buf:
                phrases.append(buf)
    return phrases


def ensure_tts_audio(scenes: list[dict[str, str]], ffmpeg_exe: str) -> tuple[list[dict[str, Any]], str]:
    """Synthesize WAV audio per scene via edge-tts (or pyttsx3 offline fallback) and measure lengths."""
    TMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    voice_used = VOICE_PRIMARY

    async def synth_edge(voice: str) -> str:
        current = voice
        for sc in scenes:
            idx = sc["index"]
            spoken = sc["text"].replace("pie_donut", "pie donut")
            mp3_path = TMP_AUDIO_DIR / f"scene_{idx}.mp3"
            try:
                await edge_tts.Communicate(spoken, current, rate=TTS_RATE).save(str(mp3_path))
            except Exception:
                current = VOICE_FALLBACK
                await edge_tts.Communicate(spoken, current, rate=TTS_RATE).save(str(mp3_path))
        return current

    # Re-use cached WAV if narration text hasn't changed, or regenerate cleanly
    manifest_path = TMP_AUDIO_DIR / "manifest.json"
    sig = json.dumps(scenes, sort_keys=True)
    if manifest_path.exists():
        cached = json.loads(manifest_path.read_text(encoding="utf-8"))
        if cached.get("sig") == sig and all((TMP_AUDIO_DIR / f"scene_{s['index']}.wav").exists() for s in scenes):
            return cached["items"], cached["voice"]

    try:
        voice_used = asyncio.run(synth_edge(VOICE_PRIMARY))
        for sc in scenes:
            idx = sc["index"]
            mp3_path = TMP_AUDIO_DIR / f"scene_{idx}.mp3"
            wav_path = TMP_AUDIO_DIR / f"scene_{idx}.wav"
            subprocess.run(
                [ffmpeg_exe, "-y", "-loglevel", "error", "-i", str(mp3_path), "-ar", "48000", "-ac", "2", str(wav_path)],
                check=True,
            )
    except Exception as exc:
        print(f"edge-tts failed ({exc}); attempting offline Windows SAPI via powershell...", file=sys.stderr)
        voice_used = "Windows SAPI (offline)"
        for sc in scenes:
            idx = sc["index"]
            wav_path = TMP_AUDIO_DIR / f"scene_{idx}.wav"
            spoken = sc["text"].replace("'", "''")
            ps = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                f"$s.SetOutputToWaveFile('{wav_path}'); $s.Speak('{spoken}'); $s.Dispose()"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
            norm_wav = TMP_AUDIO_DIR / f"scene_{idx}_48k.wav"
            subprocess.run(
                [ffmpeg_exe, "-y", "-loglevel", "error", "-i", str(wav_path), "-ar", "48000", "-ac", "2", str(norm_wav)],
                check=True,
            )
            norm_wav.replace(wav_path)

    items: list[dict[str, Any]] = []
    for sc in scenes:
        wav_path = TMP_AUDIO_DIR / f"scene_{sc['index']}.wav"
        with wave.open(str(wav_path), "rb") as wf:
            dur = wf.getnframes() / float(wf.getframerate())
        items.append(
            {
                **sc,
                "wav": str(wav_path),
                "duration": dur,
                "phrases": split_caption_phrases(sc["text"]),
            }
        )
    manifest_path.write_text(json.dumps({"sig": sig, "voice": voice_used, "items": items}, indent=2), encoding="utf-8")
    return items, voice_used


def launch_browser(p: Playwright) -> tuple[Browser, str]:
    """Launch Playwright Chromium, falling back cleanly to Chrome or Edge on Windows."""
    for label, kwargs in [
        ("Playwright Chromium", {"headless": True}),
        ("Google Chrome", {"channel": "chrome", "headless": True}),
        ("Microsoft Edge", {"channel": "msedge", "headless": True}),
    ]:
        try:
            browser = p.chromium.launch(**kwargs)
            return browser, label
        except Exception as exc:
            print(f"Launch failed for {label}: {exc}")
    raise RuntimeError("Could not launch Chromium, Chrome, or Edge for Playwright.")


def warm_up_live_site(p: Playwright) -> None:
    """Poll /api/health up to 3 minutes, then warm-load and scroll once so assets cache."""
    print(f"Warming up {LIVE_URL}/api/health ...")
    deadline = time.monotonic() + 180.0
    healthy = False
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{LIVE_URL}/api/health", timeout=20) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    print(f"Render /api/health -> 200 OK ({data})")
                    healthy = True
                    break
        except Exception as exc:
            print(f"Health poll waiting: {exc}")
        time.sleep(5)
    if not healthy:
        raise RuntimeError("Live site failed /api/health warm-up within 3 minutes.")

    browser, _ = launch_browser(p)
    try:
        ctx = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT})
        page = ctx.new_page()
        page.goto(LIVE_URL, wait_until="networkidle", timeout=45000)
        page.wait_for_selector("text=Verified Tasks", timeout=20000)
        for _ in range(14):
            page.mouse.wheel(0, 620)
            page.wait_for_timeout(250)
        page.wait_for_timeout(1200)
        ctx.close()
        print("Warm-up pre-scroll complete.")
    finally:
        browser.close()


class CursorTracker:
    """Smooth Bezier/eased mouse & fake cursor controller."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.x = 960.0
        self.y = 320.0

    def move_to(self, tx: float, ty: float, duration_s: float = 0.55) -> None:
        steps = max(8, int(duration_s * 36))
        sx, sy = self.x, self.y
        cx = (sx + tx) / 2.0 + (ty - sy) * 0.08
        cy = (sy + ty) / 2.0 - (tx - sx) * 0.06
        dt_ms = max(8.0, (duration_s * 1000.0) / steps)
        for i in range(1, steps + 1):
            t = i / steps
            # Smoothstep ease-in-out
            u = t * t * (3.0 - 2.0 * t)
            bx = (1 - u) ** 2 * sx + 2 * (1 - u) * u * cx + u**2 * tx
            by = (1 - u) ** 2 * sy + 2 * (1 - u) * u * cy + u**2 * ty
            self.page.mouse.move(bx, by)
            self.page.evaluate(f"window.__ppMoveCursor({bx:.1f}, {by:.1f})")
            self.page.wait_for_timeout(dt_ms)
        self.x, self.y = tx, ty

    def click_locator(self, loc: Locator, duration_s: float = 0.5) -> None:
        loc.scroll_into_view_if_needed()
        self.page.wait_for_timeout(180)
        box = loc.bounding_box()
        if not box:
            loc.click()
            return
        tx = box["x"] + box["width"] * 0.5
        ty = box["y"] + box["height"] * 0.5
        self.move_to(tx, ty, duration_s=duration_s)
        self.page.evaluate(f"window.__ppClickRipple({tx:.1f}, {ty:.1f})")
        loc.click()

    def smooth_wheel(self, total_dy: int, steps: int = 16, interval_ms: int = 40) -> None:
        for i in range(steps):
            # Sinusoidal bell weight so wheel speed eases in and out cleanly with Lenis
            w = math.sin(math.pi * (i + 0.5) / steps)
            norm = steps / sum(math.sin(math.pi * (j + 0.5) / steps) for j in range(steps))
            dy = (total_dy / steps) * w * norm
            self.page.mouse.wheel(0, dy)
            self.page.wait_for_timeout(interval_ms)


def set_caption(page: Page, text: str) -> None:
    page.evaluate("(t) => window.__ppSetCaption(t)", text)
    if not text:
        wait_remaining_with_captions._last_txt = None


def schedule_captions(
    page: Page,
    scene_start_rel: float,
    phrases: list[str],
    audio_dur: float,
    caption_log: list[tuple[float, float, str]],
) -> list[tuple[float, float, str]]:
    """Compute proportional timestamps for phrases; display the first phrase immediately."""
    total_words = sum(max(1, len(p.split())) for p in phrases)
    cursor_t = scene_start_rel
    spans: list[tuple[float, float, str]] = []
    for p in phrases:
        share = max(1, len(p.split())) / total_words
        p_dur = max(2.2, audio_dur * share)
        spans.append((cursor_t, cursor_t + p_dur - 0.12, p))
        cursor_t += p_dur
    caption_log.extend(spans)
    set_caption(page, phrases[0])
    wait_remaining_with_captions._last_txt = phrases[0]
    return spans


def sync_captions_tick(page: Page, t0: float, spans: list[tuple[float, float, str]]) -> None:
    """Update the active caption overlay to match the exact current timeline timestamp."""
    now = time.monotonic() - t0
    last_txt = getattr(wait_remaining_with_captions, "_last_txt", None)
    for st, en, txt in spans:
        if st <= now <= en + 0.35:
            if last_txt != txt:
                set_caption(page, txt)
                wait_remaining_with_captions._last_txt = txt
            return


def wait_remaining_with_captions(
    page: Page,
    t0: float,
    target_end: float,
    spans: list[tuple[float, float, str]],
) -> None:
    """Advance until target_end while swapping scheduled captions at their exact offsets."""
    while True:
        sync_captions_tick(page, t0, spans)
        if (time.monotonic() - t0) >= target_end:
            break
        page.wait_for_timeout(100)


def format_srt_ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3_600_000
    m = (ms % 3_600_000) // 60_000
    s = (ms % 60_000) // 1000
    rem = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def write_srt(caption_log: list[tuple[float, float, str]], out_path: Path) -> None:
    lines: list[str] = []
    for idx, (st, en, txt) in enumerate(caption_log, 1):
        lines.append(str(idx))
        lines.append(f"{format_srt_ts(st)} --> {format_srt_ts(max(st + 1.0, en))}")
        lines.append(txt)
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_youtube_description(scene_starts: list[tuple[int, float, str]]) -> None:
    facts = json.loads((DEMO_DIR / "facts.json").read_text(encoding="utf-8"))
    ds = facts["dataset"]
    val = facts["validation"]
    tc = facts["text_only_control"]
    m31 = facts["compared_models"]["gemini-3.1-flash-lite"]
    m35 = facts["compared_models"]["gemini-3.5-flash-lite"]
    pair = facts["paired_comparison_core"]["value"]

    chapters = []
    labels = [
        "Hook & Verified Live Counters",
        "Five-Stage Spec-to-Evaluate Pipeline",
        "Explorer Hard Modal & 5 Verification Gates",
        "Live Lab (pie_donut + Live Gemini Query)",
        "Dashboard: Standard vs Hard Collapse & Failures",
        "Honest Limitations & Open-Source Artifacts",
    ]
    for (_idx, start_s, _), lbl in zip(scene_starts, labels, strict=False):
        mm = int(start_s) // 60
        ss = int(start_s) % 60
        chapters.append(f"{mm:02d}:{ss:02d} {lbl}")

    desc = f"""PixelProof: Provably Verified Visual Benchmarks That Expose Where Frontier Models Fail (Innodata AI Hackathon 2026)

PixelProof generates {ds['total_tasks']['value']} enterprise charts ({ds['standard_tasks']['value']} standard + {ds['hard_tasks']['value']} stacked hard split) across {ds['chart_types_count']['value']} chart families and {ds['question_types_count']['value']} reasoning tasks from a single deterministic ChartSpec—with zero LLM judges. Every task passes {val['total_checks_passed']['value']:,} checks across five deterministic gates, including a Pillow/NumPy pixel checker recovering plotted values within {val['mean_pixel_error_ratio']['value']*100:.3f}% mean error. Full {tc['covered']['value']}-task text-only control ({tc['accuracy']['value']*100:.2f}% vs {tc['chance_baseline']['value']*100:.2f}% chance) isolates {tc['image_required_core_count']['value']} image-required core tasks. On paired core evaluations, Gemini 3.1 Flash-Lite ({m31['image_core']['value']['accuracy']*100:.1f}%) and Gemini 3.5 Flash-Lite ({m35['image_core']['value']['accuracy']*100:.1f}%, +{pair['diff_pp']:.2f}pp delta) both drop nearly 30 points from Standard ({m31['standard_image_core']['value']['accuracy']*100:.1f}% / {m35['standard_image_core']['value']['accuracy']*100:.1f}%) to Hard ({m31['hard_image_core']['value']['accuracy']*100:.1f}% / {m35['hard_image_core']['value']['accuracy']*100:.1f}%).

Chapters:
{chr(10).join(chapters)}

Links:
- Live Web App: {LIVE_URL}
- GitHub Repository: {REPO_URL}
- Release v2.0.0 & Dataset ZIP: {RELEASE_URL}
"""
    (DEMO_DIR / "YOUTUBE_DESCRIPTION.txt").write_text(desc, encoding="utf-8")


def build_master_audio(
    scene_audio_placements: list[tuple[float, str]],
    total_duration_s: float,
    out_wav: Path,
) -> None:
    """Assemble sample-accurate 48kHz stereo WAV placing each scene audio at its exact video offset."""
    sr = 48000
    channels = 2
    sampwidth = 2
    total_frames = int(math.ceil(total_duration_s * sr))
    master = bytearray(total_frames * channels * sampwidth)

    for offset_s, wav_path in scene_audio_placements:
        start_frame = max(0, int(round(offset_s * sr)))
        with wave.open(wav_path, "rb") as wf:
            assert wf.getframerate() == sr and wf.getnchannels() == channels and wf.getsampwidth() == sampwidth
            frames = wf.readframes(wf.getnframes())
        byte_start = start_frame * channels * sampwidth
        byte_end = min(len(master), byte_start + len(frames))
        if byte_end > byte_start:
            master[byte_start:byte_end] = frames[: byte_end - byte_start]

    with wave.open(str(out_wav), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(sampwidth)
        out.setframerate(sr)
        out.writeframes(bytes(master))


def build_thumbnail(raw_hero_png: Path, out_thumb_png: Path) -> None:
    """Create a 1280x720 clean hackathon thumbnail from the raw Hero capture."""
    img = Image.open(raw_hero_png).convert("RGBA").resize((1280, 720), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # Soft gradient into solid dark lower banner band for crisp non-cluttered typography
    for y in range(440, 720):
        ratio = min(1.0, (y - 440) / 110.0)
        alpha = int(238 * (ratio ** 0.85))
        draw.line([(0, y), (1280, y)], fill=(6, 10, 20, alpha))

    try:
        font_big = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 48)
        font_sub = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 24)
        font_pill = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 19)
    except OSError:
        font_big = ImageFont.load_default()
        font_sub = ImageFont.load_default()
        font_pill = ImageFont.load_default()

    pill_text = "INNODATA AI HACKATHON 2026 • TRACK 2"
    pb = draw.textbbox((0, 0), pill_text, font=font_pill)
    pill_w = (pb[2] - pb[0]) + 32
    pill_h = (pb[3] - pb[1]) + 16
    draw.rounded_rectangle(
        [(48, 504), (48 + pill_w, 504 + pill_h)],
        radius=10,
        fill=(29, 78, 216, 240),
        outline=(96, 165, 250, 255),
        width=2,
    )
    draw.text((64, 512), pill_text, font=font_pill, fill=(248, 250, 252, 255))

    draw.text((48, 554), "PixelProof: Verified Visual Task Factory", font=font_big, fill=(255, 255, 255, 255))
    draw.text(
        (50, 624),
        "312 Verified Charts  •  1,560 Pixel Checks (0.339% err)  •  Standard vs Hard Collapse",
        font=font_sub,
        fill=(253, 186, 116, 255),
    )

    out = Image.alpha_composite(img, overlay).convert("RGB")
    out.save(out_thumb_png, format="PNG", optimize=True)


def get_media_duration(ffmpeg_exe: str, path: Path) -> float:
    res = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def run_recording() -> dict[str, Any]:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    scenes = parse_narration_scenes()
    scene_items, voice_used = ensure_tts_audio(scenes, ffmpeg_exe)

    shutil.rmtree(TMP_VIDEO_DIR, ignore_errors=True)
    TMP_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(TMP_QA_DIR, ignore_errors=True)
    TMP_QA_DIR.mkdir(parents=True, exist_ok=True)

    raw_hero_png = DEMO_DIR / "tmp_hero_raw.png"
    scene_starts: list[tuple[int, float, str]] = []
    audio_placements: list[tuple[float, str]] = []
    caption_log: list[tuple[float, float, str]] = []
    live_gemini_calls = 0
    live_gemini_result_text = ""

    with sync_playwright() as p:
        warm_up_live_site(p)
        browser, browser_used = launch_browser(p)
        ctx: BrowserContext | None = None
        try:
            ctx = browser.new_context(
                viewport={"width": WIDTH, "height": HEIGHT},
                device_scale_factor=1,
                record_video_dir=str(TMP_VIDEO_DIR),
                record_video_size={"width": WIDTH, "height": HEIGHT},
            )
            ctx.add_init_script(OVERLAY_INIT_JS)
            page = ctx.new_page()
            t_page_epoch = time.monotonic()

            page.goto(LIVE_URL, wait_until="networkidle", timeout=45000)
            page.add_style_tag(content=OVERLAY_CSS)
            page.wait_for_selector("text=Verified Tasks", timeout=20000)
            page.wait_for_selector("text=1560", timeout=20000)
            page.wait_for_function(
                "() => Array.from(document.querySelectorAll('img')).every(i => !i.complete || i.naturalWidth > 0)"
            )
            page.wait_for_timeout(700)

            # Capture clean raw hero frame BEFORE enabling cursor or captions
            page.evaluate("window.__ppSetCursorVisible(false); window.__ppSetCaption('');")
            page.wait_for_timeout(120)
            page.screenshot(path=str(raw_hero_png))
            page.evaluate("window.__ppSetCursorVisible(true);")

            t0 = time.monotonic()
            trim_start = max(0.0, t0 - t_page_epoch)
            tracker = CursorTracker(page)

            # ---------------- SCENE 1: HOOK ----------------
            sc1 = scene_items[0]
            s1_rel = time.monotonic() - t0
            scene_starts.append((1, s1_rel, sc1["title"]))
            audio_placements.append((s1_rel, sc1["wav"]))
            spans1 = schedule_captions(page, s1_rel, sc1["phrases"], sc1["duration"], caption_log)
            tracker.move_to(520, 320, 1.0)
            tracker.move_to(260, 560, 1.2)
            tracker.move_to(480, 560, 1.2)
            tracker.move_to(720, 560, 1.2)
            wait_remaining_with_captions(page, t0, s1_rel + sc1["duration"] + 0.9, spans1)
            set_caption(page, "")
            page.wait_for_timeout(250)

            # ---------------- SCENE 2: PIPELINE ----------------
            sc2 = scene_items[1]
            s2_rel = time.monotonic() - t0
            scene_starts.append((2, s2_rel, sc2["title"]))
            audio_placements.append((s2_rel, sc2["wav"]))
            spans2 = schedule_captions(page, s2_rel, sc2["phrases"], sc2["duration"], caption_log)
            tracker.click_locator(page.locator('header a[href="#pipeline"]').first, 0.55)
            page.wait_for_timeout(900)
            tabs = page.locator('#pipeline [role="tab"]')
            for tab_idx in range(5):
                tracker.click_locator(tabs.nth(tab_idx), 0.45)
                now = time.monotonic() - t0
                wait_until = min(s2_rel + sc2["duration"] + 0.4, now + 2.3)
                wait_remaining_with_captions(page, t0, wait_until, spans2)
            wait_remaining_with_captions(page, t0, s2_rel + sc2["duration"] + 0.9, spans2)
            set_caption(page, "")
            page.wait_for_timeout(250)

            # ---------------- SCENE 3: EXPLORER & VERIFICATION MODAL ----------------
            sc3 = scene_items[2]
            s3_rel = time.monotonic() - t0
            scene_starts.append((3, s3_rel, sc3["title"]))
            audio_placements.append((s3_rel, sc3["wav"]))
            spans3 = schedule_captions(page, s3_rel, sc3["phrases"], sc3["duration"], caption_log)
            tracker.click_locator(page.locator('header a[href="#explorer"]').first, 0.55)
            page.wait_for_timeout(950)
            hard_btn = page.locator('#explorer [role="group"][aria-label="Dataset split filter"] button:has-text("Hard")').first
            tracker.click_locator(hard_btn, 0.5)
            page.wait_for_selector("text=Showing 9 of 96", timeout=15000)
            wait_remaining_with_captions(page, t0, (time.monotonic() - t0) + 1.0, spans3)

            first_card = page.locator("#explorer .grid button").first
            tracker.click_locator(first_card, 0.55)
            dialog = page.locator('[role="dialog"]').first
            dialog.wait_for(state="visible", timeout=15000)
            page.wait_for_selector('[role="dialog"] img', timeout=15000)
            page.wait_for_function(
                "() => { const im = document.querySelector('[role=\"dialog\"] img'); return im && im.complete && im.naturalWidth > 0; }"
            )
            # Highlight verification badges inside modal
            badge = page.locator('[role="dialog"]').get_by_text("render_fidelity").first
            if badge.count() > 0:
                box = badge.bounding_box()
                if box:
                    tracker.move_to(box["x"] + 60, box["y"] + 12, 1.0)
                    tracker.move_to(box["x"] + 260, box["y"] + 12, 1.4)
            wait_remaining_with_captions(page, t0, s3_rel + sc3["duration"] + 0.3, spans3)
            close_btn = page.locator('[role="dialog"] button[aria-label*="Close"]').first
            if close_btn.count() > 0:
                tracker.click_locator(close_btn, 0.45)
            else:
                page.keyboard.press("Escape")
            dialog.wait_for(state="hidden", timeout=10000)
            wait_remaining_with_captions(page, t0, s3_rel + sc3["duration"] + 0.9, spans3)
            set_caption(page, "")
            page.wait_for_timeout(250)

            # ---------------- SCENE 4: LIVE LAB (pie_donut + <=1 Ask Gemini live) ----------------
            tracker.click_locator(page.locator('header a[href="#lab"]').first, 0.45)
            page.wait_for_timeout(700)
            page.locator("#lab-chart").select_option("pie_donut")
            page.wait_for_timeout(150)

            sc4 = scene_items[3]
            s4_rel = time.monotonic() - t0
            scene_starts.append((4, s4_rel, sc4["title"]))
            audio_placements.append((s4_rel, sc4["wav"]))
            spans4 = schedule_captions(page, s4_rel, sc4["phrases"], sc4["duration"], caption_log)

            gen_btn = page.locator('#lab button[type="submit"]').first
            tracker.click_locator(gen_btn, 0.45)
            page.wait_for_selector('#lab img[src*="/image?v="]', timeout=20000)
            page.wait_for_function(
                "() => { const im = document.querySelector('#lab img[src*=\"/image?v=\"]'); return im && im.complete && im.naturalWidth > 0; }"
            )
            wait_remaining_with_captions(page, t0, (time.monotonic() - t0) + 1.0, spans4)

            ask_btn = page.locator('#lab button:has-text("Ask Gemini live")').first
            tracker.click_locator(ask_btn, 0.5)
            live_gemini_calls += 1
            verdict_or_err = (
                page.locator("#lab")
                .get_by_text("Answered by:")
                .or_(page.locator("#lab").get_by_text("Quota guard"))
                .or_(page.locator("#lab").get_by_text("failed"))
                .first
            )
            poll_deadline = time.monotonic() + 35.0
            while time.monotonic() < poll_deadline:
                sync_captions_tick(page, t0, spans4)
                if verdict_or_err.count() > 0 and verdict_or_err.is_visible():
                    break
                page.wait_for_timeout(120)
            verdict_el = page.locator("#lab").get_by_text("Answered by:").first
            if verdict_el.count() > 0:
                live_gemini_result_text = verdict_el.locator("..").inner_text()
            else:
                live_gemini_result_text = page.locator("#lab").inner_text()[:300]
            print(f"Live Gemini verdict observed: {live_gemini_result_text.splitlines()[:3]}")
            wait_remaining_with_captions(
                page,
                t0,
                max(s4_rel + sc4["duration"] + 0.6, (time.monotonic() - t0) + 1.8),
                spans4,
            )
            set_caption(page, "")
            page.wait_for_timeout(150)

            # ---------------- SCENE 5: RESULTS DASHBOARD & FAILURE CARDS ----------------
            sc5 = scene_items[4]
            s5_rel = time.monotonic() - t0
            scene_starts.append((5, s5_rel, sc5["title"]))
            audio_placements.append((s5_rel, sc5["wav"]))
            spans5 = schedule_captions(page, s5_rel, sc5["phrases"], sc5["duration"], caption_log)
            tracker.click_locator(page.locator('header a[href="#results"]').first, 0.5)
            page.wait_for_timeout(850)

            # Glide across Compared Models & Paired Comparison while intro speaks (~11s)
            tracker.smooth_wheel(420, steps=14, interval_ms=32)
            tracker.move_to(520, 460, 1.0)
            wait_remaining_with_captions(page, t0, s5_rel + 12.0, spans5)

            std_toggle = page.locator('#results [role="group"][aria-label="Dashboard split filter"] button:has-text("Standard")').first
            tracker.click_locator(std_toggle, 0.5)
            wait_remaining_with_captions(page, t0, (time.monotonic() - t0) + 2.8, spans5)

            hard_toggle = page.locator('#results [role="group"][aria-label="Dashboard split filter"] button:has-text("Hard")').first
            tracker.click_locator(hard_toggle, 0.5)
            wait_remaining_with_captions(page, t0, (time.monotonic() - t0) + 3.6, spans5)

            all_toggle = page.locator('#results [role="group"][aria-label="Dashboard split filter"] button:has-text("All")').first
            tracker.click_locator(all_toggle, 0.45)

            # Scroll smoothly down to Failure Gallery & click "Show more"
            show_more_btn = page.locator('#results button:has-text("Show more")').first
            box_sm = show_more_btn.bounding_box()
            if box_sm:
                tracker.smooth_wheel(int(max(200, box_sm["y"] - 540)), steps=16, interval_ms=32)
                page.wait_for_timeout(350)
            if show_more_btn.count() > 0:
                tracker.click_locator(show_more_btn, 0.55)
            wait_remaining_with_captions(page, t0, s5_rel + sc5["duration"] + 0.6, spans5)
            set_caption(page, "")
            page.wait_for_timeout(150)

            # ---------------- SCENE 6: HONEST LIMITATIONS & OPEN ARTIFACTS ----------------
            sc6 = scene_items[5]
            s6_rel = time.monotonic() - t0
            scene_starts.append((6, s6_rel, sc6["title"]))
            audio_placements.append((s6_rel, sc6["wav"]))
            spans6 = schedule_captions(page, s6_rel, sc6["phrases"], sc6["duration"], caption_log)

            # Navigate cleanly back to #results top then scroll smoothly down onto Probe runs strip
            tracker.click_locator(page.locator('header a[href="#results"]').first, 0.4)
            page.wait_for_timeout(700)
            tracker.smooth_wheel(320, steps=10, interval_ms=30)
            wait_remaining_with_captions(page, t0, s6_rel + 6.5, spans6)

            dataset_sec = page.locator("#dataset").first
            box_ds = dataset_sec.bounding_box()
            if box_ds:
                tracker.smooth_wheel(int(max(400, box_ds["y"] - 140)), steps=16, interval_ms=32)
            page.wait_for_timeout(250)
            gh_link = page.locator('#dataset a:has-text("GitHub Repository")').first
            if gh_link.count() > 0:
                box = gh_link.bounding_box()
                if box:
                    tracker.move_to(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, 0.7)
            dl_link = page.locator('#dataset a:has-text("Download Dataset")').first
            if dl_link.count() > 0:
                box = dl_link.bounding_box()
                if box:
                    tracker.move_to(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, 0.8)

            wait_remaining_with_captions(page, t0, s6_rel + sc6["duration"] + 1.2, spans6)
            set_caption(page, "")
            page.wait_for_timeout(500)
            total_recorded_rel = time.monotonic() - t0

            video_path = Path(page.video.path())
        finally:
            if ctx is not None:
                ctx.close()
            browser.close()

    # Wait briefly for Playwright video file flush
    time.sleep(0.6)
    raw_webm = next(TMP_VIDEO_DIR.glob("*.webm"), video_path)
    raw_webm_dur = get_media_duration(ffmpeg_exe, raw_webm)
    trimmed_dur = max(total_recorded_rel, raw_webm_dur - trim_start)
    print(f"Raw webm={raw_webm} ({raw_webm_dur:.2f}s), trim_start={trim_start:.2f}s, target_dur={trimmed_dur:.2f}s")

    master_wav = TMP_AUDIO_DIR / "master_narration.wav"
    build_master_audio(audio_placements, trimmed_dur, master_wav)

    silent_mp4 = DEMO_DIR / "pixelproof-demo-silent.mp4"
    final_mp4 = DEMO_DIR / "pixelproof-demo.mp4"

    # Export silent captioned version
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-loglevel", "warning",
            "-ss", f"{trim_start:.3f}",
            "-i", str(raw_webm),
            "-r", "30",
            "-vf", "scale=1920:1080:flags=lanczos",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
            "-movflags", "+faststart", "-an",
            str(silent_mp4),
        ],
        check=True,
    )

    # Export voiced captioned version (AAC 192 kbps, -16 LUFS)
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-loglevel", "warning",
            "-ss", f"{trim_start:.3f}",
            "-i", str(raw_webm),
            "-i", str(master_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-r", "30",
            "-vf", "scale=1920:1080:flags=lanczos",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-shortest", "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True,
    )

    write_srt(caption_log, DEMO_DIR / "captions.srt")
    write_youtube_description(scene_starts)
    build_thumbnail(raw_hero_png, DEMO_DIR / "thumbnail.png")

    # Extract 1 frame every 3 seconds for visual QA
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-loglevel", "error",
            "-i", str(final_mp4),
            "-vf", "fps=1/3,scale=960:540",
            str(TMP_QA_DIR / "frame_%03d.png"),
        ],
        check=True,
    )

    final_dur = get_media_duration(ffmpeg_exe, final_mp4)
    silent_dur = get_media_duration(ffmpeg_exe, silent_mp4)
    meta = {
        "browser_used": browser_used,
        "voice_used": voice_used,
        "live_gemini_calls": live_gemini_calls,
        "live_gemini_result_text": live_gemini_result_text,
        "final_mp4": str(final_mp4),
        "final_duration_s": round(final_dur, 2),
        "final_size_mb": round(final_mp4.stat().st_size / (1024 * 1024), 2),
        "silent_mp4": str(silent_mp4),
        "silent_duration_s": round(silent_dur, 2),
        "silent_size_mb": round(silent_mp4.stat().st_size / (1024 * 1024), 2),
        "scene_starts": [{"scene": idx, "start_s": round(st, 2), "title": tit} for idx, st, tit in scene_starts],
        "qa_frames_count": len(list(TMP_QA_DIR.glob("frame_*.png"))),
    }
    (DEMO_DIR / "recording_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    run_recording()
