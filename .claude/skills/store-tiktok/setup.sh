#!/usr/bin/env bash
# Installs what the scripts need. Safe to run many times.  usage: bash setup.sh
set -e
python3 -m pip install -q --disable-pip-version-check pillow numpy scipy rembg onnxruntime yt-dlp 2>&1 | grep -v "already satisfied" || true
command -v ffmpeg >/dev/null || { (apt-get install -y ffmpeg >/dev/null 2>&1 || sudo apt-get install -y ffmpeg >/dev/null 2>&1) || echo "!! install ffmpeg"; }
node -e "require('playwright')" 2>/dev/null || echo "!! Playwright not found: store screenshots (shoot.js) need it (npm i playwright && npx playwright install chromium)"
python3 -c "import PIL, numpy, scipy, rembg; print('python deps ok')"
command -v ffmpeg >/dev/null && echo "ffmpeg ok"
