#!/bin/bash
# 把 dist/ 發布到 GitHub Pages（gh-pages 分支，每次只留最新一版）。先跑 build.py 再執行。
set -euo pipefail
cd "$(dirname "$0")/.."
test -f dist/index.html
export GIT_TERMINAL_PROMPT=0 GIT_DIR="$PWD/.git" GIT_INDEX_FILE="$PWD/.git/pages-index"
rm -f "$GIT_INDEX_FILE"
git --work-tree=dist add -A .
git update-index --add --cacheinfo "100644,$(git hash-object -w --stdin </dev/null),.nojekyll"
export GIT_AUTHOR_NAME=bankcard GIT_AUTHOR_EMAIL=bankcard@users.noreply.localhost GIT_COMMITTER_NAME=bankcard GIT_COMMITTER_EMAIL=bankcard@users.noreply.localhost
commit=$(git commit-tree "$(git write-tree)" -m "網站 $(date +%F)")
git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=60 push -q --force origin "$commit:refs/heads/gh-pages"
rm -f "$GIT_INDEX_FILE"
echo "gh-pages $commit"
