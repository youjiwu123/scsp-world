"""Generate frame-accurate 60fps vowel + energy lip-sync curve for Nichika's 3.01s voice line:
「ばーかばーか　あほまぬけー！！」
Source: D:\\enza\\voice\\voice\\events\\produce_communications\\102400100141\\1024001001410010.m4a
"""
from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

WAV_PATH = Path(r"<USER_HOME>\.gemini\antigravity\brain\44869bdd-8175-48db-9d92-2967cec3023c\scratch\nichika_baka.wav")
OUT_JSON = Path(r"D:\283_World\tools\prism_drama_compiler\samples_out\nichika_easter_egg_lipsync.json")

FPS = 60
LEAD_IN_FRAMES = 18     # 0.30s cheerful setup before voice begins
HOLD_OUT_FRAMES = 24    # 0.40s smug pose hold after voice ends
OFFSET_FRAMES = 3       # 50ms natural visual anticipation before acoustic energy peak

# Exact mora vowel schedule read directly from the 16kHz RMS waveform of 1024001001410010.m4a:
#   0.00..0.41s: ばー (a)
#   0.41..0.61s: か   (a)
#   0.61..0.96s: ばー (a)
#   0.96..1.28s: か   (a)
#   1.28..1.56s: pause
#   1.56..1.77s: あ   (a)
#   1.77..1.97s: ほ   (o)
#   1.97..2.13s: ま   (a)
#   2.13..2.31s: ぬ   (u)
#   2.31..2.96s: けー!! (e)
VOWEL_SEGMENTS = [
    (0.00, 1.32, "a"),
    (1.32, 1.54, "none"),
    (1.54, 1.77, "a"),
    (1.77, 1.97, "o"),
    (1.97, 2.13, "a"),
    (2.13, 2.31, "u"),
    (2.31, 3.05, "e"),
]


def vowel_at(t_sec: float) -> str:
    for t0, t1, v in VOWEL_SEGMENTS:
        if t0 <= t_sec < t1:
            return v
    return "none"


def main() -> int:
    with wave.open(str(WAV_PATH), "rb") as w:
        sr = w.getframerate()
        n = w.getnframes()
        raw = w.readframes(n)
    samples = struct.unpack(f"<{n}h", raw)
    dur_sec = n / sr
    voice_frames = int(math.ceil(dur_sec * FPS))
    total_frames = LEAD_IN_FRAMES + voice_frames + HOLD_OUT_FRAMES

    # Compute 60fps RMS energy normalized to [0, 1]
    rms = []
    for f in range(voice_frames):
        i0 = int(f * sr / FPS)
        i1 = min(n, int((f + 1) * sr / FPS))
        seg = samples[i0:i1]
        r = math.sqrt(sum(x * x for x in seg) / max(1, len(seg))) / 32768.0
        rms.append(r)
    mx = max(rms) or 1.0
    norm = [min(1.0, (r / mx) ** 0.72) for r in rms]  # slight compression so quiet vowels still open cleanly

    # Build per-frame [a, i, u, e, o] weights with 3-frame smooth low-pass filter
    raw_frames = []
    for f in range(total_frames):
        vf = f - LEAD_IN_FRAMES + OFFSET_FRAMES
        if 0 <= vf < voice_frames:
            t_sec = vf / FPS
            e = norm[vf]
            v = vowel_at(t_sec)
            if e < 0.08 or v == "none":
                w_vec = [0.0, 0.0, 0.0, 0.0, 0.0]
            else:
                # Primary vowel + tiny secondary blend for lively anime mouth shape
                gain = min(0.95, max(0.18, e * 1.05))
                if v == "a":
                    w_vec = [gain, 0.0, 0.0, 0.08 * gain, 0.0]
                elif v == "o":
                    w_vec = [0.15 * gain, 0.0, 0.0, 0.0, gain]
                elif v == "u":
                    w_vec = [0.0, 0.0, gain, 0.0, 0.12 * gain]
                elif v == "e":
                    w_vec = [0.18 * gain, 0.0, 0.0, gain, 0.0]
                else:
                    w_vec = [0.0, gain, 0.0, 0.0, 0.0]
        else:
            w_vec = [0.0, 0.0, 0.0, 0.0, 0.0]
        raw_frames.append(w_vec)

    # Smooth across [f-1, f, f+1] with weights [0.22, 0.56, 0.22]
    smooth = []
    for f in range(total_frames):
        acc = [0.0] * 5
        for df, k in ((-1, 0.22), (0, 0.56), (1, 0.22)):
            idx = max(0, min(total_frames - 1, f + df))
            for c in range(5):
                acc[c] += raw_frames[idx][c] * k
        smooth.append([round(x, 4) for x in acc])

    payload = {
        "fps": FPS,
        "leadInFrames": LEAD_IN_FRAMES,
        "voiceDurationSec": round(dur_sec, 4),
        "voiceDelayMs": int(round(LEAD_IN_FRAMES / FPS * 1000.0)),
        "totalFrames": total_frames,
        "voiceFile": r"D:\enza\voice\voice\events\produce_communications\102400100141\1024001001410010.m4a",
        "transcript": "ばーかばーか　あほまぬけー！！",
        "frames": smooth,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}: totalFrames={total_frames} ({total_frames/FPS:.2f}s), voiceDelayMs={payload['voiceDelayMs']}ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
