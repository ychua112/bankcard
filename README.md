# 台灣信用卡優惠匯集

從發卡機構官網的公開頁面整理信用卡優惠，產生不需後端的靜態網站。

- `site/`：網站本體，直接開啟 `site/index.html` 即可使用
- `scripts/update.py`：抓取各銀行活動，輸出到 `site/data/`（只需 Python 3.9 以上）
- `scripts/rules.py`：分類、卡別、日期、回饋率的判讀規則；要增加卡片或關鍵字改這裡
- `tests/`：`python3 -m unittest discover -s tests`
- `scripts/daily.sh`：每日排程執行的腳本，結果寫在 `cache/update.log`

## 更新資料

    python3 scripts/update.py             # 全部
    python3 scripts/update.py esun mega   # 指定銀行

某家銀行抓取失敗或筆數驟降時，會沿用該行上次未過期的資料，並在頁尾標示。

## 本機每日排程

macOS 的 launchd 每天 06:17 執行 `scripts/daily.sh`，登入電腦時也會執行一次。睡眠時錯過會在喚醒後補跑。
抓完資料並通過檢查後，會自動把整個 `site/` 發布到 Cloudflare 與 GitHub 兩個網址，各自重試；檢查或發布失敗時該處維持舊版。設定檔：`~/Library/LaunchAgents/com.local.card-offers-update.plist`，內含本資料夾的完整路徑，搬移資料夾後要重新設定。

停用：

    launchctl bootout gui/$(id -u)/com.local.card-offers-update
    rm ~/Library/LaunchAgents/com.local.card-offers-update.plist

## 發布到 Cloudflare Pages

專案名稱 `bankcard`，網址 https://bankcard.guo1g.idv.tw。Cloudflare 自動附的 `bankcard-bnx.pages.dev` 與每次發布的臨時網址，由後台「大量重新導向轉接」規則 `bankcard_pages_dev` 一律轉到這個網域。工具裝在 `.tools/`，手動發布：

    python3 scripts/build.py   # 把 site/ 組成 dist/，樣式與程式併進網頁，避免新舊版混用
    PATH="$PWD/.tools/node/bin:$PATH" .tools/wrangler/node_modules/.bin/wrangler pages deploy dist --project-name bankcard --branch main

## 優惠縮圖

`scripts/banners.py` 每天替新活動從它的官網頁面取專屬圖片，縮小後存到 `site/banners/`；抓過的沿用，下架的自動刪除，確認沒有圖的記在 `cache/no_image.json`，7 天後再試。同一張圖被 8 檔以上共用視為通用圖，不使用。

官網沒有圖或讀不到的活動，依標題、摘要、通路的關鍵字（`TOPICS`）選一張情境照片，放在 `site/photos/`，活動視窗會註明不是活動圖。照片來自 Unsplash，清單與攝影者帳號在 `scripts/topic_photos.py`，更換後手動執行一次。

## 卡包與收藏

兩者都只存在使用者瀏覽器的 localStorage（`cardWallet.v1`、`savedOffers.v1`），不會上傳。收藏以優惠代號對應，優惠過期或下架時列在「已過期或下架」。

## 已知限制

- 官網拒絕程式讀取，或沒有可讀清單的機構（`update.py` 的 `MANUAL`），優惠由人工整理在 `data/extra_offers.json`，不會每天自動更新，過期自動下架。例外：陽信、安泰、第一、遠東在樂天市場的活動由 `scripts/rakuten.py` 每天自動抓，不要再手動填；抓取失敗時沿用上次未過期的資料，看不懂的段落會在 `cache/update.log` 記為 `[skip]`。新增一筆要填出處 `by` 與 `url`；取自銀行官網時 `by` 填 null。沒有有效優惠的機構列在頁尾。
- 台北富邦只收各分類第一頁的最新活動；滙豐多數活動的期限寫在圖片裡，顯示為「期限見官網」。
- 分類、卡別與回饋率由關鍵字規則判讀，可能誤判。

## 發卡組織、卡面小圖與銀行標誌

「我有哪張卡」頁的發卡組織與卡面記在 `data/card_faces.json`（多數整理自 iCard.AI），不會每天更新。改完執行 `python3 scripts/card_faces.py` 下載圖到 `site/cards/pick/`，直式卡自動轉橫式，再跑 `update.py`。沒有圖的卡顯示預設圖案。銀行標誌在 `site/logos/代號.webp`，缺檔時顯示銀行名第一個字。

`data/face_urls.json` 是另外補的卡面網址（多數為銀行官網），網址後加 `#trim` 會裁掉背景與倒影。自己提供的圖放 `data/face_files/`，寫成 `@../data/face_files/檔名`。改完依序執行 `card_list.py`、`card_faces.py`、`update.py`。

## 卡片清單

`scripts/card_list.py` 裡列出各家現行卡片（官網為準，讀不到清單的銀行用 `data/card_index.json`）。增減卡片後依序執行 `card_list.py`、`card_faces.py`、`update.py`。
清單不會每天自動更新。活動文字要寫出完整卡名才會歸到該卡，「世界卡」「悠遊聯名卡」等通稱不比對。

## 卡面圖來源

`site/cards/` 的圖取自銀行官網，圖案權利屬於各銀行，只作示意。要撤下某家，刪除圖檔並移除 `app.js` 中 `CARD_ART` 的對應項目。

- `esun.webp`：玉山 Unicard，https://www.esunbank.com/zh-tw/personal/credit-card/intro
- `yuanta.webp`：元大鑽金智富卡，https://www.yuantabank.com.tw/bank/creditCard/creditCard/list.do
- `mega.webp`：兆豐世界卡，https://www.megabank.com.tw/personal/credit-card/card/overview/world
- `taishin.webp`：台新卓富無限卡，https://www.taishinbank.com.tw/TSB/personal/credit/intro/overview/cg045/
- `ubot.webp`：聯邦賴點卡，https://card.ubot.com.tw/Card
- `ubot-jcb.webp`：聯邦吉鶴卡，https://card.ubot.com.tw/Card
- `cathay.webp`：國泰 CUBE 卡，由官網主視覺裁切並轉正，https://www.cathay-cube.com.tw/cathaybk/personal/product/credit-card/cards/cube
- `tcb.webp`：合庫御璽商旅卡，https://www.tcb-bank.com.tw/personal-banking/credit-card/intro/overview/profit-visa-card
- `kgi.webp`：凱基現金回饋卡，https://www.kgibank.com.tw/zh-tw/personal/credit-card/list
- `tbb.webp`：臺灣企銀永續生活悠遊鈦金卡，https://www.tbb.com.tw/zh-tw/personal/cards/products/overview
- `land.webp`：土銀 JCB 極緻卡，https://www.landbank.com.tw/Category/Items/銀行卡_
- `hsbc.webp`：滙豐現金回饋御璽卡，https://www.hsbc.com.tw/credit-cards/
- `chb.webp`：彰銀 My購卡，https://www.bankchb.com/frontend/mashup.jsp?funcId=62aed72f16
- `amex.webp`：美國運通簽帳白金卡，https://www.americanexpress.com/zh-tw/credit-cards/all-cards/
- `sinopac.webp`：永豐 DAWHO 現金回饋信用卡，https://bank.sinopac.com/sinopacBT/personal/credit-card/introduction/list.html

華南（官網連線逾時）、台北富邦與星展（拒絕程式讀取）沒有卡面圖，使用網站自己的玻璃卡。

## 滑鼠游標

`scripts/cursor.py` 產生 `site/cursor/` 的游標圖，改造型後手動執行一次，再跑 `build.py`。

## 版本庫

`cache/`（下載暫存）、`dist/`（發布輸出）、`.tools/`（發布工具）不納入版本庫，換電腦後需重新安裝 wrangler 並登入 Cloudflare。每日更新只發布網站，不會自動提交到 GitHub。

`scripts/pages.sh` 把 `dist/` 發布到 GitHub Pages（<https://ychua112.github.io/bankcard/>），每日排程會在 Cloudflare 之後自動執行。
