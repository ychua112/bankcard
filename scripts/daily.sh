#!/bin/bash
# 每日排程用：抓資料 → 檢查 → 發布到 Cloudflare Pages 與 GitHub Pages。
# 抓取全部失敗（例如剛喚醒還沒連上網路）或發布失敗時，隔 5 分鐘重試，各最多 3 次。
cd "$(dirname "$0")/.." || exit 1
mkdir -p cache
export PATH="$PWD/.tools/node/bin:$PATH" WRANGLER_SEND_METRICS=false WRANGLER_HIDE_BANNER=true CI=1

retry() {
  local n
  for n in 1 2 3; do
    echo "== $(date '+%Y-%m-%d %H:%M:%S') $1 第 $n 次"
    "${@:2}" && return 0
    [ "$n" -lt 3 ] && sleep 300
  done
  return 1
}

main() {
  retry 抓取資料 /usr/bin/python3 scripts/update.py || { echo "結果：抓取失敗，保留舊資料，未發布"; return 1; }
  /usr/bin/python3 -m unittest discover -s tests || { echo "結果：資料檢查未通過，未發布"; return 1; }
  /usr/bin/python3 scripts/build.py || { echo "結果：組成發布檔失敗，未發布"; return 1; }
  # 兩邊各自發布，一邊失敗不影響另一邊
  local bad=""
  retry 發布到Cloudflare .tools/wrangler/node_modules/.bin/wrangler pages deploy dist --project-name bankcard --branch main --commit-dirty=true || bad="$bad Cloudflare"
  retry 發布到GitHub scripts/pages.sh || bad="$bad GitHub"
  [ -z "$bad" ] || { echo "結果：發布失敗：$bad，該處維持舊版"; return 1; }
  echo "結果：完成，兩個網址都已發布 $(date '+%Y-%m-%d %H:%M:%S')"
}
main > cache/update.log 2>&1 < /dev/null
