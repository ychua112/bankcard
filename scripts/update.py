#!/usr/bin/env python3
"""從各銀行官網抓取信用卡優惠，寫入 site/data/。

用法：python3 scripts/update.py            更新全部銀行
     python3 scripts/update.py esun mega  只更新指定銀行
只使用 Python 標準函式庫。
"""
import hashlib
import http.cookiejar
import json
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banners  # noqa: E402
import rakuten  # noqa: E402
import rules  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "details.json"
TPE = timezone(timedelta(hours=8))
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
WORKERS = 4          # 每家銀行同時連線數，刻意保持低量
CACHE_DAYS = 14      # 活動內頁多久重抓一次
MIN_RATIO = 0.4      # 筆數驟降到上次的四成以下，視為抓取異常

BANKS = {
    "esun": ("玉山銀行", "https://www.esunbank.com/zh-tw/personal/credit-card/discount/shops/all"),
    "taishin": ("台新銀行", "https://mkpcard.taishinbank.com.tw/tscccms/promotion/offerList/A"),
    "fubon": ("台北富邦銀行", "https://cardpromote.taipeifubon.com.tw/promotion/Index"),
    "ubot": ("聯邦銀行", "https://card.ubot.com.tw/CardActivity"),
    "mega": ("兆豐銀行", "https://www.megabank.com.tw/personal/credit-card/event/overview"),
    "cathay": ("國泰世華銀行", "https://www.cathay-cube.com.tw/cathaybk/personal/event/overview"),
    "hncb": ("華南銀行", "https://www.hncb.com.tw/wps/portal/HNCB/card/event/channel/dining"),
    "tcb": ("合作金庫銀行", "https://www.tcb-bank.com.tw/personal-banking/credit-card/discount/event"),
    "yuanta": ("元大銀行", "https://www.yuantabank.com.tw/bank/event/creditCardAcivity/list.do"),
    "kgi": ("凱基銀行", "https://www.kgibank.com.tw/zh-tw/personal/promotion/card-campaign?category=All"),
    "tbb": ("臺灣企銀", "https://www.tbb.com.tw/zh-tw/personal/cards/offers/overview"),
    "land": ("土地銀行", "https://www.landbank.com.tw/Category/Bulletins/信用卡最新消息"),
    "dbs": ("星展銀行", "https://www.dbs.com.tw/personal-zh/cards/cards-offers/default.page"),
    "hsbc": ("滙豐銀行", "https://shop.hsbc.com.tw/preference/"),
    "chb": ("彰化銀行", "https://www.bankchb.com/frontend/mashup.jsp?funcId=116a6c4815"),
    "amex": ("美國運通", "https://www.americanexpress.com/zh-tw/benefits/campaigns/"),
    "sinopac": ("永豐銀行", "https://bank.sinopac.com/sinopacBT/personal/credit-card/discount/list.html"),
}

# 官網無法自動收錄的機構：代號、名稱、官網、原因。優惠由 data/extra_offers.json 人工整理，
# 沒有有效優惠的機構會列在網站頁尾。
REFUSED, NOLIST = "官網不開放程式讀取", "官網沒有可讀取的活動清單"
EXTRA = ROOT / "data" / "extra_offers.json"
MANUAL = {
    "ctbc": ("中國信託銀行", "https://www.ctbcbank.com/", REFUSED),
    "first": ("第一銀行", "https://card.firstbank.com.tw/", REFUSED),
    "bot": ("臺灣銀行", "https://www.bot.com.tw/", REFUSED),
    "skbank": ("新光銀行", "https://www.skbank.com.tw/CC-Activity", REFUSED),
    "sunny": ("陽信銀行", "https://www.sunnybank.com.tw/", REFUSED),
    "tcbb": ("台中銀行", "https://www.tcbbank.com.tw/", REFUSED),
    "rakuten": ("台灣樂天信用卡", "https://card.rakuten.com.tw/", REFUSED),
    "sc": ("渣打銀行", "https://www.sc.com/tw/promotions/credit-cards/", NOLIST),
    "feib": ("遠東商銀", "https://www.feib.com.tw/", NOLIST),
    "scsb": ("上海商銀", "https://www.scsb.com.tw/", NOLIST),
    "bok": ("高雄銀行", "https://www.bok.com.tw/card-preferential", NOLIST),
    "cota": ("三信商銀", "https://www.cotabank.com.tw/card/", NOLIST),
    "entie": ("安泰銀行", "https://www.entiebank.com.tw/", NOLIST),
    "hwatai": ("華泰銀行", "https://www.hwataibank.com.tw/personal/card01-01-01/", NOLIST),
}


class Client:
    def __init__(self):
        self.reached, self.misses = False, 0
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()))

    def get(self, url, data=None, headers=None, tries=2, json_body=None, binary=False):
        if json_body is not None:
            data = json.dumps(json_body).encode()
            headers = {**(headers or {}), "Content-Type": "application/json; charset=utf-8"}
        elif data is not None:
            data = urllib.parse.urlencode(data).encode()
        url = urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")
        for i in range(tries):
            if not self.reached and self.misses >= 4:
                raise ConnectionError("官網連不上")
            try:
                req = urllib.request.Request(url, data, {"User-Agent": UA, **(headers or {})})
                with self.op.open(req, timeout=20) as r:
                    raw = r.read(12_000_000 if binary else 4_000_000)
                    self.reached = True
                    if binary:
                        return raw
                    cs = r.headers.get_content_charset()
                if not cs:
                    m = re.search(rb'charset=["\']?([\w-]+)', raw[:2000])
                    cs = m.group(1).decode() if m else "utf-8"
                try:
                    return raw.decode(cs, "replace")
                except LookupError:
                    return raw.decode("utf-8", "replace")
            except Exception:
                self.misses += 1        # 從頭到尾都連不上的官網，試四次就放棄
                if i == tries - 1:
                    raise
                time.sleep(1.5)


def pmap(fn, items):
    with ThreadPoolExecutor(WORKERS) as ex:
        return list(ex.map(fn, items))


def item(title, summary, url, cats=(), start=None, end=None, register=None, card_text="", detail=None):
    """detail：清單頁已附完整活動說明時直接帶入，不必再抓內頁。"""
    return dict(detail=detail, title=rules.clean(title), summary=rules.clean(summary), url=url, cats=set(cats),
                start=start, end=end, register=register, card_text=card_text)


def merge(rows):
    """同一活動可能出現在多個分類，以網址合併。"""
    out = {}
    for r in rows:
        if r["url"] in out:
            out[r["url"]]["cats"] |= r["cats"]
        else:
            out[r["url"]] = r
    return list(out.values())


# ---------- 各銀行 ----------
def esun(c):
    base = "https://www.esunbank.com"
    page = c.get(base + "/zh-tw/personal/credit-card/discount/shops/all")
    ids = dict(re.findall(r'<option value="([\w]+)" data-val="(\{[^"]+\})"', page))
    root = re.search(r'itemID:\s*"(\{[^"]+\})"', page).group(1)
    cmap = {"deptstore": ["shopping"], "onlineshop": ["online"], "travel": ["travel"],
            "3c": ["shopping"], "daily": ["beauty"], "lifestyle": ["grocery"], "food": ["food"],
            "transport": ["transport"], "literature": ["fun"], "others": []}

    def one(job):
        key, no = job
        return c.get(base + "/api/client/CreditCardDiscount/DiscountSearchResult?sc_lang=zh-TW", {
            "itemID": root, "rootUrl": "/zh-tw/personal/credit-card/discount/shopInfo",
            "currentPage": no, "category": ids[key], "keywords": ""})

    def parse(key, src):
        for m in re.finditer(r'(?s)paginationList">(.*?)</a>', src):
            b = m.group(1)
            href = re.search(r'href="([^"]+)"', b)
            t = re.search(r'(?s)discount--title[^>]*>(.*?)</p>', b)
            w = re.search(r'(?s)discount--word[^>]*>(.*?)</p>', b)
            if href and t:
                url = urllib.parse.urljoin(base, href.group(1).replace("&amp;", "&").strip())
                yield item(t.group(1), w.group(1) if w else "", url, cmap[key])

    rows, more = [], []
    keys = [k for k in cmap if k in ids]
    for key, src in zip(keys, pmap(one, [(k, 1) for k in keys])):
        first = list(parse(key, src))
        rows += first
        m = re.search(r'totalCount.*?<span[^>]*>\s*(\d+)', src, re.S)
        if m and first:
            pages = -(-int(m.group(1)) // len(first))
            more += [(key, n) for n in range(2, min(pages, 40) + 1)]
    for (key, _), src in zip(more, pmap(one, more)):
        rows += parse(key, src)
    return merge(rows)


def taishin(c):
    base = "https://mkpcard.taishinbank.com.tw"
    cmap = {"A": ["travel"], "B": ["food"], "C": ["transport"], "D": ["shopping"], "E": ["online"],
            "F": ["grocery"], "G": ["fun"], "H": ["bills"], "I": []}

    def day(s):
        dt = datetime.fromisoformat(re.sub(r"\.\d+", "", s))
        return dt.astimezone(TPE).date()

    def one(key):
        c2 = Client()  # 各分類使用自己的連線階段
        src = c2.get(f"{base}/tscccms/promotion/offerList/{key}")
        rows = []
        for m in re.finditer(r'(?s)<a class="card-holder" href="(/tscccms/promotion/detail/WM_\w+)" title="([^"]*)">(.*?)</a>', src):
            body = m.group(3)
            brief = re.search(r"活動介紹：([^<]*)", body)
            per = re.search(r"活動期間：([^<]*)", body)
            kind = re.search(r"適用卡別：(?:<span>)?([^<]*)", body)
            r = rules.parse_ranges(per.group(1)) if per else []
            s, e = r[0] if r else (None, None)
            rows.append(item(m.group(2), brief.group(1) if brief else "", base + m.group(1), cmap[key],
                             s, e, "須登錄" in body, kind.group(1) if kind else ""))
        tok = re.search(r'name="_csrf" content="([^"]+)"', src).group(1)
        total = int(re.search(r'id="totalPage"[^>]*value="(\d+)"', src).group(1))
        for n in range(2, min(total, 40) + 1):
            js = json.loads(c2.get(f"{base}/tscccms/promotion/getMorePromotionList/", {
                "categoryId": key, "queryStoreType": "null", "queryRegionId": "null", "queryKeyWord": "",
                "queryOrderAscDesc": "Desc", "queryPage": n}, {"X-CSRF-TOKEN": tok}))
            for p in js:
                rows.append(item(p["promotionName"], p.get("promotionBrief"),
                                 f"{base}/tscccms/promotion/detail/{p['promotionId']}", cmap[key],
                                 day(p["promotionStartDate"]), day(p["promotionEndDate"]),
                                 p.get("regRequired") == "Y", p.get("customerProperty") or ""))
        return rows

    return merge(r for rows in pmap(one, cmap) for r in rows)


def fubon(c):
    # 第 2 頁起網站拒絕程式讀取，因此只收每個分類第一頁（最新）的活動
    base = "https://cardpromote.taipeifubon.com.tw/promotion/"
    cmap = {"A": ["food"], "B": ["fun"], "C": ["travel"], "D": ["shopping"], "E": ["online"], "F": ["grocery"]}

    def one(key):
        src = c.get(f"{base}Type?category={key}")
        rows = []
        for m in re.finditer(r'(?s)<a href="(Detail\?sn=\w+)".*?discount-name">(.*?)</h3>.*?'
                             r'discount-date">(.*?)</div>.*?discount-text">(.*?)</h5>', src):
            r = rules.parse_ranges(rules.clean(m.group(3)))
            s, e = r[0] if r else (None, None)
            rows.append(item(m.group(2), m.group(4), base + m.group(1), cmap[key], s, e))
        return rows

    return merge(r for rows in pmap(one, cmap) for r in rows)


def ubot(c):
    js = json.loads(c.get("https://card.ubot.com.tw/eCardServiceAPI/api/Rewards"))
    cmap = {"百貨零售": ["shopping"], "旅遊優惠": ["travel"], "交通汽修": ["transport"],
            "網購數位": ["online"], "生活繳費": ["bills"]}
    rows = []
    for p in js["info"]:
        if not p.get("url"):
            continue
        rows.append(item(p["title"], p.get("desc"),
                         urllib.parse.urljoin("https://card.ubot.com.tw/", p["url"].strip()),
                         cmap.get(p.get("catalog"), []),
                         date.fromisoformat(p["sdt"][:10]) if p.get("sdt") else None,
                         date.fromisoformat(p["edt"][:10]) if p.get("edt") else None))
    return merge(rows)


def mega(c):
    base = "https://www.megabank.com.tw"
    page = c.get(base + "/personal/credit-card/event/overview")
    m = re.search(r'itemID:\s*"(\{[^"]+\})",\s*settingID:\s*"(\{[^"]+\})"', page)
    js = json.loads(c.get(base + "/api/client/DiscountOverview/GetDiscount?sc_lang=zh-TW&sc_site=bank-zh-tw&dic_lang=zh-TW",
                          {"itemID": m.group(1), "settingID": m.group(2)}))
    cmap = {"Food": "food", "Hotel": "stay", "Travel": "travel", "Transportation": "transport",
            "Shopping": "online", "Hypermarket": "shopping", "Art": "fun", "Health": "beauty",
            "Premium": "bills", "TaiwanPay": "pay", "MobilePay": "pay", "3C": "shopping"}
    rows = []
    for p in js:
        if "disabled" in (p.get("Removal") or ""):   # 官網已標示結束
            continue
        href = re.search(r'href="([^"]+)"', p.get("DetailPageLinkHtml") or "")
        if not href:
            continue
        r = rules.parse_ranges(p.get("Description"))
        s, e = r[0] if r else (None, None)
        rows.append(item(p["Title"], "", urllib.parse.urljoin(base, href.group(1).replace("&amp;", "&")),
                         [cmap[k] for k in p["KeyValues"].get("discount", []) if k in cmap],
                         s, e, "需登錄" in p.get("Tags", [])))
    return merge(rows)


def sinopac(c):
    url = BANKS["sinopac"][1]
    src = c.get(url)
    rows = []
    for m in re.finditer(r'(?s)<h2><a href="(\./\d+\.html)">(.*?)</a></h2>.*?<p>(.*?)</p>', src):
        rows.append(item(m.group(2), m.group(3), urllib.parse.urljoin(url, m.group(1))))
    return merge(rows)


def cathay(c):
    base = "https://www.cathay-cube.com.tw/cathaybk/personal/event/overview/credit-card"
    js = json.loads(c.get(base + ".model.list.json"))
    cmap = {"shopping": "shopping", "travel": "travel", "online-shopping": "online", "dining": "food",
            "transportation": "transport", "entertainment": "fun", "life": "fun", "payment": "bills"}

    def day(v):
        return datetime.fromisoformat(re.sub(r"\.\d+", "", v)).astimezone(TPE).date() if v else None

    rows = []
    for x in js["campaigns"]:
        p, path = x["campaignProps"], x["campaignPath"]
        url = "https://www.cathay-cube.com.tw" + re.sub(r"^/content/cub-aem-cs/zh-tw", "", path).replace(".html", "")
        tags = [t.rsplit("/", 1)[-1] for t in p.get("campaignFilter") or []]
        body = rules.to_text(p.get("campaignContent") or "")
        rows.append(item(p.get("jcr:title"), body, url, [cmap[t] for t in tags if t in cmap],
                         day(p.get("startDate")), day(p.get("endDate")), detail=body))
    return merge(rows)


def blocks(src, start):
    """以 start 樣式切成一段一段，方便逐筆解析。"""
    pos = [m.start() for m in re.finditer(start, src)] + [len(src)]
    return [src[a:b] for a, b in zip(pos, pos[1:])]


def first(rx, s):
    m = re.search(rx, s, re.S)
    return m.group(1) if m else ""


def simple(bank, base, start, title, date_rx, link):
    """清單頁直接列出標題、日期、連結的銀行共用。"""
    def run(c):
        rows = []
        for b in blocks(c.get(BANKS[bank][1]), start):
            href, t = first(link, b), first(title, b)
            if not href or not t:
                continue
            r = rules.parse_ranges(re.sub(r"(\d)-\s+(\d)", r"\1~\2", rules.clean(first(date_rx, b))))
            s, e = r[0] if r else (None, None)
            rows.append(item(t, "", urllib.parse.urljoin(base, href.replace("&amp;", "&").strip()), (), s, e))
        return merge(rows)
    return run


yuanta = simple("yuanta", "https://www.yuantabank.com.tw", r'<a class="promo-card ',
                r'promo-card__title">(.*?)</span>', r'promo-card__date">(.*?)</span>', r'href="([^"]+)"')
tbb = simple("tbb", "https://www.tbb.com.tw", r'c-activityCard__main',
             r'c-activityCard__title">(.*?)</div>', r'c-activityCard__date">(.*?)</div>', r'href="([^"]+)"')


def land(c):
    rows = []
    for href, t in re.findall(r'<a href="(/Bulletin/Detail/[\w-]+\?code=C100)" title="([^"]+)"', c.get(BANKS["land"][1])):
        if t.startswith("了解更多") or not re.search(r"優惠|回饋|活動|禮|折|抽", t):
            continue
        r = rules.parse_ranges(t)
        s, e = r[0] if r else (None, None)
        rows.append(item(t, "", "https://www.landbank.com.tw" + href, (), s, e))
    return merge(rows)


def kgi(c):
    rows = []
    for b in blocks(c.get(BANKS["kgi"][1]), r'<div class="fs-h3 fs-lg-h3 color-primary-blue">'):
        href = first(r'<a class="btn-text[^"]*" href="([^"]+)"', b)
        info = rules.to_text(first(r'kgibStatic011__item-title"[^>]*>(.*?)</div>', b))
        if not href:
            continue
        r = rules.parse_ranges(info)
        s, e = r[0] if r else (None, None)
        brief = "，".join(x for x in info.splitlines() if not re.search("活動期間|需登錄", x))
        rows.append(item(first(r'blue">(.*?)</div>', b), brief,
                         urllib.parse.urljoin("https://www.kgibank.com.tw", href.replace("&amp;", "&")), (), s, e,
                         True if "需登錄" in info else None))
    return merge(rows)


def tcb(c):
    base = "https://www.tcb-bank.com.tw"
    page = c.get(BANKS["tcb"][1])
    sid = first(r'Filter/GetProducts.*?itemID:\s*"(\w+)"', page)
    raw = c.get(base + "/api/client/Filter/GetProducts", json_body={"itemID": sid})
    rows = []
    for p in json.loads(raw)["Products"]:
        if p.get("PageLink"):
            d = [date.fromisoformat(p[k]) if p.get(k) else None for k in ("DateStart", "DateEnd")]
            rows.append(item(p["MainTitle"], p.get("PageDescription"), urllib.parse.urljoin(base, p["PageLink"]), (), *d))
    return merge(rows)


def dbs(c):
    src = c.get(BANKS["dbs"][1])
    rows = []
    for t, sub, href in re.findall(r'"DBS_Title":("(?:[^"\\]|\\.)*"),"DBS_SubTitle":("(?:[^"\\]|\\.)*"),"DBS_FriendlyURL":("(?:[^"\\]|\\.)*")', src):
        t, sub, href = json.loads(t), json.loads(sub), json.loads(href)
        if "/cards/offers/" in href:
            rows.append(item(t, sub, urllib.parse.urljoin("https://www.dbs.com.tw", href)))
    return merge(rows)


def hsbc(c):
    pages = [("https://shop.hsbc.com.tw/preference/", ["food"]), ("https://shop.hsbc.com.tw/travel/", ["travel"]),
             ("https://shop.hsbc.com.tw/smartbuy/", ["shopping"])]
    rows = []
    for (url, cats), src in zip(pages, pmap(lambda p: c.get(p[0]), pages)):
        for b in blocks(src, r'<a class="openPopup"'):
            href, t = first(r'href="([^"]+)"', b), first(r"items-title'>(.*?)</div>", b)
            if href and t:
                rows.append(item(t, first(r"items-content'>(.*?)</div>", b),
                                 urllib.parse.urljoin(url, href.replace("&amp;", "&")), cats))
    return merge(rows)


def hncb(c):
    base = "https://www.hncb.com.tw/wps/portal/HNCB/card/event/channel/"
    pages = {"dining": ["food"], "travel": ["travel"], "department_store": ["shopping"], "movie": ["fun"],
             "online_shopping": ["online"], "refuel": ["transport"], "warehouse": ["grocery"]}
    srcs = pmap(lambda k: c.get(base + k), pages)
    if len(set(srcs)) < len(srcs):      # 官網偶爾對不存在的分類回傳同一頁
        srcs = [s if s not in srcs[:i] else "" for i, s in enumerate(srcs)]
    rows = []
    for (key, cats), src in zip(pages.items(), srcs):
        for b in blocks(src, r'<h2 id="id-[\w-]+-modal-label">'):
            text = rules.to_text(b[:60000])
            s, e = rules.period_from_detail(text)
            if not e and "敬請期待" in text:      # 官網尚未公布內容的空白活動
                continue
            brief = [x for x in first(r"活動內容\n(.*)", text).splitlines() if x != "以下為重要訊息"]
            brief = "".join(brief[:6]).replace("以下為重要訊息", "")
            rows.append(item(first(r'-modal-label">(.*?)</h2>', b), brief[:70] + ("…" if len(brief) > 70 else ""),
                             base + key + "#" + first(r'<h2 id="(id-[\w-]+-modal)-label"', b), cats, s, e, detail=text))
    return merge(rows)


def chb(c):
    base = "https://www.bankchb.com/frontend/"
    js = json.loads(c.get(base + "jsp/getBonusInfo.jsp", {}))
    since = (datetime.now(TPE).date() - timedelta(days=400)).strftime("%Y/%m/%d")
    rows = [item(x["title"], "", f"{base}bonusDetail.jsp?id={x['id']}") for x in js["data"]
            if x["date"] >= since and re.search(r"刷|卡|Pay|【", x["title"])
            and not re.search(r"存款|匯率|基金|貸|換匯|好匯|保險商品", x["title"])]
    return merge(rows)


def amex(c):
    base = "https://www.americanexpress.com"
    rows = []
    for b in blocks(c.get(BANKS["amex"][1]), r'<div class="offer parbase">'):
        r = rules.parse_ranges(rules.clean(first(r'offer-dates">(.*?)</div>', b)))
        href = first(r'<a class="btn[^"]*" href="([^"]+)"', b)
        if href:
            s, e = r[0] if r else (None, None)
            rows.append(item(first(r'offer-header[^>]*>(.*?)</div>', b), first(r'offer-desc">(.*?)</p>', b),
                             urllib.parse.urljoin(base, href), (), s, e))
    return merge(rows)


SOURCES = dict(chb=chb, amex=amex, cathay=cathay, hncb=hncb, tcb=tcb, yuanta=yuanta, kgi=kgi, tbb=tbb, land=land, dbs=dbs, hsbc=hsbc,
               esun=esun, taishin=taishin, fubon=fubon, ubot=ubot, mega=mega, sinopac=sinopac)


# ---------- 整理 ----------
def add_details(client, rows, cache, today):
    """讀活動內頁，補上期間、卡別層級與登錄資訊。內頁失敗不影響該筆活動。"""
    def digest(text):
        s, e = rules.period_from_detail(text)
        return {"on": today.isoformat(), "start": s and s.isoformat(), "end": e and e.isoformat(),
                "elig": rules.eligibility_text(text)[:1500],
                "register": bool(re.search(r"(?:須|需|完成|請)(?:先|於[^。\n]{0,15})?登錄|登錄成功", text))}

    def one(r):
        if r["detail"] is not None:
            return r["url"], digest(r["detail"]), True
        hit = cache.get(r["url"])
        if hit and (today - date.fromisoformat(hit["on"])).days < CACHE_DAYS:
            return r["url"], hit, True
        try:
            text = rules.to_text(client.get(r["url"], tries=1))
        except Exception:
            return r["url"], hit, False
        return r["url"], digest(text), True

    ok = 0
    for url, d, good in pmap(one, rows):
        ok += good
        if d:
            cache[url] = d
    return ok


def finish(bank, rows, cache, today):
    out = []
    for r in rows:
        d = cache.get(r["url"], {})
        start, end = r["start"], r["end"]
        if end is None and d.get("end"):
            start = date.fromisoformat(d["start"]) if d.get("start") else None
            end = date.fromisoformat(d["end"])
        r["title"] = re.sub(r"｜國泰世華信用卡優惠活動$|｜CUBE 信用卡優惠活動$", "", r["title"])
        if re.search(r"活動已結束|已截止", r["title"]):
            continue
        if (end and end < today) or not r["title"] or not r["url"].startswith("https://"):
            continue
        head = f'{r["title"]}\n{r["summary"]}\n{r["card_text"]}'
        levels, nets, debit = rules.card_info(head, "適用卡別\n" + d["elig"] if d.get("elig") else "")
        reg = r["register"] if r["register"] is not None else (d.get("register") or None)
        line = r["title"] + "\n" + r["summary"]
        rate, label, cap = rules.rate_info(line)
        out.append({
            "id": bank + "-" + hashlib.sha1(r["url"].encode()).hexdigest()[:10],
            "bank": bank, "title": r["title"], "summary": "" if r["summary"] == r["title"] else r["summary"],
            "url": r["url"], "cats": rules.classify(r["title"] + " " + r["summary"], r["cats"]),
            "levels": levels, "networks": nets, "debit": debit,
            "cards": rules.cards(bank, line, "適用卡別\n" + d["elig"] if d.get("elig") else ""),
            "pays": rules.pays(line), "rewards": rules.rewards(line), "rate": rate, "rateText": label, "cap": cap,
            "start": start and start.isoformat(), "end": end and end.isoformat(), "register": reg})
    return out


def update_bank(bank, prev, cache, today):
    old = [o for o in prev.get("offers", []) if o["bank"] == bank]
    old_live = [o for o in old if not o["end"] or o["end"] >= today.isoformat()]
    info = next((b for b in prev.get("banks", []) if b["id"] == bank), {})
    t = time.time()
    try:
        client = Client()
        rows = SOURCES[bank](client)
        if not rows or len(rows) < info.get("raw", 0) * MIN_RATIO:
            raise RuntimeError(f"只抓到 {len(rows)} 筆，上次為 {info.get('raw', 0)} 筆")
        ok = add_details(client, rows, cache, today)
        offers = finish(bank, rows, cache, today)
        # 保留首次收錄日，供「最新收錄」排序
        seen = {o["id"]: o.get("added") for o in old}
        for o in offers:
            o["added"] = seen.get(o["id"]) or today.isoformat()
        print(f"[ok]   {bank}: 官網 {len(rows)} 筆，有效 {len(offers)} 筆，內頁 {ok}/{len(rows)}，{time.time()-t:.0f}s", flush=True)
        return offers, {"ok": True, "raw": len(rows), "updated": today.isoformat()}
    except Exception as e:  # 單一銀行失敗時沿用舊資料，不影響其他銀行
        print(f"[fail] {bank}: {type(e).__name__}: {e}；沿用舊資料 {len(old_live)} 筆", flush=True)
        return old_live, {"ok": False, "raw": info.get("raw", 0), "updated": info.get("updated")}


def manual_offers(today, data=None):
    """人工整理的優惠：by 是非官網來源的名稱，取自銀行官網時為 None。過期的自動剔除。"""
    data = data or json.loads(EXTRA.read_text("utf-8"))
    out = []
    for r in data["offers"]:
        if r["end"] and r["end"] < today.isoformat():
            continue
        line = r["title"] + "\n" + r["summary"]
        levels, nets, debit = rules.card_info(r["title"] + "\n" + r.get("levels", ""))
        # 回饋率只看標題；摘要裡「加碼」的上限不等於整筆回饋的上限，不拿來試算
        rate, label, _ = rules.rate_info(r["title"])
        cap = r.get("cap") or (None if "加碼" in r["summary"] else rules.rate_info(line)[2])
        out.append({
            "id": r["bank"] + "-" + hashlib.sha1((r["url"] + r["title"]).encode()).hexdigest()[:10],
            "bank": r["bank"], "title": r["title"], "summary": r["summary"], "url": r["url"], "by": r["by"],
            "cats": [k for k, _ in rules.CATEGORIES if k in r["cats"]], "levels": levels, "networks": nets,
            "debit": r.get("debit", debit), "cards": rules.cards(r["bank"], r["title"]), "pays": rules.pays(line),
            "rewards": rules.rewards(line), "rate": rate, "rateText": label, "cap": cap,
            "start": r["start"], "end": r["end"], "register": r["register"], "added": data["checked"]})
    return out, data["checked"]


def faces():
    """各卡片與層級的發卡組織、卡面圖（人工整理在 data/card_faces.json，圖由 card_faces.py 下載）。"""
    data = json.loads((ROOT / "data" / "card_faces.json").read_text("utf-8"))["banks"]
    return {b: {k: {"nets": v["nets"], **({"of": v["of"]} if (DATA.parent / "cards" / "pick" / f"{b}-{k}.webp").exists() else {})}
                for k, v in rows.items()} for b, rows in data.items()}


def new_cards(today):
    """近一年上市的新卡（人工整理在 data/new_cards.json），卡名要在卡片清單裡。"""
    rows = json.loads((ROOT / "data" / "new_cards.json").read_text("utf-8"))["cards"]
    ids = {(b, n): k for b, cs in rules.CARDS.items() for k, n, _ in cs}
    old = f"{today.year - 1}-{today.month:02d}"
    return [{**r, "id": ids[r["bank"], r["card"]]} for r in rows if r["month"] > old and (r["bank"], r["card"]) in ids]


def rakuten_offers(prev, today, get=None):
    """樂天市場上陽信、安泰、第一、遠東的活動。抓不到或版面改變時，沿用上次未過期的資料。"""
    old = {o["id"]: o for o in prev.get("offers", []) if o.get("auto") == "rakuten"}
    try:
        found, bad = rakuten.parse((get or Client().get)(rakuten.URL), today)
        for x in bad:
            print(f"[skip] 樂天市場 {x}：看不懂門檻或期間，未收錄", flush=True)
        rows, _ = manual_offers(today, {"checked": today.isoformat(), "offers": [r for v in found.values() for r in v]})
        for o in rows:
            o["auto"] = "rakuten"
            o["added"] = old.get(o["id"], o)["added"]
        print(f"[ok]   樂天市場: {len(found)} 家，有效 {len(rows)} 筆", flush=True)
        return rows, {"ok": True, "updated": today.isoformat()}
    except Exception as e:
        rows = [o for o in old.values() if o["end"] >= today.isoformat()]
        print(f"[fail] 樂天市場: {type(e).__name__}: {e}；沿用舊資料 {len(rows)} 筆", flush=True)
        return rows, {"ok": False, "updated": (prev.get("rakuten") or {}).get("updated")}


def main():
    pick = sys.argv[1:] or list(BANKS)
    if set(pick) - set(BANKS):
        sys.exit("未知的銀行代號，可用：" + " ".join(BANKS))
    today = datetime.now(TPE).date()
    jf = DATA / "offers.json"
    prev = json.loads(jf.read_text("utf-8")) if jf.exists() else {}
    # 人工整理的優惠（有 by 欄）每次重新讀入，不當成官網舊資料沿用；沿用的活動補上新收錄的卡名
    if prev:
        prev["offers"] = [o for o in prev["offers"] if o["bank"] not in BANKS or "by" not in o]
        for o in prev["offers"]:
            o["cards"] += [c for c in rules.cards(o["bank"], o["title"] + "\n" + o["summary"]) if c not in o["cards"]]
    cache = json.loads(CACHE.read_text("utf-8")) if CACHE.exists() else {}

    with ThreadPoolExecutor(len(pick)) as ex:
        res = dict(zip(pick, ex.map(lambda b: update_bank(b, prev, cache, today), pick)))

    offers, banks = [], []
    for b, (name, home) in BANKS.items():
        if b in res:
            rows, st = res[b]
        else:
            rows = [o for o in prev.get("offers", []) if o["bank"] == b]
            st = {k: v for k, v in next((x for x in prev.get("banks", []) if x["id"] == b), {}).items()
                  if k in ("ok", "raw", "updated")}
        offers += rows
        banks.append({"id": b, "name": name, "home": home, "count": len(rows), **st})

    extra, checked = manual_offers(today)
    market, market_state = rakuten_offers(prev, today)
    extra += market
    offers += extra
    for o in offers:
        o.pop("img", None)
    banners.attach(offers, today, DATA.parent / "banners", Client, CACHE.parent / "no_image.json")
    unlisted = []
    for b, (name, home, why) in MANUAL.items():
        n = sum(o["bank"] == b for o in extra)
        if n:
            banks.append({"id": b, "name": name, "home": home, "count": n, "ok": True, "raw": n, "manual": any(o["bank"] == b and "auto" not in o for o in extra),
                          "updated": checked, "market": b in rakuten.BANKS})
        else:
            unlisted.append({"name": name, "home": home, "why": why})

    out = {
        "generated": datetime.now(TPE).isoformat(timespec="minutes"),
        "categories": [{"id": k, "name": n} for k, n in rules.CATEGORIES],
        "levels": [{"id": "all", "name": "不限卡別"}] + [{"id": k, "name": n} for k, n, _ in rules.LEVELS],
        "networks": [{"id": k, "name": n} for k, n, _ in rules.NETWORKS],
        "pays": [{"id": k, "name": n} for k, n, _ in rules.PAYS],
        "rewards": [{"id": k, "name": n} for k, n, _ in rules.REWARDS],
        "cards": {b: [{"id": k, "name": n, **({"stopped": True} if (b, k) in rules.STOPPED_CARDS else {})} for k, n, _ in rows] for b, rows in rules.CARDS.items()},
        "faces": faces(), "fresh": new_cards(today), "unlisted": unlisted, "rakuten": market_state,
        "banks": banks, "offers": offers}
    DATA.mkdir(parents=True, exist_ok=True)
    CACHE.parent.mkdir(exist_ok=True)
    text = json.dumps(out, ensure_ascii=False, indent=1)
    jf.write_text(text, "utf-8")
    # 供網頁直接載入（雙擊 index.html 也能開）
    (DATA / "offers.js").write_text("window.OFFER_DATA = " + text.replace("</", "<\\/") + ";\n", "utf-8")
    live = {o["url"] for o in offers}
    keep = {u: d for u, d in cache.items() if u in live or (today - date.fromisoformat(d["on"])).days < CACHE_DAYS}
    CACHE.write_text(json.dumps(keep, ensure_ascii=False, indent=0, sort_keys=True), "utf-8")
    print(f"共 {len(offers)} 筆有效優惠")
    if not any(st["ok"] for _, st in res.values()):
        sys.exit("所有銀行都抓取失敗")


if __name__ == "__main__":
    main()
