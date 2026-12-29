#!/usr/bin/env python3
"""把各家卡片清單整理成 data/card_list.json，並補上 data/card_faces.json 的發卡組織與卡面。
卡名以銀行官網為準；官網讀不到清單的銀行，用 data/card_index.json（iCard.AI）中未停辦的卡。
手動執行，之後跑 card_faces.py 下載卡面、update.py 重組資料。

寫法：一行一張「顯示名稱=索引名稱+索引名稱」；省略等號表示同名。名稱後加 ! 表示停止新申辦。
rules.CARDS 已有的卡不要重複寫；AUTO 用 skip 排除。"""
import hashlib, json, re
from pathlib import Path

import rules

DATA = Path(__file__).resolve().parent.parent / "data"

OFFICIAL = {
"esun": """星宇航空聯名卡|易遊卡|世界卡|無限卡=牙醫師無限卡|數位e卡=數位e卡寵生活版|icash聯名卡|雙幣卡|數位保險卡|教師卡|Only卡|御璽卡|JCB晶緻悠遊卡|幸運PLUS鈦金卡
寶雅悠遊聯名卡|藥師御璽卡=藥師御璽卡|大江聯名卡|中友百貨悠遊聯名卡|宏匯廣場聯名卡|漢神巨蛋聯名卡|麗寶聯名卡|蘭城新月聯名卡|南山人壽悠遊聯名卡|NISSAN悠遊聯名卡|LUXGEN亮點聯名卡
山隆優油鈦金卡=山隆優油卡|台大醫院認同卡|清華認同卡|耐斯廣場NP聯名卡|賀寶芙悠遊聯名卡|啄木鳥悠遊聯名卡|愛心卡|醫師尊榮御璽卡|台灣黑熊認同卡|雙北市牙醫師公會會員卡|政府網路採購卡""",
"taishin": """全家Richart聯名卡|遠傳friDay聯名卡|Gogoro Rewards聯名卡|雙幣卡=歐元雙幣卡+美元雙幣卡+日圓雙幣卡|玫瑰卡|太陽卡|卓富無限卡|燦坤生活聯名卡|美麗華聯名卡|義大世界聯名卡""",
"fubon": """鑽保卡|富利生活卡|數位生活卡|財神卡=財神卡|世界卡|無限卡|鈦金卡|銀行卡|商務卡|台茂聯名卡|采盟聯名卡|福華聯名卡|Angel天使公益認同卡|法鼓山自在卡
台北市政府認同卡|廣三SOGO聯名卡|麗嬰房聯名卡|DHC聯名卡|LINE FRIENDS卡|a miles航空卡|台灣大哥大悠遊聯名卡|政府採購卡""",
"cathay": """CUBE卡|蝦皮購物聯名卡|長榮航空聯名卡=長榮航空聯名卡+長榮航空聯名卡-極致卡|亞洲萬里通聯名卡=亞洲萬里通聯名卡+亞洲萬里通聯名卡-里享卡|世界卡|現金回饋御璽卡|商務卡|雙幣卡""",
"kgi": """誠品聯名卡=誠品悠遊御璽卡|幣享卡=幣享悠遊鈦金卡|無限卡=凱基銀行無限卡|雙幣哩程卡|魔BUY卡=魔BUY悠遊鈦金卡|凱基人壽卡=凱基人壽御璽卡+凱基人壽無限卡
丁丁聯名卡=丁丁藥局悠遊鈦金卡+丁丁藥局金卡|魔FUN悠遊御璽卡|悠遊聯名白金卡|現金回饋卡""",
"sinopac": """現金回饋Green卡|現金回饋JCB卡|保倍卡|夢行卡|無限卡|御璽卡|世界卡|鈦金卡|JCB晶緻卡|商務御璽卡|鈦金商務卡|世界商務卡|點字金融信用卡|財富無限卡|SEA鈦金商務悠遊卡|鈦豐卡
MITSUI OUTLET PARK卡|55688聯名卡|美麗華卡|美安聯名卡|東森網連通聯名卡|中興大學悠遊認同卡|美樂家生活卡|VOGUE卡|農騰卡|雄獅T&T白金卡|旅天下白金卡""",
"yuanta": """鑽金智富卡|零碳信用卡|鑽金智富悠遊聯名卡|鑽金智富iPASS聯名卡|鑽金智富icash聯名卡|分享黑啤悠遊聯名卡=分享黑啤卡|鑽金悠遊聯名卡|元大證券聯名卡=元大證券icash聯名卡
Hello Kitty鑽金聯名卡|Hello Kitty分享聯名卡|Hello Kitty點數聯名卡|鑽金icash聯名卡|icash愛現卡=icash愛現晶緻卡+icash愛現鈦金卡|icash樂享卡""",
"chb": """VISA無限卡|Mastercard世界卡|My購卡|My樂現金回饋卡|商旅御璽Fun心卡=商旅御璽卡|鈦金卡=MasterCard鈦金卡|晶緻卡=JCB 晶緻卡|白金卡=VISA 世紀白金卡+MasterCard白金卡|金卡／普卡=金卡+普卡
Combo信用卡|悠遊聯名卡|一卡通聯名卡|馬偕認同卡|商務御璽卡|商務白金卡|商務金卡""",
"amex": """簽帳白金卡|長榮航空簽帳白金卡|耀金卡|長榮航空簽帳金卡|信用白金卡|晶華珍饌信用白金卡|簽帳卡""",
"hsbc": """卓越理財信用卡|旅人無限卡|旅人御璽卡|旅人輕旅卡|現金回饋御璽卡|匯鑽卡|Live+現金回饋卡""",
"dbs": """傳說對決聯名卡|eco永續卡|飛行世界商務卡|飛行世界之極卡|飛行鈦金卡|everyday威士御璽卡|everyday白金卡|everyday鈦金卡|極耀無限卡|晶耀無限卡|饗樂生活卡|PChome Prime聯名卡|HAPPY GO聯名卡
喜憨兒認同卡|炫晶商務御璽卡|炫晶御璽卡|炫晶鈦金卡|商務eco卡|優仕商務卡|豐盛御璽卡|豐盛無限卡|金卡／普卡""",
"sc": """Beyond世界之極卡|優先理財無限卡|LINE Bank聯名卡=LINE Bank 聯名卡|昇利卡=昇利卡(現金回饋)+昇利卡(紅利積點)|世界卡|中華郵政遨郵卡|Combo信用卡|H信用卡|TheShoppingCard省息卡|餘額代償卡""",
"feib": """頂級快樂卡|快樂無限卡|快樂世界商務卡|樂家+卡=樂家⁺卡|HAPPY GO頂級卡=Happy Go 世界卡+Happy Go 無限卡|世界卡=New Century 世界卡|無限卡=New Century 無限卡|C'est Moi我的卡=C’est Moi我的卡經典款+C’est Moi我的卡白金款|C'est Moi旅遊悠遊卡=C’est Moi旅遊悠遊卡
Bankee信用卡|Combo卡=New Century Combo卡|NewCentury信用卡=New Century 信用卡|MC2卡=New Century MC2卡|雲端iCloud信用卡|頂極商務卡|eTag聯名卡|伊甸愛心卡|華信航空聯名卡|遠企尊榮金卡|校園卡|工會卡""",
"tbb": """福企無限卡|鈦金商旅卡|永續生活悠遊鈦金卡=永續生活悠遊卡|永續生活一卡通|藝FUN悠遊御璽卡|北港朝天宮認同卡|宜蘭悠遊認同卡|得利Combo鈦金卡|銀色之愛卡|信保基金111關懷認同卡|信保基金111關懷商務卡|國際獅子會台灣總會認同卡""",
"land": """icash2.0聯名鈦金卡|極緻卡|白金商務卡|JCB一卡通聯名晶緻卡|國際信用卡|康鉑晶片卡=康鉑晶片卡(一般客戶專用)+康鉑晶片卡(房貸客戶專用)|菁英康鉑晶片卡|勞動保障康鉑晶片卡
圓山大飯店一卡通聯名卡=圓山大飯店JCB一卡通聯名卡|澎湖縣一卡通認同卡=澎湖縣-澎湖iPASS|白沙屯拱天宮媽祖認同卡|麟洋羽球認同卡|亞洲微創手術中心認同卡""",
"first": """GLORY+世界卡|鈦金商旅卡|雙幣鈦金商旅卡|御璽商旅卡|一卡通聯名卡|悠遊聯名卡|菁英御璽卡|由你分期卡|里仁為美福智聯名卡=里仁為美福智御璽聯名卡|環貫綠佳利聯名卡|曼黛瑪璉聯名卡|媚儷鈦金卡|i-Fun愛玩樂卡|白金商旅卡
尊榮白金卡|JCB晶緻卡|i-FIRST生活卡|公司鈦金商旅卡|公司御璽商旅卡|臺科大悠遊認同卡|長庚紀念醫院悠遊認同卡""",
"tcbb": """JCB櫻花晶緻卡|JCB現金回饋晶緻卡|Mastercard世界卡=MasterCard世界卡|VISA白金卡|VISA普卡|Mastercard樂購卡=MasterCard樂購普卡|瑪利亞公益認同卡|媽祖卡""",
"scsb": """小小兵分期卡|國防醫學院校友會聯名卡|寶吉祥鈦金卡=寶吉祥聯名卡|鳳凰旅遊聯名卡|世界商務卡|傳富理財世界商務卡|悠遊ONE卡|悠遊卡=悠遊卡|利倍商務御璽卡=現金回饋商務御璽卡|JCB晶緻卡=晶緻卡|鈦金卡|白金卡
商務鈦金卡=商務卡|牙醫師全聯會世界悠遊卡=牙醫師全聯會悠遊卡|牙醫師公會認同卡|會計師公會認同卡|建築師公會認同卡""",
"ubot": """M世界卡|Ｍ卡=幸福M卡|MaiCoin聯名卡|LINE Bank聯名卡=LINE Bank 聯名信用卡|無限卡|世界卡|微風黑鑽無限卡|微風晶鑽無限卡|微風無限卡|理財型白金卡|幸福御守卡=幸福御守卡/粉+幸福御守御璽卡/紫|微風聯名卡|大立百貨聯名卡
Tiger City悠遊聯名卡|農金聯名卡|安麗精英聯名卡|大樂聯名卡|守護天使認同卡|平安認同卡|八福公益認同卡|商務差旅卡|國民旅遊卡=國民旅遊鈦金卡""",
"sunny": """鑫世界商務卡|曜晶卡=VISA曜晶卡|Sunny Life賞利點卡=Sunny Life 賞利點卡|JCB晶緻卡|彭大家族聯名晶緻卡|一卡通聯名鈦金卡=MasterCard一卡通聯名鈦金卡|逢甲人一卡通鈦金認同卡|COMBO卡!""",
"bot": """綠行卡|一卡通鈦金商旅卡|一卡通導盲犬認同卡|Combo地球儀白金卡|金采卡|祝福認同卡""",
"entie": """Mastercard世界卡|Mastercard鈦金卡=MasterCard鈦金卡|Mastercard分期卡=分期卡|VISA御璽卡|VISA分期白金卡|VISA白金卡=Visa白金卡|悠遊聯名卡=悠遊分期卡+悠遊鈦金卡+悠遊白金卡|JCB晶緻卡|JCB白金卡""",
"bok": """一般卡（金卡）=一般卡|高雄市政府認同卡""",
"rakuten": """樂天信用卡=信用卡""",
}
# 官網清單讀不到或不完整：索引中未停辦的卡全收，skip 是 rules.CARDS 已有的；add 是官網看到、索引沒有的
AUTO = {
"mega": ("Mega One 一卡通聯名卡|Gogoro聯名卡|統一7-ELEVEN獅聯名卡|e秒Happy悠遊鈦金卡|雙幣鈦金商旅卡|美福聯名卡", "Mega One卡"),
"ctbc": ("uniopen聯名卡|中油聯名卡|LINE Pay卡|Agoda聯名卡|ALL ME卡|和泰聯名卡|foodpanda聯名卡|Mitsui Shopping Park LaLaport聯名卡", "萬豪旅享家聯名卡"),
"hncb": ("", ""), "tcb": ("", ""), "hwatai": ("", ""),
"skbank": ("義大世界聯名卡", ""),
}
STOPPED = {"skbank": ["寰宇現金回饋卡", "新光三越聯名卡", "世界卡"]}     # 官網公告 2026/10/30 起停止申辦

AX, HS = "https://icm.aexp-static.com/Internet/internationalcardshop/zh_tw/images/cards/", "https://www.hsbc.com.tw/content/dam/hsbc/tw/images/"
# 官網卡面與官網上看得到的發卡組織
# 官網只有同等級的公司卡圖，畫面提示會註明
SAMPLE = {("sinopac", "商務御璽卡"): "商務御璽公司卡", ("sinopac", "鈦金商務卡"): "鈦金商務公司卡"}
FACES = {
"amex": {"簽帳白金卡": AX + "plat.png", "長榮航空簽帳白金卡": AX + "eva-plat.png", "耀金卡": AX + "chg_gold_dod_480x304.png", "長榮航空簽帳金卡": AX + "EVAGold_480x304.png",
         "信用白金卡": AX + "grcc-plat.png", "晶華珍饌信用白金卡": AX + "regent-plat.png", "簽帳卡": AX + "green.png"},
"hsbc": {"卓越理財信用卡": HS + "16-9/16966-premier-black-credit-card-1600x900.jpg", "旅人無限卡": HS + "credit-cards/7745/7745-infinite-black-front-cmyk-1600x900.jpg",
         "旅人御璽卡": HS + "credit-cards/16-9/16557-travel-one-signature-1600x900.jpg", "旅人輕旅卡": HS + "credit-cards/16-9/16557-travel-one-1600x900.jpg",
         "現金回饋御璽卡": HS + "credit-cards/7745/7745-hsbc-cashback-signature-card-1600x900.jpg", "匯鑽卡": HS + "credit-cards/7745/7745-hsbc-cashback-business-titanium-credit-card-1600x900.jpg"},
"ctbc": {"萬豪旅享家聯名卡": "https://mkt.ctbcbank.com/long/creditcard/Marriott/content/images/cards/plan-card-03-2x.png"},
"sc": {"Beyond世界之極卡": "https://www.sc.com/content/dam/sc/tw/zh_tw/credit-cards/beyond-card/beyond%20card%20face.png"},
"ubot": {"MaiCoin聯名卡": "https://activity.ubot.com.tw/eCardWeb/images/cardInfo/VS40.png"},
"chb": {"VISA無限卡": "https://www.bankchb.com/chb_2a_resource/leap_do/card_picture/1574321860608/%E7%84%A1%E9%99%90%E5%8D%A1.png"},
}
# 補缺的卡面，另存一檔：銀行官網為主，static.roo.cash 是官網讀不到時的補充；網址後加 #trim 表示要裁掉背景與倒影，#sc 是渣打官網固定版位
for _b, _v in json.loads((DATA / "face_urls.json").read_text("utf-8")).items():
    FACES.setdefault(_b, {}).update(_v)
NETS = {("hsbc", "卓越理財信用卡"): ["mastercard"], ("hsbc", "旅人輕旅卡"): ["visa"], ("hsbc", "旅人御璽卡"): ["visa"], ("hsbc", "匯鑽卡"): ["mastercard"],
        ("chb", "Combo信用卡"): ["mastercard"], ("ctbc", "萬豪旅享家聯名卡"): ["visa"], ("ubot", "MaiCoin聯名卡"): ["visa"]}
# 卡面上看得到標誌的
for _net, _rows in {
    "visa": "esun Only卡|sinopac 雄獅T&T白金卡|yuanta 鑽金智富悠遊聯名卡|yuanta 鑽金智富iPASS聯名卡|feib 頂極商務卡|feib 工會卡|dbs 喜憨兒認同卡|dbs 金卡／普卡",
    "mastercard": "taishin 美麗華聯名卡|taishin 義大世界聯名卡|sinopac 點字金融信用卡|sinopac 農騰卡|sinopac 旅天下白金卡|yuanta 鑽金悠遊聯名卡|sc 中華郵政遨郵卡|sc Combo信用卡|sc H信用卡|feib 華信航空聯名卡|feib 校園卡|mega Mega One卡|dbs 商務eco卡",
}.items():
    NETS.update({tuple(r.split(" ", 1)): [_net] for r in _rows.split("|")})

ORDER = ["visa", "mastercard", "jcb", "amex"]
KIND = r"悠遊|一卡通|iPASS|icash(?:2\.0)?|聯名|認同|信用|御璽|鈦金|白金|無限|世界|晶緻|極緻|之極|商務|商旅|公益|雙幣"
PLAIN = re.compile(r"(?:" + KIND + r"|現金回饋|頂級|頂極|一般|銀行|個人|公司|國際|虛擬|菁英|尊榮|財富|分期|理財型|政府|採購|網路|金|普|VISA|Mastercard|JCB|Combo|卡|[（）()／/+\s-])+", re.I)


def pattern(name, bank):
    """卡名要整個出現才算有寫明。「世界卡」「悠遊聯名卡」這類通稱不比對，那是層級或泛稱。"""
    if bank in ("amex", "hsbc", "chb") and name not in ("鈦金卡", "晶緻卡", "白金卡", "金卡／普卡", "悠遊聯名卡", "一卡通聯名卡", "商務御璽卡", "商務白金卡", "商務金卡", "Combo信用卡"):
        body = re.escape(name).replace(r"現金回饋卡", "(?:現金回饋)?卡")
        body = {"馬偕認同卡": "馬偕(?:紀念醫院)?(?:認同)?卡", "Live+現金回饋卡": r"Live ?[+＋]"}.get(name, body)
        return ("(?<!長榮航空)" if name.startswith("簽帳") else "") + ("(?<!珍饌)" if name == "信用白金卡" else "") + body
    if PLAIN.fullmatch(name):
        return None
    core = re.sub(r"(?:悠遊|一卡通|iPASS|icash|聯名|認同|信用|公益|\s)*卡$", "", name, flags=re.I).strip()      # 層級字樣要保留
    if core in ("兆豐", "元大"):         # 只剩行名時，「兆豐卡」是泛稱
        return re.escape(name)
    if len(core) < 2 or not name.endswith("卡"):
        return re.escape(name)
    return re.escape(core).replace(r"\ ", " ?") + r"\s*(?:" + KIND + r")*\s*卡"


def by_name(name, rows):
    """卡名本身就說明的組織：御璽、無限是 Visa，鈦金、世界是 Mastercard，晶緻、極緻是 JCB。"""
    text = name + " " + " ".join(r[1] for r in rows)
    rx = {"visa": r"visa|威士|御璽|無限", "mastercard": r"master ?card|鈦金|世界(?:之極|商務)?卡", "jcb": r"jcb|晶緻|極緻", "amex": r"American Express"}
    if rows:
        rx = {"visa": r"\bVISA ", "mastercard": r"\bMastercard ", "jcb": r"\bJCB ", "amex": r"American Express"}
        text = " ".join(r[1] for r in rows)
    return [n for n in ORDER if re.search(rx[n], text, re.I)]


def main():
    index = json.loads((DATA / "card_index.json").read_text("utf-8"))["banks"]
    faces = json.loads((DATA / "card_faces.json").read_text("utf-8"))
    out = {}
    for bank in list(OFFICIAL) + list(AUTO):
        rows = index.get(bank, [])
        if bank in OFFICIAL:
            spec = [x.strip() for x in re.split(r"[|\n]", OFFICIAL[bank]) if x.strip()]
        else:
            skip, add = (x.split("|") for x in AUTO[bank])
            spec = list(dict.fromkeys(r[0] for r in rows if not r[3] and r[0] not in skip)) + [x for x in add if x]
        cards, box = [], faces["banks"].setdefault(bank, {})
        for k in [k for k in box if k.startswith("c-")]:
            del box[k]
        for item in spec:
            name, _, src = item.partition("=")
            stop = name.endswith("!") or name in STOPPED.get(bank, [])
            name = name.rstrip("!")
            want = (src or name).split("+") if src or name not in [r[0] for r in rows] else [name]
            hit = [r for r in rows if r[0] in want]
            if src and not hit:
                raise SystemExit(f"{bank} 找不到索引：{item}")
            live = [r for r in hit if not r[3]] or hit
            cid = "c-" + hashlib.sha1((bank + name).encode()).hexdigest()[:7]
            cards.append({"id": cid, "name": name, "match": pattern(name, bank), **({"stopped": True} if stop else {})})
            pic = FACES.get(bank, {}).get(name) or next((r[2] for r in live if r[2]), None)
            box[cid] = {"nets": NETS.get((bank, name)) or (["amex"] if bank == "amex" else by_name(name, live)), **({"src": pic} if pic else {}), "of": SAMPLE.get((bank, name), name)}
        out[bank] = {"by": None if bank in OFFICIAL else "iCard.AI", "cards": cards}
    for bank, rows in rules.CARDS.items():         # rules.py 內建的卡沿用原編號，只補卡面
        for cid, name, _ in (r for r in rows if not r[0].startswith("c-")):
            pic = FACES.get(bank, {}).get(name)
            if pic:
                faces["banks"].setdefault(bank, {}).setdefault(cid, {"nets": []}).update(src=pic, of=name)
    (DATA / "card_list.json").write_text(json.dumps({"checked": "2026-12-29", "banks": out}, ensure_ascii=False, indent=1), "utf-8")
    (DATA / "card_faces.json").write_text(json.dumps(faces, ensure_ascii=False, indent=1), "utf-8")
    print("共", sum(len(b["cards"]) for b in out.values()), "張")
    for b, v in out.items():
        f = faces["banks"][b]
        print(b, len(v["cards"]), "無組織：", [c["name"] for c in v["cards"] if not f[c["id"]]["nets"]], "無卡面：", sum("src" not in f[c["id"]] for c in v["cards"]))


if __name__ == "__main__":
    main()
