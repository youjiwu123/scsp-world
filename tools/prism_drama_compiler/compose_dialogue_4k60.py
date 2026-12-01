"""Composite authentic Shiny Colors Song for Prism (SCSP) pearl-white frosted-crystal ADV
dialogue box at native 4K60 (3840x2160 @ 60fps) onto the Unity 4K60 clean master MP4,
matching `PrismDialogueBoxView.cs` + `PrismUiTheme.cs` 1:1 (zero audio needed, 65ms/char typewriter).

Also composites the exact dialogue box onto the 6 4K PNG keyframes for visual inspection!
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = Path(r"D:\MOZA Pit House\bin\ffmpeg.exe")
TIMELINE_PATH = Path(r"D:\283_World\tools\prism_drama_compiler\samples_out\swimsuit_office_25s_timeline_v2.json")
OUT_DIR = Path(r"D:\283_World\blender\renders\v42_video_archive\02_drama_4k60")
CLEAN_MP4 = OUT_DIR / "swimsuit_office_clean_25s_4K60.mp4"
FINAL_MP4 = OUT_DIR / "swimsuit_office_dialogue_25s_4K60_bgm.mp4"
BGM_OGG = Path(r"D:\283_World\unity_283\Assets\_PRISM\GamePack\Resources\BGM\bgm_003_sunny_daily.ogg")
CLEAN_KEYS = OUT_DIR / "swimsuit_office_clean_25s_4K60_keyframes"
FINAL_KEYS = OUT_DIR / "swimsuit_office_dialogue_25s_4K60_keyframes"
HEX_FRAME_PNG = Path(r"D:\283_World\unity_283\Assets\_PRISM\GamePack\Resources\UiSprites\PrismHexFrame.png")

W, H, FPS = 3840, 2160, 60
STRIP_Y = 1600
STRIP_H = H - STRIP_Y  # 560px bottom strip = 4x faster pipe throughput!
CHARS_PER_SEC = 1000.0 / 65.0  # 65ms/char (AGENTS.md standard)

SPEAKER_STYLES = {
    "fuyuko": ("黛 冬优子", "Straylight", (56, 199, 89)),
    "toru":   ("浅仓 透",   "noctchill",  (42, 185, 200)),
}


def load_cjk_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [r"C:\Windows\Fonts\Dengb.ttf", r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"]
        if bold else
        [r"C:\Windows\Fonts\Deng.ttf", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_prism_ribbon(w: int, h: int) -> Image.Image:
    stops = [
        (0.00, (20, 163, 245)),
        (0.30, (82, 214, 252)),
        (0.58, (194, 209, 255)),
        (0.84, (250, 166, 209)),
        (1.00, (255, 214, 115)),
    ]
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for x in range(w):
        t = x / max(1, w - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                c = tuple(int(c0[k] + (c1[k] - c0[k]) * u) for k in range(3))
                break
        for y in range(h):
            px[x, y] = (c[0], c[1], c[2], 242)
    return im


class PrismDialogueOverlayRenderer:
    def __init__(self) -> None:
        self.f_name = load_cjk_font(46, bold=True)
        self.f_unit = load_cjk_font(28, bold=True)
        self.f_body = load_cjk_font(56, bold=False)
        self.f_caret = load_cjk_font(32, bold=True)
        self.ribbon = build_prism_ribbon(2424, 8)
        self.hex_src = Image.open(HEX_FRAME_PNG).convert("RGBA").resize((48, 48), Image.Resampling.LANCZOS) if HEX_FRAME_PNG.exists() else None
        self.cache: dict[tuple, Image.Image] = {}
        self.base_cache: dict[tuple, Image.Image] = {}
        self.empty_strip = Image.new("RGBA", (W, STRIP_H), (0, 0, 0, 0))
        self.empty = Image.new("RGBA", (W, H), (0, 0, 0, 0))

        # Pre-render the blurred drop shadow + main frosted crystal box ONCE in 3840x560 strip coordinates!
        self.bw, self.bh = 2480, 328
        self.bx = (W - self.bw) // 2
        self.by_full = H - 80 - self.bh
        self.by = self.by_full - STRIP_Y

        sh = Image.new("RGBA", (W, STRIP_H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([self.bx - 4, self.by + 10, self.bx + self.bw + 4, self.by + self.bh + 18], radius=34, fill=(24, 52, 92, 68))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        d = ImageDraw.Draw(sh)
        d.rounded_rectangle(
            [self.bx, self.by, self.bx + self.bw, self.by + self.bh],
            radius=32,
            fill=(251, 253, 255, 234),
            outline=(186, 217, 245, 224),
            width=3,
        )
        sh.alpha_composite(self.ribbon, (self.bx + 28, self.by + 2))
        self.static_box = sh

    def _tint_hex(self, rgb: tuple[int, int, int]) -> Image.Image | None:
        if self.hex_src is None:
            return None
        r, g, b = rgb
        out = Image.new("RGBA", self.hex_src.size)
        sp, dp = self.hex_src.load(), out.load()
        for y in range(self.hex_src.height):
            for x in range(self.hex_src.width):
                _, _, _, a = sp[x, y]
                dp[x, y] = (r, g, b, a)
        return out

    def _get_speaker_base(self, speaker: str, unit: str, accent: tuple[int, int, int]) -> Image.Image:
        k = (speaker, unit, accent)
        if k in self.base_cache:
            return self.base_cache[k]
        ov = self.static_box.copy()
        d = ImageDraw.Draw(ov)
        bx, by, bw, bh = self.bx, self.by, self.bw, self.bh
        d.rounded_rectangle([bx + 36, by + 48, bx + 48, by + bh - 44], radius=6, fill=(*accent, 255))
        pw, ph = 640, 88
        px0, py0 = bx + 52, by - 42
        d.rounded_rectangle([px0, py0 + 6, px0 + pw, py0 + ph + 6], radius=44, fill=(24, 52, 92, 34))
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=44, fill=(255, 255, 255, 248), outline=(188, 220, 246, 220), width=3)
        hex_img = self._tint_hex(accent)
        if hex_img is not None:
            ov.alpha_composite(hex_img, (px0 + 28, py0 + 20))
        else:
            d.ellipse([px0 + 32, py0 + 24, px0 + 72, py0 + 64], fill=(*accent, 255))
        d.text((px0 + 92, py0 + 18), speaker, font=self.f_name, fill=(38, 50, 72, 255))
        uw = d.textlength(unit, font=self.f_unit)
        d.text((px0 + pw - 36 - uw, py0 + 29), unit, font=self.f_unit, fill=(100, 119, 144, 255))
        self.base_cache[k] = ov
        return ov

    def render_strip(self, speaker: str, unit: str, accent: tuple[int, int, int], text: str, show_caret: bool, caret_dy: int, alpha: float) -> Image.Image:
        if alpha <= 0.01:
            return self.empty_strip
        a_bucket = int(round(alpha * 255))
        key = (speaker, unit, accent, text, show_caret, caret_dy if show_caret else 0, a_bucket)
        if key in self.cache:
            return self.cache[key]

        ov = self._get_speaker_base(speaker, unit, accent).copy()
        d = ImageDraw.Draw(ov)
        bx, by, bw, bh = self.bx, self.by, self.bw, self.bh

        body_x = bx + 88
        body_y = by + 84
        if len(text) <= 36:
            d.text((body_x, body_y), text, font=self.f_body, fill=(34, 45, 65, 255))
        else:
            d.text((body_x, body_y - 10), text[:34], font=self.f_body, fill=(34, 45, 65, 255))
            d.text((body_x, body_y + 68), text[34:], font=self.f_body, fill=(34, 45, 65, 255))

        if show_caret:
            d.text((bx + bw - 82, by + bh - 68 + caret_dy), "▼", font=self.f_caret, fill=(*accent, 235))

        if a_bucket < 255:
            r, g, b, a_ch = ov.split()
            a_ch = a_ch.point(lambda v: int(v * a_bucket / 255))
            ov = Image.merge("RGBA", (r, g, b, a_ch))

        if len(self.cache) < 512:
            self.cache[key] = ov
        return ov


def evaluate_cue(cues: list[dict], frame: int) -> tuple[dict | None, str, bool, int, float]:
    fade_in, hold_after, fade_out = 10, 24, 12
    for i, c in enumerate(cues):
        nxt = cues[i + 1]["startFrame"] if i + 1 < len(cues) else 10**9
        s0 = max(0, c["startFrame"] - fade_in)
        h_end = min(nxt - 6, c["endFrame"] + hold_after)
        f_end = min(nxt - 1, h_end + fade_out)
        if s0 <= frame <= f_end:
            if frame < c["startFrame"]:
                alpha = (frame - s0) / max(1, fade_in)
            elif frame <= h_end:
                alpha = 1.0
            else:
                alpha = max(0.0, 1.0 - (frame - h_end) / max(1, f_end - h_end))
            full = c["text"]
            if frame <= c["startFrame"]:
                return c, "", False, 0, alpha
            speech_sec = max(0.4, (c["endFrame"] - c["startFrame"]) / FPS)
            type_sec = min(len(full) / CHARS_PER_SEC, speech_sec * 0.82)
            elap = (frame - c["startFrame"]) / FPS
            shown = len(full) if type_sec <= 0.01 else max(1, min(len(full), math.ceil((elap / type_sec) * len(full))))
            done = shown >= len(full)
            dy = int(round(math.sin((frame / FPS) * 6.5) * 6.0)) if done else 0
            return c, full[:shown], done, dy, alpha
    return None, "", False, 0, 0.0


def main() -> int:
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    duration = int(tl["durationFrames"])
    cues: list[dict] = []
    for aid, act in tl["actors"].items():
        sp, unit, acc = SPEAKER_STYLES.get(aid, (act.get("displayName", aid), act.get("unitLabel", "283 Pro"), (30, 175, 242)))
        sp = act.get("displayName", sp)
        unit = act.get("unitLabel", unit)
        for le in act.get("lipEvents", []):
            txt = (le.get("text") or "").strip()
            if txt:
                cues.append({
                    "actor": aid, "speaker": sp, "unit": unit, "accent": acc,
                    "text": txt, "startFrame": int(le["startFrame"]), "endFrame": int(le["endFrame"]),
                })
    cues.sort(key=lambda x: x["startFrame"])

    renderer = PrismDialogueOverlayRenderer()

    # 1. Composite onto the 6 4K PNG keyframes first (instant visual inspection!)
    FINAL_KEYS.mkdir(parents=True, exist_ok=True)
    for kp in sorted(CLEAN_KEYS.glob("key_f*.png")):
        fno = int(kp.stem.split("key_f")[1])
        base = Image.open(kp).convert("RGBA")
        cue, txt, done, dy, alpha = evaluate_cue(cues, fno)
        if cue and alpha > 0.01:
            st = renderer.render_strip(cue["speaker"], cue["unit"], cue["accent"], txt, done, dy, alpha)
            base.alpha_composite(st, (0, STRIP_Y))
        out_k = FINAL_KEYS / kp.name
        base.convert("RGB").save(out_k, optimize=True)
        print(f"Keyframe {kp.name}: alpha={alpha:.2f} text={txt!r}")

    # 2. Stream 3840x560 bottom-strip RGBA overlay frames straight into ffmpeg + official BGM!
    # Redirect stderr to log file so ffmpeg NEVER deadlocks on Windows pipe buffer!
    log_path = OUT_DIR / "compose_dialogue_4k60_ffmpeg.log"
    cmd = [
        str(FFMPEG), "-y", "-loglevel", "warning",
        "-i", str(CLEAN_MP4),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{STRIP_H}", "-r", str(FPS), "-i", "-",
    ]
    if BGM_OGG.exists():
        cmd += ["-stream_loop", "-1", "-t", "25.0", "-i", str(BGM_OGG)]
        fc = (
            f"[0:v][1:v]overlay=0:{STRIP_Y}:shortest=1,format=yuv420p[v];"
            f"[2:a]atrim=0:25.0,asetpts=PTS-STARTPTS,volume=0.28,afade=t=in:st=0:d=0.45,afade=t=out:st=23.2:d=1.8[a]"
        )
        cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "h264_mf", "-b:v", "45M", "-maxrate", "65M",
                "-c:a", "aac", "-b:a", "192k", "-t", "25.0",
                "-movflags", "+faststart", str(FINAL_MP4)]
    else:
        cmd += [
            "-filter_complex", f"[0:v][1:v]overlay=0:{STRIP_Y}:shortest=1,format=yuv420p[v]",
            "-map", "[v]",
            "-c:v", "h264_mf", "-b:v", "45M", "-maxrate", "65M",
            "-movflags", "+faststart", str(FINAL_MP4),
        ]

    with open(log_path, "wb") as log_f:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log_f)
        assert proc.stdin is not None
        empty_bytes = renderer.empty_strip.tobytes()
        bytes_cache: dict[int, bytes] = {}
        for f in range(duration):
            cue, txt, done, dy, alpha = evaluate_cue(cues, f)
            if not cue or alpha <= 0.01:
                proc.stdin.write(empty_bytes)
            else:
                st = renderer.render_strip(cue["speaker"], cue["unit"], cue["accent"], txt, done, dy, alpha)
                oid = id(st)
                b = bytes_cache.get(oid)
                if b is None:
                    b = st.tobytes()
                    if len(bytes_cache) < 512:
                        bytes_cache[oid] = b
                proc.stdin.write(b)
            if (f + 1) % 300 == 0:
                print(f"Encoded {f + 1}/{duration}", flush=True)
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        err = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
        print("FFMPEG ERROR:", err[-1500:])
        return rc
    print(f"Wrote {FINAL_MP4} ({FINAL_MP4.stat().st_size / 1024 / 1024:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
