#!/usr/bin/env bash
# 制作環境のセットアップ（新しいマシン／クラウドセッションで最初に一度）。課金は発生しない。
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1/6 Hypit スキル（グローバル）"
npx -y skills add hypit-ai/hypit -g -y >/dev/null 2>&1 && echo "ok" || echo "skip（ネットワークを確認。手動: npx skills add hypit-ai/hypit -g）"

echo "== 2/6 npm 依存（Hypit 本体・フォント）"
npm ci --no-audit --no-fund

echo "== 3/6 Python 依存"
python3 -c "import yaml, PIL" 2>/dev/null || python3 -m pip install -q -r requirements.txt

echo "== 4/6 ffmpeg / ffprobe"
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null && echo "ok" || {
  echo "ffmpeg が見つかりません。macOS: brew install ffmpeg / Ubuntu: sudo apt-get install -y ffmpeg"; exit 1; }

echo "== 5/6 Runtime Profile とレンダリング用ブラウザ"
H="npm exec --no -- hypit"
[ -f hypit.runtime.json ] || $H runtime init
$H runtime use hypit.runtime.json >/dev/null
$H programs prepare --endpoint html.local
$H capture install-browser

echo "== 6/6 診断"
$H doctor || true
echo
echo "完了。無料の動作確認: python3 tools/ep.py animatic 00-trailer --fast"
echo "HypiHub ログイン（有料生成に必要）: npm exec --no -- hypit auth login hypihub.default"
