import json, sys, unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rules, update


class Rules(unittest.TestCase):
    def test_dates(self):
        p = lambda s: rules.parse_ranges(s)[0]
        self.assertEqual(p("115/7/1~12/31"), (date(2026, 7, 1), date(2026, 12, 31)))
        self.assertEqual(p("2026.11.01~2027.12.31"), (date(2026, 11, 1), date(2027, 12, 31)))
        self.assertEqual(p("即日起~116/3/31"), (None, date(2027, 3, 31)))
        self.assertEqual(p("115年9月1日~115年12月31日"), (date(2026, 9, 1), date(2026, 12, 31)))
        self.assertEqual(rules.parse_ranges("2026/2/30~2026/3/1"), [])

    def test_classify(self):
        self.assertEqual(rules.classify("晶華酒店 用餐9折"), ["food"])
        self.assertIn("stay", rules.classify("晶華酒店 平日85折"))
        self.assertIn("delivery", rules.classify("foodpanda 滿額折"))
        self.assertEqual(rules.classify("新戶好禮"), ["other"])

    def test_levels(self):
        lv, net, debit = rules.card_info("Visa無限卡專屬", "")
        self.assertEqual((lv, net, debit), (["infinite"], ["visa"], None))
        self.assertEqual(rules.card_info("信用卡/簽帳金融卡")[2], "ok")
        # 排除的卡別不可當成適用；刷卡金不是金卡
        self.assertEqual(rules.card_info("回饋刷卡金", "活動對象：世界卡（不含商務卡）")[0], ["world"])

    def test_rate(self):
        self.assertEqual(rules.rate_info("筆筆20%回饋，最高享200元刷卡金"), (20, "20%", 200))
        self.assertEqual(rules.rate_info("享餐飲九折優惠"), (10, "9折", None))
        self.assertEqual(rules.rate_info("最高折3,500元，再享3.3%"), (3.3, "3.3%", None))
        self.assertEqual(rules.rate_info("分期利率 2.38%"), (None, None, None))
        self.assertEqual(rules.rate_info("最高享9.5%優惠＋10%免稅")[:2], (9.5, "9.5%"))

    def test_failure_keeps_old_data(self):
        old = {"id": "x", "bank": "ubot", "end": "2099-01-01"}
        gone = {"id": "y", "bank": "ubot", "end": "2020-01-01"}
        prev = {"offers": [old, gone], "banks": [{"id": "ubot", "raw": 90, "updated": "2026-12-01"}]}
        with mock.patch.dict(update.SOURCES, ubot=lambda c: []):
            rows, st = update.update_bank("ubot", prev, {}, date(2026, 12, 29))
        self.assertEqual(rows, [old])
        self.assertEqual((st["ok"], st["updated"]), (False, "2026-12-01"))


class Manual(unittest.TestCase):
    def test_manual_offers(self):
        data = json.loads(update.EXTRA.read_text("utf-8"))
        rows, _ = update.manual_offers(date(2026, 12, 29), data)
        self.assertEqual(len(rows), len(data["offers"]))
        for o in rows:
            self.assertTrue(o["bank"] in update.MANUAL or o["bank"] in update.BANKS)
            self.assertTrue(o["cats"] and "by" in o and o["url"].startswith("https://"), o)
            if o["rateText"]:           # 顯示的幅度必須就是標題寫的
                self.assertIn(o["rateText"], o["title"])
        # 過期的自動剔除，未到期的保留
        later, _ = update.manual_offers(date(2027, 1, 1), data)
        self.assertTrue(later and all(not o["end"] or o["end"] >= "2027-01-01" for o in later))


class CardList(unittest.TestCase):
    def test_names(self):
        """卡名要完整出現才算；層級通稱與泛稱不算。"""
        name = lambda b, t: [n for k, n, _ in update.rules.CARDS[b] if k in update.rules.cards(b, t)]
        self.assertEqual(name("feib", "快樂信用卡 高鐵3%回饋"), ["快樂信用卡"])
        self.assertEqual(name("mega", "刷兆豐卡享5%"), [])
        self.assertEqual(name("cathay", "刷CUBE信用卡享優惠"), ["CUBE卡"])
        self.assertEqual(name("cathay", "世界卡友禮遇"), [])
        self.assertEqual(name("amex", "長榮航空簽帳白金卡 新戶"), ["長榮航空簽帳白金卡"])
        for b, rows in update.rules.CARDS.items():
            self.assertEqual(len({k for k, *_ in rows}), len(rows), b)
            self.assertEqual(len({n for _, n, _ in rows}), len(rows), b)

    def test_counts_add_up(self):
        """每家：寫明卡片或層級 ＋ 未註明 ＝ 全部。每張卡的筆數不會超過寫明的筆數。"""
        d = json.loads((ROOT / "site/data/offers.json").read_text("utf-8"))
        for b in d["banks"]:
            mine = [o for o in d["offers"] if o["bank"] == b["id"]]
            known = {c["id"] for c in d["cards"].get(b["id"], [])}
            named = [o for o in mine if o["cards"] or set(o["levels"]) - {"all"}]
            for o in named:
                self.assertTrue(set(o["cards"]) <= known, o)
            shown = {o["id"] for c in known for o in mine if c in o["cards"]} | {o["id"] for o in mine if set(o["levels"]) - {"all"}}
            self.assertEqual(shown, {o["id"] for o in named}, b["id"])


class NewCards(unittest.TestCase):
    def test_new_cards(self):
        rows = json.loads((ROOT / "data" / "new_cards.json").read_text("utf-8"))["cards"]
        shown = update.new_cards(date(2026, 12, 29))
        self.assertEqual([r["card"] for r in shown], [r["card"] for r in rows])      # 每張都對得到卡片清單
        for r in rows:
            self.assertTrue(r["url"].startswith("https://") and r["source"].startswith("https://") and r["from"])
        self.assertEqual([r["card"] for r in update.new_cards(date(2027, 4, 1))], [r["card"] for r in rows if r["month"] > "2026-04"])
        self.assertEqual(update.new_cards(date(2028, 1, 1)), [])


class Rakuten(unittest.TestCase):
    PAGE = """<h2>遠東銀行活動 </h2><p>【活動一】</p><li>活動時間：2026/12/1 - 2027/1/31</li><li>活動內容：單月累積分期滿額(需登錄)<br>
      ■滿NT$20,000(含)以上，回饋NT$400(限量100名)</li><p>【活動二】</p><li>活動時間：2026/12/1 - 2026/12/31</li>
      <li>活動內容：12月2日、12日及22日，單筆滿NT$12,121，回饋NT$1,212刷卡金</li><p>【活動三】抽獎</p><a>更多說明</a>
      <h2>玉山銀行活動</h2><li>活動時間：2026/12/1 - 2026/12/31</li><li>單筆滿1,000元送100元刷卡金</li>
      <h2>第一銀行活動</h2><p>【活動一】</p><li>活動時間：2026/12/1 - 1/31</li>
      <li>單筆消費(含分期)滿$1,000享2%現金回饋(每月回饋上限1,000元，限量2,000份)</li><a>更多說明</a>"""

    def test_parse(self):
        found, bad = update.rakuten.parse(self.PAGE, date(2026, 12, 29))
        self.assertEqual(set(found), {"feib", "first"})        # 只收指定的四家
        a, b = found["feib"][:2]
        self.assertEqual((a["title"], a["end"], a["register"]), ("樂天市場 累積分期滿20,000元送400元刷卡金", "2027-01-31", True))
        self.assertEqual((b["start"], b["end"]), ("2026-12-02", "2026-12-22"))      # 只限指定日
        self.assertEqual((found["first"][0]["title"], found["first"][0]["end"]), ("樂天市場 單筆滿1,000元享2%回饋", "2027-01-31"))
        self.assertEqual(len(bad), 1)

    def test_update_and_failure(self):
        rows, st = update.rakuten_offers({}, date(2026, 12, 29), lambda u: self.PAGE)
        self.assertEqual((len(rows), st["ok"]), (2, True))      # 已過的指定日活動剔除
        self.assertEqual(next(o for o in rows if o["bank"] == "first")["cap"], 1000)
        kept, st = update.rakuten_offers({"offers": rows, "rakuten": st}, date(2027, 1, 5), lambda u: "<p>改版</p>")
        self.assertEqual((kept, st), (rows, {"ok": False, "updated": "2026-12-29"}))


class Banners(unittest.TestCase):
    def test_find(self):
        f = update.banners.find
        self.assertEqual(f("mega", '<img src="/-/media/a.jpg?h=360&amp;w=680" class="c-unitHeader__img">', "https://x.tw/p/q"),
                         "https://x.tw/-/media/a.jpg?h=360&w=680")
        self.assertIsNone(f("ubot", '<meta property="og:image" content="https://x.tw/logo.png">', "https://x.tw/"))   # 共用圖不收
        self.assertIsNone(f("taishin", "<p>沒有圖</p>", "https://x.tw/"))

    def test_candidates(self):
        rows = [{"id": "a", "bank": "mega"}, {"id": "refuse", "bank": "dbs"}, {"id": "web", "bank": "mega", "by": "媒體"}]
        self.assertEqual([x["id"] for x in update.banners.candidates(rows)], ["a"])

    def test_topic(self):
        t = lambda title, cat="other", summary="": update.banners.topic({"title": title, "summary": summary, "cats": [cat]})
        self.assertEqual([t("全家便利商店刷台新卡，滿額贈點"), t("義大皇家酒店優惠", "stay"), t("中油Pay儲值", "transport"), t("【綠光劇團】購票95折", "fun"), t("年末犒賞計畫")],
                         ["store", "hotel", "gas", "cinema", "card"])

    def test_files_exist(self):
        site = Path(__file__).resolve().parent.parent / "site"
        for x in json.loads((site / "data/offers.json").read_text("utf-8"))["offers"]:
            if x.get("img"):
                self.assertTrue((site / x["img"]["src"]).is_file(), x["img"]["src"])


class Data(unittest.TestCase):
    def test_output(self):
        d = json.loads((ROOT / "site/data/offers.json").read_text("utf-8"))
        cats, banks = {c["id"] for c in d["categories"]}, {b["id"] for b in d["banks"]}
        self.assertEqual(len({o["id"] for o in d["offers"]}), len(d["offers"]))
        for o in d["offers"]:
            self.assertTrue(o["title"] and o["cats"] and set(o["cats"]) <= cats and o["bank"] in banks, o)
            self.assertTrue(o["url"].startswith("https://"), o)
            self.assertFalse(o["start"] and o["end"] and o["start"] > o["end"], o)


    def test_every_card_has_network(self):
        d = json.loads((ROOT / "site/data/offers.json").read_text("utf-8"))
        nets = {n["id"] for n in d["networks"]}
        for b, rows in d["cards"].items():
            for c in rows:
                shown = any(o["bank"] == b and c["id"] in o["cards"] for o in d["offers"])
                if c["id"].startswith("c-"):        # 清單來的卡查不到組織時留空，頁面會註明
                    self.assertIn(c["id"], d["faces"][b])
                    continue
                self.assertTrue(not shown or d["faces"].get(b, {}).get(c["id"], {}).get("nets"), (b, c))
        for b, rows in d["faces"].items():
            for k, f in rows.items():
                self.assertTrue(set(f["nets"]) <= nets, (b, k))
                self.assertTrue("of" not in f or (ROOT / f"site/cards/pick/{b}-{k}.webp").is_file(), (b, k))


class Build(unittest.TestCase):
    def test_page_carries_its_own_style_and_code(self):
        import build
        html = build.page()
        self.assertNotRegex(html, r'(?:href|src)="(?:style\.css|app\.js|icons\.js)')
        self.assertRegex(html, r'src="data/offers\.js\?v=\w{10}"')
        self.assertIn("function openOffer", html)
        self.assertIn(".ad-base{", html)


if __name__ == "__main__":
    unittest.main()
