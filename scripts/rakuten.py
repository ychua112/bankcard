"""判讀樂天市場「銀行信用卡優惠專區」，只收 BANKS 列出的四家。

每段活動只取門檻、回饋、期間、名額等事實，標題與摘要用固定句型重組，不照抄原文。
"""
import re
from datetime import date

import rules

URL = "https://www.rakuten.com.tw/event/bank/"
NAME = "樂天市場"
BANKS = {"sunny": "陽信銀行", "entie": "安泰銀行", "first": "第一銀行", "feib": "遠東(?:國際)?(?:商業)?(?:商)?銀行?"}

_DAY = r"(?:(\d{2,4})/)?(\d{1,2})/(\d{1,2})"
_RANGE = re.compile(_DAY + r"\s*[-~～至－–]\s*" + _DAY)
_OFFER = re.compile(r"(?:滿|[／/])(\d{3,})元?(?:\(含\))?(?:以上)?[^滿■。]{0,40}?(送|贈|獲得|回饋|享)(\d+(?:\.\d+)?)(%|元)?")
_CARD = re.compile(r"刷([^，。\n]{2,20}?卡)享(\d+(?:\.\d+)?)%")


def _date(y, m, d, year):
    y = int(y) if y else year
    return date(y + 1911 if y < 1911 else y, int(m), int(d))


def _period(text, year):
    m = _RANGE.search(text)
    if not m:
        return None
    try:
        s = _date(*m.group(1, 2, 3), year)
        e = _date(*m.group(4, 5, 6), s.year)
        return s, e if e >= s else e.replace(year=e.year + 1)
    except ValueError:
        return None


def _money(n):
    return f"{int(n):,}元"


def _notes(seg, intro):
    """名額、上限、登錄方式，組成一句摘要。intro 是門檻清單之前的共同說明。"""
    out = []
    m = re.search(r"每週([一二三四五六日])", seg)
    if m:
        out.append(f"限每週{m.group(1)}")
    m = re.search(r"(加碼[^，。※\n]{0,8})?(每[^，。※\n(]{0,6})?(?:回饋)?上限(\d+)元", seg)
    if m:
        out.append(("加碼部分" if m.group(1) else "") + ("每月" if "每月" in m.group(0) else "") + "回饋上限" + _money(m.group(3)))
    m = re.search(r"(每日)?(?:合計)?(?:限量|限額)(?:登錄)?(\d+)(名|份)", seg)
    if m:
        out.append(f"{m.group(1) or ''}限量{int(m.group(2)):,}{m.group(3)}")
    if re.search(r"(?:不須|不需|無須|無需|免)登錄", seg):
        reg = False
        out.append("免登錄")
    elif "登錄" in seg + intro:
        reg = True
        m = re.search(r"登錄時間[:：]\s*(?:\d{2,4}/)?(\d{1,2}/\d{1,2})\s*(\d{1,2}:\d{2})?\s*(?:開放|起)", seg)
        out.append(f"{m.group(1)} {m.group(2) or ''}".strip() + " 起登錄" if m else "需登錄")
    else:
        reg = None
    return "，".join(out) + "。" if out else "", reg


def _block(bank, text, default, year):
    """一段活動可能有多個門檻，各成一筆。"""
    m = re.search(r"(?:活動|簽帳|消費)[^\n]{0,8}(?:時間|期間)[^\n]*", text)
    head = text.split("\n", 1)[0]
    span = (_period(m.group(0), year) if m else None) or _period(head, default[0].year if default else year) or default
    if not span:
        return []
    rows, starts = [], [m.start() for m in re.finditer("■", text)] or [0]
    for a, b in zip(starts, starts[1:] + [len(text)]):
        seg = text[a:b]
        (s, e), days = span, re.search(r"(\d{1,2})月(\d{1,2}日(?:[、及和]\d{1,2}日)*)[^\n]{0,8}滿", seg)
        # 「12月2日、12日及22日」只有那幾天適用，以最後一天為截止日
        only = [int(x) for x in re.findall(r"(\d+)日", days.group(2))] if days else []
        if only:
            mon = int(days.group(1))
            try:
                y = s.year if mon >= s.month else e.year
                s, e = date(y, mon, only[0]), date(y, mon, only[-1])
            except ValueError:
                continue
        titles = []
        for m in _OFFER.finditer(seg):
            near = re.split(r"[■。\n]", seg[:m.start()])[-1]
            if "單筆" not in near and "累積" not in near:
                near = text[:a + m.start()]
            near = re.sub(r"\((?:含分期|不限[^)]*)\)", "", near)
            how = max(("單筆", "累積"), key=near.rfind) if re.search("單筆|累積", near) else ""
            how += "分期" if "分期" in near[near.rfind(how) if how else 0:] else ""
            val = f"享{m.group(3)}%回饋" if m.group(4) == "%" else f"送{_money(float(m.group(3)))}刷卡金"
            titles.append(f"{how}滿{_money(m.group(1))}{val}")
        if not titles:
            titles = [f"{m.group(1)}{m.group(2)}%回饋" for m in _CARD.finditer(seg)]
        note, reg = _notes(seg, text[:starts[0]])
        if only:
            note = "限" + "、".join(f"{mon}/{d}" for d in only) + ("，" + note if note else "。")
        for t in dict.fromkeys(titles):
            rows.append({"bank": bank, "by": NAME, "url": URL, "title": f"{NAME} {t}", "summary": note, "cats": ["online"],
                         "start": s.isoformat(), "end": e.isoformat(), "register": reg,
                         "debit": "ok" if re.search("金融卡", seg) and "不適用" not in seg else None})
    return rows


def parse(src, today):
    """回傳 (各銀行的活動, 看不懂的段落)。版面改到四家都認不出時丟出例外。"""
    text = re.sub(r"NT\$?|\$", "", rules.to_text(src))
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    heads = [(m.start(), m.group(1)) for m in re.finditer(r"(?m)^(\S{2,12}?)(?:信用卡)?\s*活動$", text)]
    out, bad = {}, []
    for bank, rx in BANKS.items():
        at = next((i for i, (_, n) in enumerate(heads) if re.fullmatch(rx, n)), None)
        if at is None:
            continue
        sec = text[heads[at][0]: heads[at + 1][0] if at + 1 < len(heads) else len(text)]
        sec = re.split(r"更多說明|注意事項", sec)[0]
        parts = re.split(r"(?m)^(?=【活動)", sec)
        default, rows = _period(parts[0], today.year), []
        for p in parts[1:] or parts:
            got = _block(bank, p, default, today.year)
            if not got:
                bad.append(f"{bank}：{p.strip().splitlines()[0][:24]}")
            rows += got
        out[bank] = rows
    if not any(out.values()):
        raise RuntimeError("樂天市場頁面找不到指定銀行的活動")
    return out, bad
