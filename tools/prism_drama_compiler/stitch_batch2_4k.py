import os
from PIL import Image, ImageDraw, ImageFont

BASE = r"D:\283_World\_review_packs\batch2_shader_4k"
RAW = os.path.join(BASE, "raw")
REF01 = r"D:\283_World\_review_packs\multi_audit_pack_v3\ref_01_mano_kitchen.png"
if not os.path.exists(REF01):
    # Extract exact left half from previous 00_BATCH1_CAMERA_MATCH.png if standalone ref isn't saved
    REF01 = None

def get_font(sz):
    for f in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\segoeui.ttf"]:
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

f_title = get_font(44)
f_cap = get_font(28)

def make_grid(items, cols, cell_w, cell_h, title, out_path):
    pad = 24
    cap_h = 54
    top_h = 84
    rows = (len(items) + cols - 1) // cols
    W = cols * cell_w + (cols + 1) * pad
    H = top_h + rows * (cell_h + cap_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), (22, 24, 30))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 20), title, fill=(242, 244, 248), font=f_title)
    for idx, (fname, label) in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = top_h + pad + r * (cell_h + cap_h + pad)
        p = os.path.join(RAW, fname)
        im = Image.open(p).convert("RGB")
        im.thumbnail((cell_w, cell_h), Image.Resampling.LANCZOS)
        ox = x + (cell_w - im.width) // 2
        oy = y + (cell_h - im.height) // 2
        canvas.paste(im, (ox, oy))
        draw.text((x, y + cell_h + 10), label, fill=(220, 226, 236), font=f_cap)
    canvas.save(out_path, optimize=True)
    print("Saved:", out_path, canvas.size)

# 1. 00 Ref-01 vs Ours 4K Side-by-Side (2160px tall crisp sheet)
ours00 = Image.open(os.path.join(RAW, "00_Mano_Kitchen_4K.png")).convert("RGB")
prev_comp = Image.open(r"D:\283_World\_review_packs\batch1_fix_verify\00_BATCH1_CAMERA_MATCH.png").convert("RGB")
ref_crop = prev_comp.crop((20, 64, 1040, 1084)).resize((1800, 1800), Image.Resampling.LANCZOS)
ours_1800 = ours00.resize((1800, 1800), Image.Resampling.LANCZOS)
pad = 36
top_h = 90
cap_h = 54
c00 = Image.new("RGB", (1800 * 2 + pad * 3, 1800 + top_h + cap_h + pad), (22, 24, 30))
d00 = ImageDraw.Draw(c00)
d00.text((pad, 22), "Batch 2 Shader + 4K UHD — 00 Kitchen Match (Ref-01 vs Ours 2160x2160 Native 4K MSAA4)", fill=(242, 244, 248), font=f_title)
c00.paste(ref_crop, (pad, top_h))
c00.paste(ours_1800, (pad * 2 + 1800, top_h))
d00.text((pad, top_h + 1810), "Official In-Game Ref-01", fill=(220, 226, 236), font=f_cap)
d00.text((pad * 2 + 1800, top_h + 1810), "Ours Batch 2 (4K Native + Vivid Yellow + HairShadow + Rim + Warm Skin + DropShadow)", fill=(220, 226, 236), font=f_cap)
out00 = os.path.join(BASE, "00_BATCH2_4K_CAMERA_MATCH.png")
c00.save(out00, optimize=True)
print("Saved:", out00, c00.size)

# 2. 3-Column 4K Head Shader Close-Up Sheet (3960 x 1900 crisp!)
make_grid([
    ("B01_Mano_Head_4K.png",   "B01 Mano 4K | HairShadow + Eye Shadow + Warm Skin + Rim"),
    ("B03_Sakuya_Head_4K.png", "B03 Sakuya 4K | Dark Navy Angel Ring + Soft Brows + Outline"),
    ("B04_Yuika_Head_4K.png",  "B04 Yuika 4K | Dark Hair Ring + Oval Glasses + HairShadow"),
], cols=3, cell_w=1280, cell_h=1706, title="Batch 2 Shader 4K — Head & Face Close-Up Inspection (renderScale=1.0, 4x MSAA)", out_path=os.path.join(BASE, "01_BATCH2_4K_HEAD_SHADERS.png"))

# 3. 6-Panel 4K Full-Body Shader Variety Sheet (3960 x 3580 crisp!)
make_grid([
    ("B02_Meguru_Full_4K.png",      "B02 Meguru 4K | Rim + Black Thigh-High Sheer + White Shoe"),
    ("B05_Kaho_Full_4K.png",        "B05 Kaho 4K | Vivid Red Hair Angel Ring + Saturated Outfit"),
    ("B06_Rinze_Full_4K.png",       "B06 Rinze 4K | Black Tights Skin-Bleed Fresnel + Slippers"),
    ("B07_Fuyuko_AKZN_Full_4K.png", "B07 Fuyuko AKZN 4K | Sheer Black Tights + Gothic Specular"),
    ("B08_Koito_Full_4K.png",       "B08 Koito 4K | Twin-Tails + Gray Tights Sheer + White Shoe"),
    ("B09_Mano_Evening_4K.png",     "B09 Mano Evening 4K | Warm Sunset Light + HairShadow + Rim"),
], cols=3, cell_w=1280, cell_h=1706, title="Batch 2 Shader 4K — Full-Body Materials, Stockings, Angel Rings & Evening Mood", out_path=os.path.join(BASE, "02_BATCH2_4K_FULLBODY_SHADERS.png"))
