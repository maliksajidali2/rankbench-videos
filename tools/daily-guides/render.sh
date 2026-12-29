#!/usr/bin/env bash
# render.sh OUT.mp4 [composition.html]  - render film/ with HyperFrames.
# Prefers chrome-headless-shell (fast BeginFrame capture); falls back to system Chrome.
set -euo pipefail
out="$1"; comp="${2:-}"
HF="npx -y hyperframes@0.10.46"
if [ -z "${HYPERFRAMES_BROWSER_PATH:-}" ] && [ ! -f /tmp/chs.path ]; then
  (npx -y @puppeteer/browsers@2 install chrome-headless-shell@stable --path /tmp/chs >/dev/null 2>&1 \
    && find /tmp/chs -name chrome-headless-shell -type f | head -1 > /tmp/chs.path) || echo "" > /tmp/chs.path
fi
fast="${HYPERFRAMES_BROWSER_PATH:-$(cat /tmp/chs.path 2>/dev/null || true)}"
args=(render --fps 30 --quality standard --workers "$(nproc)" -o "$out")
[ -n "$comp" ] && args+=(-c "$comp")
cd "$(dirname "$0")/film"
if [ -n "$fast" ] && HYPERFRAMES_BROWSER_PATH="$fast" $HF "${args[@]}"; then exit 0; fi
echo "Falling back to system Chrome"
$HF "${args[@]}"
