"""Step 6: reorganize sign outputs into a simple per-sign Gemini job layout (copy/move only, no deletion, no redraw)."""
import shutil
from pathlib import Path

ROOT = Path(r"D:\283_World\blender\textures\ext_283")
OLD = ROOT / "step6_rectified"
NEW = ROOT / "step6_招牌"
JOBS = NEW / "01_丢AIStudio"
READY = NEW / "02_直接能用"
ARCH = NEW / "03_资料备查"

GENERAL = """这是一张日本动画背景（偶像大师 闪耀色彩）里的店铺招牌，已经做过透视拉正，但分辨率很低、有 JPEG 噪点。
请把它高清化，输出正面平视、无透视的平面招牌贴图：
1. 版式、配色、字形、插画线条必须和原图一致，不要改设计、不要加新元素；
2. 原图里看不清的小字，保持成模糊的手绘笔触，不要编造能读出来的新文字；
3. 去掉 JPEG 噪点和树叶/电线遮挡，保留二次元水粉手绘质感，不要写实照片风；
4. 输出宽高比为 {ratio}，长边至少 2048 像素，PNG。"""

# (folder, sign id, [(upload name, source file)], ratio, extra lines or full custom prompt)
J = [
    ("01_靴屋", "S08", [("rect", "S08_rect_raw_x4.png"), ("off", "S08_scsp0381_official_x4.png")], "3:2（横版）",
     "补充：以第 1 张为准——米色底、左侧竖红条、顶部红色小字（保持模糊）、粗黑「靴屋」二字、下方皮鞋线稿；第 2 张是官方贴图，只用来对照版式。"),
    ("02_本书店招牌", "S09", [("rect", "S09_rect_raw_x4.png"), ("off", "S09_scsp0381_official_x4.png")], "8:3（横版）",
     "补充：绿色招牌、左侧白色方块里一个「本」字；第 1 张下缘被雨棚挡住，用第 2 张官方贴图补全「本」字下半；右侧三行小字保持模糊笔触。"),
    ("03_洗衣店主灯箱", "S02", [("off", "S02_scsp0381_official_x4.png"), ("rect", "S02_rect_raw_x4.png")], "9:2（横长条）",
     "补充：以第 1 张官方贴图为母版（第 2 张原画被树挡住，只参考颜色）——白色灯箱、上下橙色细条、左侧蓝色方块小标、青蓝色圆体字「クリーニング」，不要树影。"),
    ("04_小狗小猫海报", "S07", [("rect", "S07_rect_raw_x4.png"), ("off", "S07_scsp0381_official_x4.png")], "3:4（竖版）",
     "补充：黑色柴犬幼犬 + 白猫坐在草地上，蓝天白云；顶部白字「健康と安心を」，下方白字描红边「Dogs & Cats」。"),
    ("05_宠物店玻璃字", "S06", [("rect", "S06_rect_raw_x4.png")], "2:1（横版）",
     "补充：只要玻璃上的白色衬线英文字「pet shop」和「Dogs & Cats」，输出透明背景 PNG，不要玻璃、门框、店内景和海报，字的位置和大小与原图一致。"),
    ("06_BOOKS DVD竖牌", "S10", [("rect", "S10_rect_raw_x4.png")], "1:7（细长竖牌）",
     "补充：偏粉的鲑红色底，白色大写字母竖排「B O O K S D V D」，不要改成正红色，不要改成小写。"),
    ("07_洗衣店价目黄条", "S03", [("off", "S03_scsp0381_official_x4.png"), ("rect", "S03_rect_raw_x4.png")], "13:1（超长横条）",
     "补充：以第 1 张官方贴图为母版——黄色底，「20円 セーター ズボン カーディガン スカート 320」等字样，右段有红/蓝色块和「6時」；读不清的保持模糊。"),
    ("08_洗衣店粉色竖牌", "S04", [("off", "S04_scsp0381_official_x4.png"), ("rect", "S04_rect_raw_x4.png")], "1:4（竖牌）",
     "补充：粉红底，白色竖排「クリーニング」，顶部有黄色小标。"),
    ("09_洗衣店橱窗贴", "S05", [("off", "S05_scsp0381_official_x4.png")], "9:4（横版）",
     "补充：玻璃上两张贴纸——左「ワイシャツ 120円」（白底、紫色衬衫图标、红色价格），右「会員サービス 20%off 100円」；玻璃后的店内景可简化成浅灰蓝玻璃。"),
    ("10_本红色立式灯箱", "S11", [("off", "S11_scsp0381_official_x4.png"), ("rect", "S11_rect_raw_x4.png")], "2:3（竖版）",
     "补充：浅灰白方块里一个深灰「本」字，下方一条红色横带，外圈细木框。"),
    ("11_书店小黑板", "S12", [("rect", "S12_rect_raw_x4.png"), ("off", "S12_scsp0381_official_x4.png")], None,
     """这是一张日本动画背景（偶像大师 闪耀色彩）里书店门口的 A 字立式小黑板，已透视拉正但很模糊。
请重绘成高清正面平视的黑板贴图：
1. 保留原图的深绿色黑板、浅色木框和整体构图，二次元水粉手绘质感，不要写实照片风；
2. 黑板上用白色粉笔手写以下 5 行日文（逐字照抄，不要增删或改字），竖版居中偏左排列、第一行最大：
   ★本日入荷★
   コミック新刊
   各誌 最新号
   文庫フェア開催中
   OPEN 10:00〜20:00
3. 第一行「★本日入荷★」用黄色粉笔，星星用粉色粉笔；其余为白色粉笔；字迹是店员随手写的手写体，略有粉笔颗粒和擦痕；
4. 右下角用粉笔画一个小小的翻开的书本涂鸦；
5. 输出宽高比为 4:7（竖版），长边至少 2048 像素，PNG。"""),
    ("12_邻楼鞋子招牌", "S13", [("off", "S13_scsp0381_official_x4.png"), ("rect", "S13_rect_raw_x4.png")], "11:2（横长条）",
     "补充：以第 1 张官方贴图为母版——桃粉到青绿的渐变底，上面一只青绿色运动鞋线稿；不要加任何文字（原画没有字），去掉电线。"),
    ("13_宠物店立式灯箱", "S14", [("off", "S14_scsp0381_official_x4.png")], None,
     """这是一张日本动画背景（偶像大师 闪耀色彩）里宠物店门口的立式内照灯箱贴图（官方 3D 贴图，很模糊）。
请重绘成高清正面平视的灯箱面板贴图：
1. 保留原图的深灰细边框、白色发光底、两段竖排棕色字的版式（上段字多、下段字少，中间有小间隔），二次元水粉手绘质感；
2. 文字逐字照抄、日文竖排（从上到下），不要增删或改字：
   上段：トリミング
   下段：ホテル
3. 字色为暖棕色，圆润的招牌字，字间距均匀；不要加爪印、图标或其他文字；
4. 输出宽高比为 2:5（竖版），长边至少 2048 像素，PNG。"""),
]


def main():
    for d in (JOBS, READY, ARCH):
        d.mkdir(parents=True, exist_ok=True)
    # 1) archive: move the whole old output folder (nothing deleted)
    arch_rect = ARCH / "拉正与官方原图"
    if OLD.exists() and not arch_rect.exists():
        shutil.move(str(OLD), str(arch_rect))
    gem = arch_rect / "for_gemini"
    # 2) ready-to-use
    shutil.copy2(arch_rect / "S01_T_office_Window_digits_exterior_mirrored.png", READY / "283窗贴_官方原版_外立面镜像_透明.png")
    shutil.copy2(arch_rect / "S01_T_office_Window_frosted_exterior_mirrored.png", READY / "283窗贴_官方原版_外立面镜像_磨砂底.png")
    # 3) per-sign jobs
    for folder, sid, ups, ratio, extra in J:
        d = JOBS / folder
        d.mkdir(exist_ok=True)
        for i, (_, fn) in enumerate(ups, 1):
            shutil.copy2(gem / fn, d / f"上传{i}.png")
        if ratio is None:
            prompt = extra
        else:
            prompt = GENERAL.format(ratio=ratio) + "\n" + extra
        if len(ups) == 2:
            prompt = "（我上传了 2 张图，第 1 张为主，第 2 张为参考）\n" + prompt
        (d / "提示词.txt").write_text(prompt + "\n", encoding="utf-8")
        print(folder, sid, len(ups))


if __name__ == "__main__":
    main()
