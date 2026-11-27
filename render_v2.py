import sys
import os
import math
import wave
import struct
import subprocess
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/youtube_analysis/braess_short"
HTML_PATH = "file://" + os.path.join(BASE_DIR, "scene.html")
PREVIEW_DIR = os.path.join(BASE_DIR, "preview_v2")
VOICE_WAV = os.path.join(BASE_DIR, "aoede_3_8_pure.wav")
SFX_WAV = os.path.join(BASE_DIR, "sfx_v2.wav")
MIX_WAV = os.path.join(BASE_DIR, "mix_v2.wav")
OUT_MP4 = os.path.join(BASE_DIR, "braess_paradox_short_v2_aoede.mp4")
FINAL_MP4 = os.path.join(BASE_DIR, "20261126_道路を1本増やすと、なぜ渋滞が悪化する？_v2_Aoede.mp4")

DURATION = 27.5
FPS = 30
TOTAL_FRAMES = int(DURATION * FPS)  # 825 frames

def generate_sfx_wav(path, duration=27.5, sr=44100):
    n = int(duration * sr)
    buf = [0.0] * n

    def add_tone(start_s, dur_s, f_start, f_end, amp=0.14):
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
            env = min(1.0, u / 0.06) * math.exp(-4.5 * u)
            buf[idx] += amp * env * (math.sin(phase) + 0.25 * math.sin(2 * phase))

    def add_chime(start_s, freqs, amp=0.10):
        for k, f in enumerate(freqs):
            add_tone(start_s + k * 0.055, 0.40, f, f, amp=amp)

    # Synced to condensed 27.5s Gemini 3.8 Flash pure Aoede scene transitions
    add_chime(0.02, [523.25, 659.25], amp=0.11)          # 0.0s Hook
    add_tone(3.00, 0.18, 440, 587.33, amp=0.10)          # 3.00s Before
    add_chime(9.20, [587.33, 783.99, 1046.5], amp=0.11)  # 9.20s Shortcut added
    add_tone(10.30, 0.15, 660, 880, amp=0.08)            # 10.30s Bait badge
    for k in range(4):
        add_tone(11.8 + k * 0.75, 0.14, 280 - k * 14, 240 - k * 14, amp=0.07)
    add_chime(15.20, [349.23, 311.13], amp=0.12)         # 15.20s Jam alert
    add_chime(19.50, [523.25, 659.25, 783.99], amp=0.11) # 19.50s Takeaway

    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        raw = bytearray()
        for s in buf:
            v = max(-0.95, min(0.95, s))
            raw.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(raw)

def build_mixed_audio():
    generate_sfx_wav(SFX_WAV, DURATION)
    # Pad voice to 27.5s and mix with gentle SFX (voice dominant, clean broadcast loudness)
    cmd = [
        "ffmpeg", "-y",
        "-i", VOICE_WAV,
        "-i", SFX_WAV,
        "-filter_complex", (
            f"[0:a]apad=whole_dur={DURATION},volume=1.35[v];"
            "[1:a]volume=0.45[s];"
            "[v][s]amix=inputs=2:duration=longest:dropout_transition=0,"
            "alimiter=limit=0.95[out]"
        ),
        "-map", "[out]",
        "-ar", "44100",
        MIX_WAV,
    ]
    subprocess.run(cmd, check=True)
    print("Mixed audio created:", MIX_WAV)

def render_preview():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    times = [0.5, 5.0, 11.5, 17.0, 23.0]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH, wait_until="networkidle")
        page.evaluate("window.assetsReady")
        for idx, t in enumerate(times, 1):
            page.evaluate(f"window.renderFrame({t})")
            out = os.path.join(PREVIEW_DIR, f"v3_frame_{idx}.png")
            page.screenshot(path=out, type="png")
            print("Saved preview:", out)
        browser.close()

def render_full():
    build_mixed_audio()
    v3_mp4 = os.path.join(BASE_DIR, "braess-paradox_v03.mp4")
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-loglevel", "error",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-r", str(FPS),
        "-i", "-",
        "-i", MIX_WAV,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        "-metadata", "title=「道を増やすな！」良かれと思って作った近道で全員大渋滞になる理由【ブラエスのパラドックス】",
        "-metadata", "comment=episode=braess-paradox;rulebook=v1.8;voice=Aoede_Gemini_3_8;version=v03",
        "-movflags", "+faststart",
        "-shortest",
        v3_mp4,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH, wait_until="networkidle")
        page.evaluate("window.assetsReady")
        for f in range(TOTAL_FRAMES):
            t = f / FPS
            page.evaluate(f"window.renderFrame({t:.4f})")
            proc.stdin.write(page.screenshot(type="jpeg", quality=96))
            if (f + 1) % 150 == 0:
                print(f"Rendered {f + 1}/{TOTAL_FRAMES} frames ({t:.1f}s)...", flush=True)
        browser.close()

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print("FFmpeg exited with code:", rc, flush=True)
        sys.exit(rc)

    subprocess.run(["cp", "-f", v3_mp4, OUT_MP4], check=True)
    print("Successfully rendered:", v3_mp4, f"({os.path.getsize(v3_mp4)/1e6:.2f} MB)", flush=True)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        render_preview()
    else:
        render_full()
