#!/usr/bin/env bash
# caption-fx one-time setup. Safe to re-run.   usage: bash setup.sh [lang]
#   lang = en (default, Parakeet speech model) or any other code (multilingual Omnilingual model)
# Everything is free and runs offline after this. Models go to ~/.capfx/models (override with CAPFX_HOME).
set -u
LANG_CODE="${1:-en}"
H="${CAPFX_HOME:-$HOME/.capfx}"; M="$H/models"; mkdir -p "$M"
log(){ echo "[caption-fx] $*"; }
PIP="python3 -m pip install -q"
$PIP numpy opencv-python-headless soundfile sherpa-onnx mediapipe playwright 2>/dev/null \
  || $PIP --break-system-packages numpy opencv-python-headless soundfile sherpa-onnx mediapipe playwright \
  || $PIP --user numpy opencv-python-headless soundfile sherpa-onnx mediapipe playwright
command -v ffmpeg >/dev/null || { log "ffmpeg missing -> installing the pip copy"; $PIP imageio-ffmpeg 2>/dev/null || $PIP --break-system-packages imageio-ffmpeg; }
# Linux containers need EGL for MediaPipe
if [ "$(uname)" = "Linux" ] && ! ldconfig -p 2>/dev/null | grep -q libEGL.so.1; then
  (sudo -n apt-get install -y -q libegl1 libgles2 || apt-get install -y -q libegl1 libgles2) >/dev/null 2>&1 || log "warning: install libegl1 libgles2 for MediaPipe"
fi
# headless Chromium for the graphics
python3 - <<'PY' 2>/dev/null || python3 -m playwright install chromium
from playwright.sync_api import sync_playwright
with sync_playwright() as p: p.chromium.launch().close()
PY
# MediaPipe models (Google, Apache-2.0): person cut-out + face finder
G=https://storage.googleapis.com/mediapipe-models
[ -s "$M/selfie_multiclass.tflite" ] || curl -fsSL -o "$M/selfie_multiclass.tflite" $G/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite
[ -s "$M/selfie_segmenter.tflite" ] || curl -fsSL -o "$M/selfie_segmenter.tflite" $G/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite
[ -s "$M/face_detector.tflite" ] || curl -fsSL -o "$M/face_detector.tflite" $G/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite
# speech-to-text with word timings (sherpa-onnx releases on GitHub)
B=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
if [ "$LANG_CODE" = "en" ]; then
  [ -f "$M/parakeet/tokens.txt" ] || { curl -fsSL $B/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2 | tar xj -C "$M" && mv "$M/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8" "$M/parakeet"; }
else
  [ -f "$M/omni/tokens.txt" ] || { curl -fsSL $B/sherpa-onnx-omnilingual-asr-1600-languages-1B-ctc-int8-2025-11-12.tar.bz2 | tar xj -C "$M" && mv "$M/sherpa-onnx-omnilingual-asr-1600-languages-1B-ctc-int8-2025-11-12" "$M/omni"; }
fi
log "models in $M:"; ls "$M"
log "ready. Optional: pip install faster-whisper (Whisper word timings, any language; transcribe.py prefers it when present)."
