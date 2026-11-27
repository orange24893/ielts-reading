#!/usr/bin/env bash
# 重建站点并推送到 GitHub Pages（凭据取自 gh 的登录态，不落盘）
set -euo pipefail
cd "$(dirname "$0")"

py -3.11 build.py
git add -A
git commit -m "issue: $(date +%F)" || echo "nothing to commit"
TOKEN=$(gh auth token)
git -c credential.helper= push "https://x-access-token:${TOKEN}@github.com/orange24893/ielts-reading.git" main
echo "pushed -> https://orange24893.github.io/ielts-reading/"
