#!/usr/bin/env python3
"""下載情境照片到 site/photos/：活動官網沒有專屬圖時，banners.py 依標題與摘要的關鍵字選用。
照片來自 Unsplash（可免費使用），清單與攝影者帳號記在這裡；換照片後手動執行一次。需要 Pillow。"""
import io, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "site" / "photos"
PHOTOS = {
    "store": ["1604719312566-8912e9227c6a franki", "1578916171728-46686eac8d58 nathaliarosa"],
    "lounge": ["1549897411-b06572cdf806 dannis", "1530521954074-e64f6810b32d jeshoots"],
    "train": ["1777026050794-a5e4ef7cd254 spensersembrat", "1514337224818-9787cf717f2a fikrirasyid"],
    "gas": ["1709719263439-364363375a3a mkumbwajr"],
    "parking": ["1772461355574-3fcd84c6016b holidayextras"],
    "cinema": ["1489599849927-2ee91cede3ba felixmooneeram", "1595769816263-9b910be24d5f geoffreymoffett"],
    "hotel": ["1618773928121-c32242e63f39 vojtechbruzek", "1611892440504-42a792e24d32 visualsofdana"],
    "plane": ["1558882423-bebedae70ea8 julianhochgesang", "1529947327457-8f5cb53bc1b6 nicolasjleclercq"],
    "dining": ["1600891964599-f61ba0e24092 covertnine", "1544148103-0773bf10d330 seitamaaphotography"],
    "buffet": ["1555244162-803834f70033 saile_ilyas", "1662982696492-057328dce48b enginakyurt"],
    "coffee": ["1467189386127-c4e5e31ee213 heftiba", "1634291090914-98d1a914c34e stoke1863"],
    "mall": ["1567958451986-2de427a4a0be alexfae", "1758448500717-2e4bcd79108b aalolens"],
    "online": ["1563013544-824ae1b704d3 rupixen", "1698128255721-f9a9ad2da830 juliolopez"],
    "bills": ["1554224154-26032ffc0d07 kellysikkema", "1626266061368-46a8f578ddd6 towfiqu999999"],
    "pay": ["1556740720-776b84291f8e squareinc", "1556740714-a8395b3bf30f blakewisz"],
    "abroad": ["1594359145132-1299d4373684 jmanalog", "1598176674335-d1ef7291f9d1 youn98"],
    "beauty": ["1522335789203-aabd1fc54bc9 element5digital", "1583209814683-c023dd293cc6 pmvch"],
    "card": ["1589758438368-0ad531db3366 averye457", "1613243555988-441166d4d6fd markuswinkler"],
    "show": ["1470229722913-7c0e2dbbafd3 yvettedewit", "1459749411175-04bf5292ceea nainoa"],
    "car": ["1551952237-954a0e68786c rraivisr", "1572401611152-cf63d874b019 awsmsky"],
}


def one(row):
    from PIL import Image
    name, pid = row
    dst = OUT / f"{name}.webp"
    if dst.exists() and "--all" not in sys.argv:
        return f"[ok]   {name}"
    try:
        url = f"https://images.unsplash.com/photo-{pid}?w=640&h=480&fit=crop&q=80&fm=jpg"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
            Image.open(io.BytesIO(r.read(5_000_000))).convert("RGB").save(dst, "WEBP", quality=78)
        return f"[ok]   {name}"
    except Exception as e:
        return f"[skip] {name}：{e}"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [(f"{k}-{i}", x.split()[0]) for k, v in PHOTOS.items() for i, x in enumerate(v)]
    with ThreadPoolExecutor(6) as ex:
        print("\n".join(x for x in ex.map(one, rows) if "--all" in sys.argv or not x.startswith("[ok]")) or "全部就緒")
