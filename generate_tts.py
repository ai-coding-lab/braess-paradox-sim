import os
import json
import base64
import wave
import subprocess
import urllib.request

KEY_PATH = "/home/antigravity/youtube_analysis/.gemini_key"
OUT_DIR = "/home/antigravity/youtube_analysis/braess_short"
RAW_WAV = os.path.join(OUT_DIR, "aoede_raw.wav")
PROC_WAV = os.path.join(OUT_DIR, "aoede_clean.wav")

# Tagless, calm science-documentary script for Aoede (single batch generation)
SCRIPT = (
    "道路を1本増やしたのに、なぜか渋滞が悪化する。モデルで動かしてみます。"
    "まず、近道がない2つのルートです。車が増えると遅くなる狭い道と、時間が一定の広い道。"
    "半分ずつ分かれれば、この条件では全員45分で着きます。"
    "では、真ん中に0分で渡れる近道を追加するとどうなるか。"
    "15分と15分で、一見30分に見えるため、全員が近道ルートに殺到します。"
    "結果、狭い道2本が渋滞し、この条件では全員60分に悪化。"
    "全員が最短を選ぶほど全体は遅くなる、ブラエスのパラドックス。"
    "ソウルやニューヨークでも、道路を減らして渋滞が改善しました。"
)

def main():
    key = open(KEY_PATH).read().strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={key}"
    prompt = (
        "低めで落ち着いた科学番組のナレーション調で、過度に明るくせず、静かに明瞭に以下の日本語原稿をそのまま読み上げてください。\n\n"
        + SCRIPT
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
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
    pcm_bytes = base64.b64decode(inline["data"])

    with wave.open(RAW_WAV, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_bytes)

    # Trim leading silence, shorten long pauses, and keep calm lower pitch (pitch=0.94, tempo=1.06 via rubberband)
    cmd = [
        "ffmpeg", "-y", "-i", RAW_WAV,
        "-af", (
            "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,"
            "silenceremove=stop_periods=-1:stop_duration=0.18:stop_threshold=-40dB,"
            "rubberband=tempo=1.06:pitch=0.94,"
            "aresample=44100"
        ),
        PROC_WAV,
    ]
    subprocess.run(cmd, check=True)

    # Print exact duration
    with wave.open(RAW_WAV, "rb") as wf:
        raw_dur = wf.getnframes() / wf.getframerate()
    with wave.open(PROC_WAV, "rb") as wf:
        proc_dur = wf.getnframes() / wf.getframerate()
    print(f"Raw Aoede duration: {raw_dur:.2f}s -> Processed: {proc_dur:.2f}s")

if __name__ == "__main__":
    main()
