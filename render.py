import sys
import os
import math
import wave
import struct
import subprocess
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/youtube_analysis/braess_short"
HTML_PATH = "file://" + os.path.join(BASE_DIR, "scene.html")
PREVIEW_DIR = os.path.join(BASE_DIR, "preview")
OUT_MP4 = os.path.join(BASE_DIR, "braess_paradox_short.mp4")
OUT_WAV = os.path.join(BASE_DIR, "sfx_track.wav")

DURATION = 28.0
FPS = 30
TOTAL_FRAMES = int(DURATION * FPS)  # 840 frames

def generate_sfx_wav(path, duration=28.0, sr=44100):
    """Synthesize subtle, clean editorial UI SFX & soft ambient pulse synced to scene beats."""
    n = int(duration * sr)
    buf = [0.0] * n

    def add_tone(start_s, dur_s, f_start, f_end, amp=0.18, wave_type="sine"):
        i0 = int(start_s * sr)
        length = int(dur_s * sr)
        phase = 0.0
        for i in range(length):
            idx = i0 + i
            if idx >= n:
                break
            u = i / length
            freq = f_start + (f_end - f_start) * u
            phase += 2.0 * math.pi * freq / sr
            # smooth attack & exponential decay envelope
            env = min(1.0, u / 0.06) * math.exp(-4.2 * u)
            if wave_type == "sine":
                val = math.sin(phase)
            else:
                val = math.sin(phase) + 0.3 * math.sin(2 * phase)
            buf[idx] += amp * env * val

    def add_chime(start_s, freqs, amp=0.12):
        for k, f in enumerate(freqs):
            add_tone(start_s + k * 0.06, 0.45, f, f, amp=amp, wave_type="soft")

    # 0.0s: Crisp opening attention pop
    add_chime(0.05, [523.25, 659.25], amp=0.13)
    # 4.5s: Scene 2 transition (Before: smooth)
    add_tone(4.5, 0.22, 440, 587.33, amp=0.12)
    # 11.5s: Scene 3 transition (Shortcut pops in!)
    add_chime(11.5, [587.33, 783.99, 1046.5], amp=0.14)
    # 12.1s: "30分でお得！" bait badge pop
    add_tone(12.1, 0.16, 660, 880, amp=0.10)
    # 14.2s - 17.0s: Subtle tension rising pulses as cars rush into shortcut
    for k in range(5):
        add_tone(14.2 + k * 0.55, 0.18, 280 - k * 14, 240 - k * 14, amp=0.09)
    # 17.5s: Scene 4 transition (60m jam alert!)
    add_chime(17.5, [349.23, 311.13], amp=0.15)
    # 23.5s: Scene 5 resolution chime (clear scientific takeaway)
    add_chime(23.5, [523.25, 659.25, 783.99], amp=0.13)

    # Gentle soft-clip & write 16-bit PCM
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        raw = bytearray()
        for s in buf:
            v = max(-0.95, min(0.95, s))
            raw.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(raw)

def render_preview():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    times = [0.5, 6.0, 12.8, 16.0, 19.5, 25.5]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        for idx, t in enumerate(times, 1):
            page.evaluate(f"window.renderFrame({t})")
            out = os.path.join(PREVIEW_DIR, f"frame_{idx}_t{str(t).replace('.', '_')}.png")
            page.screenshot(path=out, type="png")
            print("Saved preview:", out)
        browser.close()

def render_full():
    generate_sfx_wav(OUT_WAV, DURATION)
    print("Generated SFX:", OUT_WAV)

    # Render PNG frames to temp folder or pipe raw PNG via image2pipe to ffmpeg
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-r", str(FPS),
        "-i", "-",
        "-i", OUT_WAV,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        for f in range(TOTAL_FRAMES):
            t = f / FPS
            page.evaluate(f"window.renderFrame({t:.4f})")
            png_bytes = page.screenshot(type="png")
            proc.stdin.write(png_bytes)
            if (f + 1) % 120 == 0:
                print(f"Rendered {f + 1}/{TOTAL_FRAMES} frames...")
        browser.close()

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="replace")
    rc = proc.wait()
    if rc != 0:
        print("FFmpeg error:", err)
        sys.exit(rc)
    print("Successfully rendered:", OUT_MP4, f"({os.path.getsize(OUT_MP4)/1e6:.2f} MB)")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        render_preview()
    else:
        render_full()
