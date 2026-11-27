#!/usr/bin/env bash
# 重建站点并推送到 GitHub Pages（凭据取自 gh 的登录态，不落盘）
set -euo pipefail
cd "$(dirname "$0")"

py -3.11 build.py
py -3.11 publish.py "${1:-site update}"
echo "done -> https://orange24893.github.io/ielts-reading/"
