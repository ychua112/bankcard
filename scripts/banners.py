"""優惠的活動照片：取自該活動官網頁面上的專屬圖片，縮小後存到 site/banners/，供縮圖、活動視窗與「一週內截止」使用。

只收認得出是「這檔活動」的圖；官網拒絕讀取、只有共用圖或圖太小的，不使用，網頁會改顯示圖示。
"""
import hashlib
import html
import io
import json
import re
import urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

try:
    from PIL import Image
except ImportError:         # 沒有影像套件時整段略過，不影響優惠資料
    Image = None

WIDTH, RETRY, SHARED = 640, 7, 8     # 縮圖寬度；沒有專屬圖的活動隔幾天再試；同一張圖被幾檔活動共用就算通用圖
_OG = r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"'
RULES = {
    "taishin": r'<img src="([^"]+_banner_image\.\w+)"', "ubot": _OG, "cathay": _OG, "fubon": _OG,
    "mega": r'<img src="([^"]+)"[^>]*class="c-unitHeader__img"', "esun": r'<img src="([^"]+/Discount/shops/[^"]+)"',
    "tcb": r'<img src="([^"]+/credit-card/discount/[^"]+)"', "kgi": r'<img src="([^"]+/(?:promotion/card-campaign|campaign-shop-list-promo)/[^"]+)"',
    "amex": r'data-src="([^"]+/benefits/campaigns/[^"]+)"',
    "hsbc": r'property="og:image" content="([^"]+/shopimages/[^"]+)"', "chb": _OG, "land": _OG,
    "tbb": r'<img src="([^"]+/personal/cards/offers/[^"]+)"', "sinopac": r'<img src="([^"]+/upload/sinopac/picture/[^"]+)" data-period',
"yuanta": r'<div class="pic">\s*<img src="([^"]+/bankwebIMG/img/[^"]+)"',
}


def find(bank, src, page):
    """從活動頁原始碼找出 banner 的完整網址，找不到回傳 None。"""
    m = re.search(RULES[bank], src)
    if not m:
        return None
    url = urllib.parse.urljoin(page, html.unescape(m.group(1)).strip())
    url = re.sub(r"^h+ttps:", "https:", url)      # 聯邦官網偶爾多打一個 h
    return url if url.startswith("https://") and not re.search(r"logo|default|share-image", url, re.I) else None


# 沒有官網圖時依內文選情境照片（site/photos/，由 topic_photos.py 下載）。先看標題，再看摘要，最後看通路
TOPICS = [(k, re.compile(rx, re.I)) for k, rx in [
    ("lounge", "貴賓室|機場(?:接|停車|禮遇)"), ("parking", "停車|嘟嘟房"), ("gas", "加油|中油|台亞|油站"), ("train", "高鐵|台鐵|北捷|捷運|鐵道|藍皮"),
    ("car", "租車|計程車|taxi|叫車|道路救援|格上|和運"), ("cinema", "影城|電影|劇團|劇場|舞臺劇|話劇|表演藝術"), ("show", "演唱會|音樂|樂團|售票|演出|球賽|球迷"),
    ("hotel", "酒店|飯店|住宿|訂房|旅店|民宿|agoda|expedia|booking"), ("buffet", "buffet|自助餐|饗食|百匯"), ("coffee", "咖啡|coffee|下午茶|甜點|蛋糕|麵包|星巴克|飲品|PAUL"),
    ("dining", "餐|美食|美饌|饗|火鍋|燒肉|foodpanda|uber ?eats|外送|料理|雞湯"), ("store", "全家|7-?eleven|超商|便利商店|超市|量販|全聯|家樂福|聯名卡 統一集團"),
    ("online", "網購|購物網|蝦皮|momo|pchome|酷澎|樂天市場|博客來|淘寶|商店街|線上購物|數位館|德誼|3C|家電|全國電子|燦坤"), ("beauty", "美妝|屈臣氏|康是美|嬌蘭|化妝|保養|SPA"),
    ("mall", "百貨|outlet|購物中心|商場|廣場|101|三創|夢時代|週年慶|lalaport|漢神|SOGO|三越"), ("pay", "行動支付|台灣Pay|apple pay|google pay|全支付|街口|line pay|悠遊付|感應"),
    ("bills", "保險|保費|繳稅|稅|繳費|帳單|分期|水電|學費|簡訊"), ("abroad", "海外|國外|日本|外幣|日圓|韓國|境外|唐吉訶德"), ("plane", "機票|航空|旅遊|旅行|團費|哩程|klook|kkday|積分|虎航")]]
BY_CAT = {"food": "dining", "delivery": "dining", "stay": "hotel", "travel": "plane", "transport": "car", "overseas": "abroad", "shopping": "mall", "online": "online",
          "grocery": "store", "beauty": "beauty", "fun": "show", "pay": "pay", "bills": "bills", "other": "card"}


def topic(o):
    for text in (o["title"], o["summary"] or ""):
        for k, rx in TOPICS:
            if rx.search(text):
                return k
    return BY_CAT.get((o["cats"] or ["other"])[0], "card")


def stock(offers, folder):
    for o in offers:
        if not o.get("img"):
            found = sorted(folder.glob(topic(o) + "-*.webp"))
            if found:
                o["img"] = {"src": "photos/" + found[int(hashlib.md5(o["id"].encode()).hexdigest(), 16) % len(found)].name, "w": 640, "h": 480, "plain": False, "stock": True}


def candidates(offers):
    """有官網活動頁可讀的優惠；網頁整理的（by）不抓。"""
    return [o for o in offers if o["bank"] in RULES and not o.get("by")]


def shrink(raw):
    im = Image.open(io.BytesIO(raw))
    w, h = im.size
    if w < 300 or h < 150 or not .9 <= w / h <= 4:
        raise ValueError(f"尺寸不合 {w}x{h}")
    im = im.convert("RGBA")
    flat = Image.new("RGB", im.size, "white")
    flat.paste(im, mask=im.getchannel("A"))
    flat.thumbnail((WIDTH, WIDTH), Image.LANCZOS)
    buf = io.BytesIO()
    flat.save(buf, "WEBP", quality=80)
    return buf.getvalue(), flat.size


def plain(path):
    """大半是白底的多半只是店家商標，不是活動 banner，排序時放後面。"""
    im = Image.open(path).convert("L").resize((80, 80))
    return sum(im.histogram()[245:]) > 80 * 80 * .55


def cathay_images(client):
    """國泰的清單資料直接附活動圖；新版活動頁靠程式載入，原始碼裡找不到圖。"""
    home = "https://www.cathay-cube.com.tw"
    try:
        rows = json.loads(client.get(home + "/cathaybk/personal/event/overview/credit-card.model.list.json", tries=1))["campaigns"]
    except Exception:
        return {}
    return {home + re.sub(r"^/content/cub-aem-cs/zh-tw", "", x["campaignPath"]).replace(".html", ""): home + x["campaignProps"]["campaignImage"]
            for x in rows if x["campaignProps"].get("campaignImage")}


def attach(offers, today, folder, make_client, memo=None):
    """替優惠加上 img（檔名與寬高）。抓過的直接沿用，確認沒有專屬圖的記在 memo，過幾天再試；下架活動的圖一併清掉。"""
    if Image is None:
        print("[skip] 活動照片：沒有 Pillow，未抓圖", flush=True)
        return
    folder.mkdir(exist_ok=True)
    none = json.loads(memo.read_text("utf-8")) if memo and memo.exists() else {}
    since = (today - timedelta(RETRY)).isoformat()
    none = {k: v for k, v in none.items() if v > since}
    clients = {b: make_client() for b in RULES}

    todo = candidates(offers)
    fresh = any(o["bank"] == "cathay" and not (folder / f'{o["id"]}.webp').exists() for o in todo)
    listed = cathay_images(clients["cathay"]) if fresh else {}

    def one(o):
        path = folder / f'{o["id"]}.webp'
        try:
            if not path.exists():
                if o["id"] in none:
                    return "無專屬圖"
                c = clients[o["bank"]]
                url = listed.get(o["url"]) or find(o["bank"], c.get(o["url"], tries=1), o["url"])
                if not url:
                    none[o["id"]] = today.isoformat()
                    return "無專屬圖"
                raw = c.get(url, tries=1, binary=True)
                try:
                    path.write_bytes(shrink(raw)[0])
                except ValueError:
                    none[o["id"]] = today.isoformat()
                    raise
            size = Image.open(path).size
            o["img"] = {"src": f"banners/{path.name}", "w": size[0], "h": size[1], "plain": plain(path)}
            return hashlib.md5(path.read_bytes()).hexdigest(), None
        except Exception as e:
            return f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(12) as ex:
        res = list(ex.map(one, todo))
    many = Counter(r[0] for r in res if isinstance(r, tuple))
    for o, r in zip(todo, res):
        if isinstance(r, tuple) and many[r[0]] >= SHARED:       # 好幾檔共用的是通用圖，看不出是哪檔活動
            o.pop("img")
    for bank in RULES:
        bad = [r for o, r in zip(todo, res) if o["bank"] == bank and isinstance(r, str)]
        if bad:
            print(f"[skip] 活動照片 {bank}: {len(bad)} 張未使用（{bad[0][:60]}）", flush=True)
    keep = {o["id"] for o in todo}
    for f in folder.glob("*.webp"):
        if f.stem not in keep:
            f.unlink()
    if memo:
        memo.write_text(json.dumps(none, indent=0), "utf-8")
    print(f"[ok]   活動照片: {sum('img' in o for o in offers)}/{len(offers)} 張", flush=True)
    stock(offers, folder.parent / "photos")
