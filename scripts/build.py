"""把 site/ 組成要發布的 dist/。

樣式與程式直接寫進 index.html：分開放的話，瀏覽器會各自快取 4 小時，發布前後打開的人
可能拿到舊程式配新樣式，版面就會錯位。優惠資料較大，仍是獨立檔案，網址帶內容版本號。
"""
import hashlib
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE, DIST = ROOT / "site", ROOT / "dist"
INLINE = ("style.css", "icons.js", "app.js")


def page(site=SITE):
    html = (site / "index.html").read_text("utf-8")

    def swap(m):
        name = m["css"] or m["js"]
        text = (site / name).read_text("utf-8")
        if name not in INLINE:
            return f'<script src="{name}?v={hashlib.sha1(text.encode()).hexdigest()[:10]}"></script>'
        if re.search(r"</(script|style)|<!--", text, re.I):
            raise ValueError(f"{name} 含有會提早結束標籤的文字，不能併入網頁")
        return f"<style>\n{text}</style>" if m["css"] else f"<script>\n{text}</script>"
    html, n = re.subn(r'<link rel="stylesheet" href="(?P<css>[\w/.-]+)">|<script src="(?P<js>[\w/.-]+)"></script>', swap, html)
    if n != len(INLINE) + 1:
        raise ValueError(f"index.html 應引用 {len(INLINE) + 1} 個檔案，實際找到 {n} 個")
    return html


def main():
    html = page()
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(SITE, DIST, ignore=shutil.ignore_patterns(*INLINE, ".*"))
    (DIST / "index.html").write_text(html, "utf-8")


if __name__ == "__main__":
    main()
