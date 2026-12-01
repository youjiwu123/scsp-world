"""Build Phase 1 48-pose contact sheets and 4K Photo Studio 1:1 close-up audit sheets."""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

CATALOG_PATH = Path(r"D:\283_World\docs\drama_catalog_v1\photo_poses_v1.catalog.json")
PHASE1_DIR = Path(r"D:\283_World\_review_packs\photo_studio_phase1")
STUDIO4K_DIR = Path(r"D:\283_World\_review_packs\photo_studio_4k_samples")


def load_font(size: int):
    for name in ("msyh.ttc", "simhei.ttf", "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def build_pose_sheet(poses: list[dict], title: str, out_path: Path, cols: int = 6) -> Path:
    tw, th = 320, 400
    pad = 12
    hdr = 64
    cap_h = 56
    rows = (len(poses) + cols - 1) // cols
    sw = cols * tw + (cols + 1) * pad
    sh = hdr + rows * (th + cap_h) + (rows + 1) * pad

    canvas = Image.new("RGB", (sw, sh), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(24)
    f_l1 = load_font(15)
    f_l2 = load_font(13)

    draw.text((pad, 16), title, fill=(248, 250, 252), font=f_title)

    for idx, p in enumerate(poses):
        c = idx % cols
        r = idx // cols
        x = pad + c * (tw + pad)
        y = hdr + pad + r * (th + cap_h + pad)
        img_p = PHASE1_DIR / p["thumbPath"]
        if img_p.exists():
            im = Image.open(img_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, y))
        is_safe = p["bigSkirtSafety"] == "SAFE_BIG_SKIRT"
        is_sit_blocked = p.get("bigSkirtSitPolicy") == "BIG_PUFFY_SKIRT_SIT_BLOCKED"
        bg = (22, 78, 99) if is_safe else ((127, 29, 29) if is_sit_blocked else (120, 53, 15))
        draw.rectangle([x, y + th, x + tw, y + th + cap_h], fill=bg)
        draw.text((x + 6, y + th + 4), f"[{p['code']}] {p['cnHint']}", fill=(248, 250, 252), font=f_l1)
        tag = "BIG_SKIRT_OK" if is_safe else ("NEED_ADMOT_SIT" if is_sit_blocked else "SLIM_PREF")
        fy = p.get("lowestFootYRelRootM", 0.0)
        draw.text(
            (x + 6, y + th + 28),
            f"{p['measuredCluster'].upper()} H={p['pelvisHeightM']:.2f} F={fy:.2f} | {tag}",
            fill=(186, 230, 253) if is_safe else ((254, 202, 202) if is_sit_blocked else (254, 215, 170)),
            font=f_l2,
        )

    canvas.save(out_path, optimize=True)
    return out_path


def build_4k_audit_sheet() -> Path | None:
    s1 = STUDIO4K_DIR / "sample_01_fuyuko_stand_mix_4k.png"
    s2 = STUDIO4K_DIR / "sample_02_toru_sofa_recline_4k.png"
    s3 = STUDIO4K_DIR / "sample_03_duo_sofa_and_stand_4k.png"
    s4 = STUDIO4K_DIR / "sample_04_fuyuko_18pl01_admot_sit_4k.png"
    s5 = STUDIO4K_DIR / "sample_05_toru_car_passenger_4k.png"
    s6 = STUDIO4K_DIR / "sample_06_toru_car_swimsuit_4k.png"
    if not (s1.exists() and s2.exists() and s3.exists()):
        return None

    im1 = Image.open(s1).convert("RGB")
    im2 = Image.open(s2).convert("RGB")
    im3 = Image.open(s3).convert("RGB")

    crops = [
        (im2.resize((960, 540), Image.Resampling.LANCZOS), "Sample 2 (4K->960): Toru Sofa Fixed Backrest + Extended Shins"),
        (im2.crop((1440, 1260, 2400, 1800)), "Sample 2 (1:1 4K Crop): Sofa Front Beam & Shin Clearance"),
        (im3.resize((960, 540), Image.Resampling.LANCZOS), "Sample 3 (4K->960): Duo Studio (Fuyuko Stand + Toru Sofa Fixed)"),
        (im3.crop((2080, 1400, 3040, 1940)), "Sample 3 (1:1 4K Crop): Duo Toru Sofa Shin Clearance"),
    ]
    if s4.exists():
        im4 = Image.open(s4).convert("RGB")
        crops.append((im4.resize((960, 540), Image.Resampling.LANCZOS), "Sample 4 (4K->960): Fuyuko 18PL01 + Official admot_dress_sitwait06"))
        crops.append((im4.crop((1440, 1180, 2400, 1720)), "Sample 4 (1:1 4K Crop): Pressed Skirt Fold & Boots/Knees"))
    if s6.exists():
        im6 = Image.open(s6).convert("RGB")
        crops.append((im6.resize((960, 540), Image.Resampling.LANCZOS), "Sample 6 (4K->960): BgModel_2081 Sedan Front-Passenger (20SW02 Swimsuit)"))
        crops.append((im6.crop((1400, 120, 2360, 660)), "Sample 6 (1:1 4K Crop): Swimsuit Face/Hair + _IrisUV Driver Gaze"))
    elif s5.exists():
        im5 = Image.open(s5).convert("RGB")
        crops.append((im5.resize((960, 540), Image.Resampling.LANCZOS), "Sample 5 (4K->960): BgModel_2081 Sunset Sedan Front-Passenger"))
        crops.append((im5.crop((1460, 180, 2420, 720)), "Sample 5 (1:1 4K Crop): Car Passenger Turn + _IrisUV Driver Gaze"))
    crops.append((im1.resize((960, 540), Image.Resampling.LANCZOS), "Sample 1 (4K->960): Fuyuko Stand+Peace+Wink+0.5s Cloth"))

    tw, th = 960, 540
    pad = 16
    hdr = 64
    cap_h = 34
    cols = 3
    rows = (len(crops) + cols - 1) // cols
    sw = cols * tw + (cols + 1) * pad
    sh = hdr + rows * (th + cap_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (sw, sh), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26)
    f_cap = load_font(16)
    draw.text((pad, 16), "PRISM 4-Slot AI Photo Studio — 4K Real-Shot & 1:1 Detail Audit Sheet (Dialogue B Real Cloth 0.5s)", fill=(248, 250, 252), font=f_title)

    for idx, (img, label) in enumerate(crops):
        c = idx % cols
        r = idx // cols
        x = pad + c * (tw + pad)
        y = hdr + pad + r * (th + cap_h + pad)
        canvas.paste(img, (x, y))
        draw.rectangle([x, y + th, x + tw, y + th + cap_h], fill=(30, 41, 59))
        draw.text((x + 10, y + th + 6), label, fill=(226, 232, 240), font=f_cap)

    out_path = STUDIO4K_DIR / "photo_studio_4k_audit_sheet.png"
    canvas.save(out_path, optimize=True)
    return out_path


def main() -> None:
    if CATALOG_PATH.exists():
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        poses = cat["poses"]
        part1 = [p for p in poses if p["category"] in ("stand", "sit")]
        part2 = [p for p in poses if p["category"] not in ("stand", "sit")]
        s1 = build_pose_sheet(part1, f"PRISM Photo Menu Phase 1A — Standing & Seated ({len(part1)} poses, Fuyuko 18AKZN + 0.5s Cloth)", PHASE1_DIR / "photo_menu_sheet_1_stand_sit.png", cols=7)
        s2 = build_pose_sheet(part2, f"PRISM Photo Menu Phase 1B — Upper-Body Gestures & UCS ({len(part2)} poses, AvatarMask-ready)", PHASE1_DIR / "photo_menu_sheet_2_gestures.png", cols=5)
        print(f"Sheets built: {s1} | {s2}")
    audit = build_4k_audit_sheet()
    if audit:
        print(f"4K Audit sheet built: {audit}")


if __name__ == "__main__":
    main()
