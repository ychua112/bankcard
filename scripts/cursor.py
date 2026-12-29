"""產生網站的滑鼠游標（虹彩玻璃箭頭）到 site/cursor/。改造型後手動執行：python3 scripts/cursor.py（需要 PIL）"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "site" / "cursor"
S = 1000                      # 畫布；縮成 46 px，箭尖在 (9, 9)
SHAPE = [(196, 190), (196, 800), (352, 668), (452, 890), (590, 828), (492, 612), (704, 604)]
BLOBS = [((430, 440), "#c0a2ff", 230), ((690, 590), "#45c6ff", 230), ((480, 650), "#a583ff", 150),
         ((530, 870), "#5fe0ff", 190), ((210, 720), "#ffc861", 250), ((220, 330), "#ff86d6", 240)]


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def solid(points, r, dx=0, dy=0):
    """圓角多邊形遮罩"""
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    pts = [(x + dx, y + dy) for x, y in points]
    d.polygon(pts, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: 255 if v > 127 else 0)
    return m.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(2))


def paint(k=1.0):
    im = Image.new("RGB", (S, S), "#c9a8ff")
    for (x, y), c, r in BLOBS:
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=235)
        im.paste(Image.new("RGB", (S, S), rgb(c)), (0, 0), m.filter(ImageFilter.GaussianBlur(r * .45)))
    return im.point(lambda v: int(v * k))


def arrow(spark):
    out = Image.new("RGBA", (S, S))
    face = solid(SHAPE, 24)
    side = face
    for t in range(6, 55, 6):
        side = ImageChops.lighter(side, ImageChops.offset(face, int(t * .35), t))
    # 深色細邊，白底上也看得清楚
    rim = side.filter(ImageFilter.MaxFilter(23)).filter(ImageFilter.GaussianBlur(2))
    shade = ImageChops.offset(rim, 14, 34).filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .34))
    out.paste(Image.new("RGBA", (S, S), "#1a0f5c"), (0, 0), shade)
    layer = Image.new("RGBA", (S, S), "#4a35b8"); layer.putalpha(rim); out.alpha_composite(layer)
    layer = paint(.88).convert("RGBA"); layer.putalpha(side); out.alpha_composite(layer)
    layer = paint().convert("RGBA"); layer.putalpha(face); out.alpha_composite(layer)
    # 內緣亮邊與左上反光
    inner = face.filter(ImageFilter.MinFilter(39))
    edge = ImageChops.subtract(face.filter(ImageFilter.MinFilter(9)), inner).filter(ImageFilter.GaussianBlur(5))
    layer = Image.new("RGBA", (S, S), "#ffffff"); layer.putalpha(edge.point(lambda v: int(v * .9))); out.alpha_composite(layer)
    g = Image.new("L", (S, S), 0)
    ImageDraw.Draw(g).polygon([(236, 270), (236, 430), (470, 520), (560, 548)], fill=150)
    g = ImageChops.multiply(g.filter(ImageFilter.GaussianBlur(26)), inner)
    layer = Image.new("RGBA", (S, S), "#ffffff"); layer.putalpha(g); out.alpha_composite(layer)
    if spark:                 # 可點擊：箭尖旁三道金色光芒
        for w, c in ((62, "#4a35b8"), (38, "#ffd65c")):
            d = ImageDraw.Draw(out)
            for a, b in (((120, 118), (52, 50)), ((214, 98), (228, 32)), ((98, 214), (32, 228))):
                d.line((a, b), fill=c, width=w)
                for x, y in (a, b):
                    d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=c)
    return out


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, spark in (("arrow", False), ("link", True)):
        big = arrow(spark)
        for px, tail in ((46, ""), (92, "@2x")):
            big.resize((px, px), Image.LANCZOS).save(OUT / f"{name}{tail}.png", optimize=True)
