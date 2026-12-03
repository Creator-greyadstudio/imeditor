# caption-fx workflow (shared by all four skills)

`E` below is this folder (`engine/`, two levels up from any skill's folder). `WK` is a work folder per reel, e.g. `~/reels/<name>`.

## 0. One-time setup
```bash
bash "$E/setup.sh"          # English. For other languages: bash "$E/setup.sh" hi   (or ml, ta, ar, es ...)
```
Free and offline afterwards: ffmpeg, MediaPipe (cut-out + face), sherpa-onnx Parakeet or Omnilingual (word timings), Playwright Chromium (graphics). If `faster-whisper` is installed, transcription uses Whisper instead.

## 1. Prep the clip
```bash
python3 "$E/prep.py" input.mp4 "$WK" [--start 3.2 --end 41] [--audio voiceover.wav] [--zoom 1.1]
```
Face-aware crop to 1080x1920 at 30 fps. Landscape clips are cropped around the speaker; already-vertical clips are just scaled.

## 2. Word timings
```bash
python3 "$E/transcribe.py" "$WK" [--lang en]
```
Read the printed transcript. Fix misheard words directly in `$WK/words.json` (change `w`, keep `s`/`e`). If the user gave a script, use their spelling and casing.

## 3. Cut-out + face track (orbit style only, ~3 s per second of video)
```bash
python3 "$E/track.py" "$WK"
```

## 4. Plan
```bash
python3 "$E/plan.py" "$WK" --style kinetic|glow|orbit|ribbon [--theme NAME] [--name "Ava Cole" --role "Realtor, Austin"]
```
Prints every page with `*emphasis*` words. Then **edit `$WK/captions.json` like an editor would**:
- `pages[].words` are word indexes shown together. Keep 1-4 words, break at natural phrase ends.
- `pages[].emph` holds at most one index per page: the word that carries the meaning (numbers, prices, places, the payoff word). Not every page needs one; one in every 2-3 pages feels premium, every page feels noisy.
- `moments` (orbit): `{"s","e","text","kind":"ring"|"behind"}`. Ring text is 1-2 short words in caps (it repeats around the ring). Aim for one every 4-8 s, 2.5-3.2 s long, on the strongest words. Use "behind" for a giant headline word behind the head.
- `title` (ribbon): name + role tag shown at the start; set to null to skip.
- `punch`: true adds a quick camera push on emphasis words (kinetic) / during ring moments (orbit).

## 5. Check the look, then render
```bash
python3 "$E/render.py" "$WK" --preview 1.2,3.5,6.8,9.1      # a few seconds; writes $WK/preview/sheet.jpg
python3 "$E/render.py" "$WK" --out "$WK/final.mp4" [--grade clean|film|none]
```
Always look at `sheet.jpg` (and one full-size `preview/t*.jpg`) before the full render, and fix anything that is cut off, covers the face, or lands on the wrong word. A 30 s reel renders in about 1.5-2 min on a laptop. Output: H.264 1080x1920 30 fps, AAC 256k, ready for Reels / TikTok / Shorts.

## Rules that make it look premium
- Captions stay inside the safe area (the engine shrinks anything wider than 940 px and sits text above the bottom 22% where the app UI lives).
- Fewer, stronger emphasis words. Never two emphasis words on one page.
- Keep words in sync: if a word lands early or late, fix its `s` in words.json, not the page.
- Don't stack styles. One style per reel; the four skills are designed as complete looks.
