#!/usr/bin/env bash
# randeaza _build/fg-model/<lang>.html la scala 2 si micsoreaza cu Lanczos -> <lang>.png / <lang>.jpg (1024x500)
set -e; cd "$(dirname "$0")"; S=/tmp/claude-1000/s/222908796049/scratchpad
CH=$HOME/.cache/ms-playwright/chromium-1134/chrome-linux/chrome
for l in "${@:-ro}"; do
$CH --headless=new --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --virtual-time-budget=15000 --window-size=1024,700 --screenshot=$S/fg-$l.png "http://127.0.0.1:8080/_build/fg-model/$l.html" >/dev/null 2>&1
convert $S/fg-$l.png -crop 2048x1000+0+0 +repage -filter Lanczos -resize 1024x500 -strip $l.png
convert $l.png -quality 96 -sampling-factor 1x1 $l.jpg; done
