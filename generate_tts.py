import os
import json
import base64
import wave
import subprocess
import urllib.request

KEY_PATH = "/home/antigravity/youtube_analysis/.gemini_key"
OUT_DIR = "/home/antigravity/youtube_analysis/braess_short"
RAW_WAV = os.path.join(OUT_DIR, "aoede_3_8_script_only.wav")
PURE_WAV = os.path.join(OUT_DIR, "aoede_3_8_pure.wav")

# High-retention condensed script (~26.4s pure speech / 27.5s video)
SCRIPT = (
    "道路を1本増やしたのに、なぜか渋滞が悪化する。"
    "まずは元の2つのルート。狭い道と広い道に半分ずつ分かれ、全員45分で着きます。"
    "ここに0分の近道を追加すると、一見30分に見えるため全員が殺到！"
    "結果、狭い道が渋滞し、この条件では全員60分に悪化。"
    "全員が最短を選ぶほど全体が遅くなる、ブラエスのパラドックス。"
    "道は減らした方が速いこともあるんです。"
)

def main():
    key = open(KEY_PATH).read().strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash-tts:generateContent?key={key}"

    # Pass pure script only (no prompt instructions in contents to avoid leakage)
    payload = {
        "contents": [{"parts": [{"text": SCRIPT}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": "Aoede"}
                }
            }
        }
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    inline = data["candidates"][0]["content"]["parts"][0]["inlineData"]
    audio_bytes = base64.b64decode(inline["data"])

    with open(RAW_WAV, "wb") as f:
        f.write(audio_bytes)

    # Trim pauses for tight, snappy delivery (pure Aoede, 44.1kHz)
    cmd = [
        "ffmpeg", "-y", "-i", RAW_WAV,
        "-af", (
            "silenceremove=start_periods=1:start_duration=0.01:start_threshold=-40dB,"
            "silenceremove=stop_periods=-1:stop_duration=0.16:stop_threshold=-38dB,"
            "aresample=44100"
        ),
        PURE_WAV,
    ]
    subprocess.run(cmd, check=True)

    with wave.open(RAW_WAV, "rb") as wf:
        raw_dur = wf.getnframes() / wf.getframerate()
    with wave.open(PURE_WAV, "rb") as wf:
        pure_dur = wf.getnframes() / wf.getframerate()
    print(f"Gemini 3.8 Flash TTS Raw: {raw_dur:.2f}s -> Pure trimmed: {pure_dur:.2f}s")

if __name__ == "__main__":
    main()
