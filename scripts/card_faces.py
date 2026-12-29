#!/usr/bin/env python3
"""下載「我有哪張卡」頁用的卡面小圖：讀 data/card_faces.json，直式卡轉成橫式，存到 site/cards/pick/。
資料變動時手動執行；已有的圖不重抓，加 --all 全部重抓。需要 Pillow。"""
import io, json, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "cards" / "pick"
CDN = "https://cdn.boostus.cc/"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
SIZE = (168, 106)       # 顯示約 56x35，留三倍解析度


def face(raw, trim=""):
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    if trim == "sc":        # 渣打的卡片放在漸層底正中央，位置固定
        return im.crop([round(im.width * x) for x in (.084, .24, .916, .761)]).resize(SIZE, Image.LANCZOS)
    if im.getpixel((2, 2))[3] == 255 and (trim or im.width > 1200):       # 有背景的圖只留卡片；背景可能是上下漸層，逐列和最左邊比
        rgb = im.convert("RGB")
        back = rgb.crop((0, 0, 1, im.height)).resize(im.size)
        diff = ImageChops.difference(rgb, back).convert("L")
        im = im.crop(diff.point(lambda a: 255 if a > 24 else 0).getbbox())
    box = im.getchannel("A").point(lambda a: 255 if a > (150 if trim else 20) else 0).getbbox()
    if box:
        im = im.crop(box)
    if trim and im.width > im.height > im.width / 1.55:      # 卡片下方的倒影
        im = im.crop((0, 0, im.width, round(im.width / 1.586)))
    if im.height > im.width:        # 直式卡晶片在上方，逆時針轉後落在左側，和橫式卡一致
        im = im.rotate(90, expand=True)
    return im.resize(SIZE, Image.LANCZOS)


def one(row):
    name, src = row
    dst = OUT / (name + ".webp")
    if dst.exists() and "--all" not in sys.argv:
        return None
    try:
        if src.startswith("@"):
            path, _, trim = src[1:].partition("#")
            face((ROOT / "site" / path).read_bytes(), trim).save(dst, "WEBP", quality=82)
            return "[ok]   " + name
        src, _, trim = src.partition("#")
        url = urllib.parse.quote(src if src.startswith("https://") else CDN + src, safe=":/?&=%+")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
            face(r.read(8_000_000), trim).save(dst, "WEBP", quality=82)
        return "[ok]   " + name
    except Exception as e:
        return f"[skip] {name}：{e}"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "data" / "card_faces.json").read_text("utf-8"))
    rows = [(f"{b}-{k}", v["src"]) for b, cs in data["banks"].items() for k, v in cs.items() if v.get("src")]
    keep = {n for n, _ in rows}
    for f in OUT.glob("*.webp"):
        if f.stem not in keep:
            f.unlink()
    with ThreadPoolExecutor(8) as ex:
        for line in filter(None, ex.map(one, rows)):
            print(line)
