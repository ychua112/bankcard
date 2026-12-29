"""純文字判讀規則：日期、分類、卡別層級、國際組織。不連網，方便測試。"""
import html
import json
import re
from datetime import date
from pathlib import Path

# ---------- 日期 ----------
_D = r"(?:(\d{4}|1[1-3]\d)\s*[/.\-年]\s*)?(\d{1,2})\s*[/.\-月]\s*(\d{1,2})\s*日?"
_WEEK = r"(?:\s*[（(][^）)]{1,8}[）)])?"
_RANGE = re.compile(
    r"(?:(即日起)|" + _D + _WEEK + r")\s*(?:~|～|–|—|-|－|〜|至|到|起至)\s*" + _D
)


def _year(y):
    y = int(y)
    return y + 1911 if y < 1000 else y


def _mk(y, m, d):
    try:
        return date(y, int(m), int(d))
    except ValueError:
        return None


def parse_ranges(text):
    """回傳 [(開始或 None, 結束)]。支援西元、民國年，以及結束日省略年份。"""
    out = []
    for m in _RANGE.finditer(text or ""):
        now, y1, m1, d1, y2, m2, d2 = m.groups()
        if now:
            if not y2:
                continue
            start, end = None, _mk(_year(y2), m2, d2)
        else:
            if not y1:
                continue
            start = _mk(_year(y1), m1, d1)
            end = _mk(_year(y2) if y2 else _year(y1), m2, d2)
            if not start or (end and end < start):
                continue
        if end:
            out.append((start, end))
    return out


def period_from_detail(text):
    """只採用「活動期間」等標題後面的日期；有多檔期時取最早開始與最晚結束。"""
    found = []
    for m in re.finditer(r"(?:活動期間|優惠期間|活動時間|活動日期)", text):
        found += parse_ranges(text[m.end(): m.end() + 60])[:1]
    if not found:
        return None, None
    starts = [s for s, _ in found]
    return (None if None in starts else min(starts)), max(e for _, e in found)


# ---------- 分類 ----------
CATEGORIES = [
    ("food", "美食餐飲"), ("delivery", "外送"), ("stay", "住宿訂房"), ("travel", "旅遊機票"),
    ("overseas", "海外消費"), ("shopping", "百貨購物"), ("online", "網購數位"),
    ("grocery", "超市超商"), ("transport", "交通加油"), ("fun", "影音娛樂"),
    ("beauty", "健康美容"), ("pay", "行動支付"), ("bills", "繳費保險"),
    ("other", "其他優惠"),
]
_KEYWORDS = {
    "food": r"餐廳|餐飲|美食|美饌|料理|燒肉|火鍋|鍋物|牛排|壽司|拉麵|咖啡|下午茶|吃到飽|自助餐|居酒|串燒|饗|豆腐|甜點|蛋糕|烘焙|王品|星巴克|用餐",
    "delivery": r"外送|foodpanda|Uber ?Eats",
    "stay": r"住宿|訂房|住房|旅店|民宿|輕旅|Agoda|Booking\.com|Hotels\.com|Trip\.com|Expedia",
    "travel": r"旅遊|旅行|機票|航空|訂房|自由行|機場|貴賓室|免稅|Agoda|Booking\.com|Klook|KKday|Trip\.com|Expedia|上網卡|eSIM|Wi-?fi",
    "overseas": r"海外|國外|日本|韓國|泰國|歐洲|東京|大阪|沖繩|首爾|札幌",
    "shopping": r"百貨|OUTLET|購物中心|SOGO|新光三越|遠東|微風|免稅|週年慶|家具|家電|3C|燦坤",
    "online": r"網購|momo|PChome|蝦皮|Coupang|酷澎|電視購物|Yahoo|淘寶|訂閱|影音串流|Netflix",
    "grocery": r"全聯|家樂福|萬家福|愛買|大潤發|Costco|好市多|量販|超市|超商|7-ELEVEN|7-11|全家|萊爾富|美廉社",
    "transport": r"加油|停車|高鐵|台鐵|捷運|租車|Uber(?! ?Eats)|計程車|eTag|充電|機車|大眾運輸|Gogoro|機場接送",
    "fun": r"電影|影城|威秀|演唱會|售票|購票|樂團|劇|展覽|音樂|樂園|KTV|高爾夫|棒球|球場",
    "beauty": r"藥妝|屈臣氏|康是美|寶雅|SPA|美容|健檢|健身|醫美|診所",
    "pay": r"Apple Pay|Google Pay|Samsung Pay|LINE ?Pay|街口|台灣Pay|全支付|全盈|iPASS MONEY|OPEN ?錢包|行動支付|悠遊付|錢包",
    "bills": r"保費|保險|稅|學費|繳費|代繳|電信費|水電|規費",
}
_KEYWORDS = {k: re.compile(v, re.I) for k, v in _KEYWORDS.items()}
_HOTEL = re.compile(r"飯店|酒店|會館|溫泉|Hotel", re.I)
_MEAL = re.compile(r"餐|美饌|饗|buffet|料理|下午茶", re.I)


def classify(text, bank_cats=()):
    """銀行自己的分類優先，再用標題與摘要的關鍵字補充。"""
    cats = set(bank_cats) - {"other"}
    for key, rx in _KEYWORDS.items():
        if rx.search(text):
            cats.add(key)
    # 「酒店／飯店」可能是餐飲優惠；只有在不是單純餐飲時才算住宿
    if _HOTEL.search(text) and not (_MEAL.search(text) or "food" in cats):
        cats.add("stay")
    order = [k for k, _ in CATEGORIES]
    return sorted(cats, key=order.index) or ["other"]


# ---------- 卡別 ----------
LEVELS = [
    ("infinite", "無限卡", r"無限卡"),
    ("world-elite", "世界之極卡", r"世界之極"),
    ("world", "世界卡", r"世界卡"),
    ("jcb-precious", "極緻／晶緻卡", r"極緻卡|晶緻卡|(?:極緻|晶緻)"),
    ("signature", "御璽卡", r"御璽"),
    ("titanium", "鈦金卡", r"鈦金"),
    ("platinum", "白金卡", r"白金卡"),
    ("business", "商務卡", r"商務卡|商務(?:御璽|鈦金|世界)|商旅卡"),
    ("classic", "金卡／普卡", r"(?<![白鈦現])金卡|普卡|普金卡"),
]
_DEBIT = re.compile(r"簽帳金融卡|Debit", re.I)
NETWORKS = [
    ("visa", "Visa", r"visa"),
    ("mastercard", "Mastercard", r"master ?card|萬事達|Ｍastercard"),
    ("jcb", "JCB", r"JCB"),
    ("unionpay", "銀聯", r"銀聯"),
    ("amex", "美國運通", r"美國運通|American Express"),
]
_LEVELS = [(k, re.compile(p, re.I)) for k, _, p in LEVELS]
_NETS = [(k, re.compile(p, re.I)) for k, _, p in NETWORKS]
_NEG = re.compile(r"不含|不適用|不包含|不包括|排除|除外|恕不|不得|無法|不列入|不計入")
_ELIG = re.compile(r"適用卡別|適用卡片|適用卡種|適用對象|活動對象|活動卡別|參加對象|優惠對象")
_STOP = re.compile(
    r"活動內容|優惠內容|活動辦法|注意事項|活動期間|活動名稱|活動說明|回饋方式|回饋內容|登錄方式|"
    r"優惠方式|優惠說明|活動地點|適用餐廳|適用通路|適用門市|\n\s*(?:\d+\.|[二三四五六]、)")
_ALL = re.compile(r"不限卡別|全卡別|全卡友|全體卡友|所有信用卡|全系列信用卡|所有卡友")


def _positive(text):
    """去掉含「不含／不適用」等否定語的子句，避免把排除的卡別當成適用。"""
    text = re.sub(r"[（(][^（()）]*?(?:不含|不適用|不包含|不包括|排除|除外)[^（()）]*[）)]", "", text)
    return "\n".join(c for c in re.split(r"[。；;，,\n※]", text) if not _NEG.search(c))


def eligibility_text(detail):
    """只取「適用卡別／活動對象」這類標題後的一小段。"""
    parts = []
    for m in list(_ELIG.finditer(detail))[:8]:
        chunk = detail[m.end(): m.end() + 260]
        stop = _STOP.search(chunk)
        parts.append(chunk[: stop.start()] if stop else chunk[:160])
    return "\n".join(parts)


def card_info(headline, detail=""):
    text = _positive(headline) + "\n" + _positive(eligibility_text(detail))
    levels = [k for k, rx in _LEVELS if rx.search(text)]
    nets = [k for k, rx in _NETS if rx.search(text)]
    if not levels and _ALL.search(text):
        levels.append("all")
    # 簽帳金融卡是卡片種類而非層級，另存一欄；ok＝信用卡與簽帳金融卡皆可
    debit = None
    if _DEBIT.search(text):
        debit = "ok" if re.search(r"信用卡", text) else "only"
    return levels, nets, debit


# ---------- 支付方式、回饋類型、具名卡片 ----------
PAYS = [
    ("applepay", "Apple Pay", r"Apple ?Pay"), ("googlepay", "Google Pay", r"Google ?Pay"),
    ("samsungpay", "Samsung Pay", r"Samsung ?(?:Pay|Wallet)"), ("linepay", "LINE Pay", r"LINE ?Pay"),
    ("jkopay", "街口支付", r"街口"), ("taiwanpay", "台灣Pay", r"[台臺]灣 ?Pay"),
    ("pxpay", "全支付", r"全支付"), ("pluspay", "全盈+PAY", r"全盈"),
    ("ipass", "iPASS MONEY", r"iPASS ?MONEY|一卡通MONEY"), ("openwallet", "OPEN錢包", r"OPEN ?錢包"),
    ("easywallet", "悠遊付", r"悠遊付"),
]
REWARDS = [
    ("cash", "現金／刷卡金", r"現金回饋|刷卡金|現金"),
    ("points", "點數", r"[點点]數|紅利|e ?point|\d點|點回饋|P幣|福利點|LINE POINTS|小樹點|豐點", ),
    ("miles", "哩程", r"哩"),
    ("discount", "折扣", r"[\d.一二三四五六七八九]\s*折|折扣|現折|折抵|優惠價|降價|買一送一|減\d"),
    ("gift", "贈禮", r"贈|送好禮|滿額禮|首刷禮|招待|抽"),
    ("installment", "分期", r"分期|0利率"),
]
# 只列在官網活動裡具名出現的卡片；要增加卡片時在此加一行
CARDS = {
    "esun": [("unicard", "Unicard", r"Unicard"), ("ubear", "U Bear卡", r"U ?Bear"),
             ("pi", "Pi拍錢包卡", r"Pi ?拍錢包"), ("kumamon", "熊本熊卡", r"熊本熊"),
             ("family", "家樂福聯名卡", r"家樂福(?:聯名)?卡"), ("travelcard", "國民旅遊卡", r"國民旅遊卡")],
    "taishin": [("richart", "Richart卡", r"Richart ?(?:信用)?卡|Richart萬事達"),
                ("everrich", "昇恆昌聯名卡", r"昇恆昌(?:聯名|無限)卡"),
                ("skm", "新光三越聯名卡", r"新光三越.{0,4}(?:聯名)?卡"),
                ("cathaypacific", "國泰航空聯名卡", r"國泰航空.{0,4}卡"),
                ("benz", "Mercedes-Benz卡", r"Mercedes-Benz|賓士(?:信用)?卡"), ("street", "街口聯名卡", r"街口.{0,4}聯名卡"),
                ("rtmart", "大全聯信用卡", r"大全聯.{0,4}(?:信用|JCB|聯名)卡")],
    "fubon": [("j", "富邦J卡", r"J卡"), ("costco", "Costco聯名卡", r"Costco|好市多"),
              ("momo", "momo聯名卡", r"momo ?(?:聯名)?卡"), ("guardians", "悍將勇士聯名卡", r"悍將勇士|悍勇卡"),
              ("world", "尊御世界卡", r"尊御世界卡"), ("openpossible", "Open Possible聯名卡", r"Open ?Possible")],
    "ubot": [("laidian", "賴點卡", r"賴點卡"), ("jihe", "吉鶴卡", r"吉鶴卡"), ("green", "綠卡", r"聯邦綠卡|(?<!\w)綠卡"),
             ("npc", "全國加油聯名卡", r"全國加油.{0,3}(?:聯名)?卡")],
    "mega": [("megaone", "Mega One一卡通聯名卡", r"Mega ?One"), ("gogoro", "Gogoro聯名卡", r"Gogoro.{0,6}(?:聯名)?卡"),
             ("lions", "統一獅聯名卡", r"統一.{0,8}獅.{0,3}卡"), ("happy", "e秒Happy卡", r"e秒Happy"),
             ("dual", "雙幣卡", r"雙幣"), ("mayfull", "美福聯名卡", r"美福.{0,3}(?:聯名|無限|御璽)")],
    "sinopac": [("dawho", "大戶DAWHO卡", r"DAWHO|大戶"), ("sport", "SPORT卡", r"SPORT卡"),
                ("dual", "幣倍卡", r"幣倍"), ("daway", "DAWAY卡", r"DAWAY"),
                ("yongfu", "永富世界卡", r"永富"), ("yongchuan", "永傳世界卡", r"永傳")],
    "ctbc": [("linepay", "LINE Pay卡", r"LINE Pay卡"), ("uniopen", "uniopen聯名卡", r"uniopen"), ("allme", "ALL ME卡", r"ALL ME"),
             ("hotai", "和泰聯名卡", r"和泰聯名"), ("cpc", "中油聯名卡", r"中油聯名"), ("lalaport", "LaLaport聯名卡", r"LaLaport"),
             ("foodpanda", "foodpanda聯名卡", r"foodpanda聯名"), ("agoda", "Agoda聯名卡", r"Agoda聯名"),
             ("cool", "酷玩卡", r"酷玩卡"), ("life", "享想生活卡", r"享想")],
    "first": [("ileo", "iLEO卡", r"iLEO"), ("green", "綠活卡", r"綠活卡"), ("icash", "icash聯名卡", r"icash聯名"),
              ("taoyuan", "桃園認同卡", r"桃園認同"), ("eda", "義享天地卡", r"義享"), ("yilan", "宜蘭認同卡", r"宜蘭認同"),
              ("wonderful", "wonderful星璨卡", r"星璨")],
    "skbank": [("eda", "義大聯名卡", r"義大聯名")],
    "tcbb": [("mysense", "My Sense御璽卡", r"My ?Sense"), ("gas", "悠遊加油鈦金卡", r"悠遊加油")],
    "sc": [("cashback", "現金回饋御璽卡", r"現金回饋御璽")],
    "feib": [("happy", "快樂信用卡", r"快樂信用卡"), ("lohas", "樂行卡", r"樂行卡")],
    "scsb": [("minions", "小小兵回饋卡", r"小小兵回饋"), ("simple", "簡單卡", r"簡單卡"), ("teresa", "Teresa卡", r"Teresa")],
    "bok": [("going", "高雄going鈦金卡", r"going")],
    "rakuten": [("panda", "Panda J卡", r"Panda ?J ?卡"), ("tiger", "樂虎卡", r"樂虎卡"), ("lexiang", "樂翔卡", r"樂翔卡"),
                ("monkeys", "桃猿卡", r"桃猿卡"), ("rosegold", "玫瑰金卡", r"玫瑰金卡")],
    "cota": [("lohas", "樂活卡", r"樂活卡")],
}
# 其餘現行卡片（data/card_list.json，由 card_list.py 產生）；通稱如「世界卡」不比對活動文字
STOPPED_CARDS = set()
for _b, _v in json.loads((Path(__file__).resolve().parent.parent / "data" / "card_list.json").read_text("utf-8"))["banks"].items():
    CARDS.setdefault(_b, []).extend((c["id"], c["name"], c["match"] or r"(?!)") for c in _v["cards"])
    STOPPED_CARDS |= {(_b, c["id"]) for c in _v["cards"] if c.get("stopped")}
_c = lambda rows: [(k, re.compile(p, re.I)) for k, _, p in rows]
_PAYS, _REW = _c(PAYS), _c(REWARDS)
_CARDS = {b: _c(rows) for b, rows in CARDS.items()}


def pays(text):
    return [k for k, rx in _PAYS if rx.search(text)]


def rewards(text):
    return [k for k, rx in _REW if rx.search(text)]


def cards(bank, headline, detail=""):
    text = _positive(headline) + "\n" + _positive(eligibility_text(detail))
    return [k for k, rx in _CARDS.get(bank, []) if rx.search(text)]


_AMOUNT = r"(?:NT\$|\$)?\s*(\d[\d,]*)\s*(萬)?\s*(?:元|點)"


def rate_info(headline):
    """只讀標題與摘要「寫明」的百分比／折數與上限；讀不到就回傳 None，不推測。
    回傳 (等值百分比, 顯示文字, 上限)。"""
    text = headline.translate(str.maketrans("０１２３４５６７８９％", "0123456789%"))
    text = re.sub(r"([一二三四五六七八九])([一二三四五六七八九])?折",
                  lambda m: "".join(str("一二三四五六七八九".index(x) + 1) for x in m.group(1) + (m.group(2) or "")) + "折", text)
    pct = [float(m.group(1)) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*%", text)
           if not re.search(r"(?:利率|年利|優利|免稅)[^\d%]{0,6}$", text[:m.start()])
           and not re.match(r"\s*(?:的)?(?:免稅|退稅|消費稅)", text[m.end():])]
    pct = [x for x in pct if 0 < x <= 50]
    if pct:
        rate, label = max(pct), f"{max(pct):g}%"
    else:
        z = re.search(r"(?<![\d.])([1-9]\d?)\s*折", text)
        if not z:
            return None, None, None
        n = int(z.group(1))
        rate, label = 100 - (n if n >= 10 else n * 10), f"{n}折"
    # 上限必須緊接在百分比之後，否則常是另一個不相干的優惠金額
    cap = None
    m = re.search(r"%[^%折]{0,20}?(?:上限|最高(?:享|回饋|贈)+)\s*" + _AMOUNT, text)
    if m and "滿額" not in m.group(0) and len(pct) == 1:
        cap = int(m.group(1).replace(",", "")) * (10000 if m.group(2) else 1)
    return rate, label, cap


# ---------- HTML ----------
def to_text(src):
    src = re.sub(r"(?s)<!--.*?-->", " ", src)
    src = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", src)
    src = re.sub(r"(?i)<br\s*/?>|</(?:p|div|li|tr|td|th|h\d|dt|dd|section)>", "\n", src)
    src = html.unescape(re.sub(r"<[^>]+>", "", src))
    lines = (re.sub(r"[ \t\u3000\xa0]+", " ", x).strip() for x in src.splitlines())
    return "\n".join(x for x in lines if x)


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()
