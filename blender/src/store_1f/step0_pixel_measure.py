"""Step 0 Helper: Overlay fine pixel rulers on 00329.jpg & 00869.jpg for exact photogrammetry."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REF_DIR = Path(r"D:\DeepSeek-Workspaces\default-workspace\projects\shinycolors\output\seiseki_283_world\references\enza_bg_all")
OUT_DIR = Path(r"D:\283_World\blender\renders\gate2_store_1f")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def make_grid(img_path: Path, out_path: Path) -> tuple[int, int]:
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    draw = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 12)
    except Exception:
        font = ImageFont.load_default()

    # 20px minor grid, 100px major grid
    for x in range(0, w, 20):
        col = (255, 60, 60) if x % 100 == 0 else (255, 220, 40)
        if x % 100 == 0:
            draw.line([(x, 0), (x, h)], fill=col, width=1)
            draw.rectangle([x + 2, 2, x + 34, 16], fill=(0, 0, 0))
            draw.text((x + 3, 2), str(x), fill=(255, 255, 100), font=font)
            draw.rectangle([x + 2, h - 18, x + 34, h - 2], fill=(0, 0, 0))
            draw.text((x + 3, h - 17), str(x), fill=(255, 255, 100), font=font)
        elif x % 50 == 0:
            draw.line([(x, 0), (x, h)], fill=(120, 220, 255), width=1)
    for y in range(0, h, 20):
        if y % 100 == 0:
            draw.line([(0, y), (w, y)], fill=(255, 60, 60), width=1)
            draw.rectangle([2, y + 2, 34, y + 16], fill=(0, 0, 0))
            draw.text((3, y + 2), str(y), fill=(255, 255, 100), font=font)
            draw.rectangle([w - 36, y + 2, w - 2, y + 16], fill=(0, 0, 0))
            draw.text((w - 34, y + 2), str(y), fill=(255, 255, 100), font=font)
        elif y % 50 == 0:
            draw.line([(0, y), (w, y)], fill=(120, 220, 255), width=1)

    im.save(out_path)
    return w, h


def analyze_edges():
    im0 = np.array(Image.open(REF_DIR / "00329.jpg").convert("RGB"), dtype=np.float32)
    im1 = np.array(Image.open(REF_DIR / "00869.jpg").convert("RGB"), dtype=np.float32)
    h, w, _ = im0.shape
    print(f"Image size: {w}x{h}")

    # Find bright window bbox in 00329.jpg (sRGB luminance > 235 in center region)
    lum0 = 0.299 * im0[:, :, 0] + 0.587 * im0[:, :, 1] + 0.114 * im0[:, :, 2]
    win_mask = (lum0 > 235)
    win_mask[:120, :] = False
    win_mask[440:, :] = False
    win_mask[:, :300] = False
    win_mask[:, 720:] = False
    ys, xs = np.where(win_mask)
    print(f"00329 Bright Window glass pixels: x=[{xs.min()}, {xs.max()}] (w={xs.max()-xs.min()}), y=[{ys.min()}, {ys.max()}] (h={ys.max()-ys.min()})")

    # Find outer aluminum frame by gradient around window in 00869.jpg
    lum1 = 0.299 * im1[:, :, 0] + 0.587 * im1[:, :, 1] + 0.114 * im1[:, :, 2]
    # Vertical profile at x=450 (inside left pane)
    prof_v = lum1[:, 450]
    # Horizontal profile at y=280
    prof_h = lum1[280, :]
    # Print transitions near expected borders
    print("00869 Top ceiling-beam-wall vertical luminance (x=500, y=100..210 step 5):")
    print([(y, round(float(lum1[y, 500]), 1)) for y in range(100, 215, 5)])
    print("00869 Floor-wall seam at x=500 (y=500..600 step 5):")
    print([(y, round(float(lum1[y, 500]), 1)) for y in range(500, 600, 5)])

    # Find 00869 reflected door in window (x in [450..580], y in [260..390])
    door_band = lum1[320, 440:590]
    dx_grad = np.diff(door_band)
    left_edge = 440 + int(np.argmin(dx_grad[:60]))
    right_edge = 440 + 60 + int(np.argmax(dx_grad[60:]))
    # Top of door at x=515
    door_v = lum1[240:340, 515]
    top_edge = 240 + int(np.argmin(np.diff(door_v)))
    print(f"00869 Reflected door approx pixels: x=[{left_edge}, {right_edge}] (w={right_edge-left_edge}), y_top={top_edge}")


if __name__ == "__main__":
    w, h = make_grid(REF_DIR / "00329.jpg", OUT_DIR / "step0_grid_00329.png")
    make_grid(REF_DIR / "00869.jpg", OUT_DIR / "step0_grid_00869.png")
    analyze_edges()
