---
name: viral-reel-remix
description: "Rebuild a viral reference reel's editing style around your own video: layouts, colour cards, split screens, caption style, pace, sound effects. Also makes several versions with different hooks for trial reels. Use when someone says edit it like this reel."
---

# Viral Reel Remix

Take a reel that already works, keep its *structure and editing style*, and rebuild it around the user's own recording. Same engine as the reel editor (`reference/engine.md`).

## 0. Talk to the user first
One line: "I'll study the reference reel's edit and rebuild the same style around your video, with your words."
Need: (1) the reference reel as a video file (a phone screen recording is fine) and (2) their own recording. If they have several hook takes plus one main take, edit them as separate pieces (section 6). If they only have the reference, offer to write the script first (keep the structure, write new words in their language).
Tell them once: **"I'll install some free tools in my sandbox. If Claude asks for permission, just approve."**

## 1. Study the reference (write a style sheet)
```bash
S=<this skill folder>/scripts
bash $S/setup.sh <lang of the user's video>
ffmpeg -i ref.mp4 -vf "fps=2,scale=180:-1,tile=10x6" -frames:v 1 ~/edit/ref_sheet.jpg
ffmpeg -i ref.mp4 -vf "select='gt(scene,0.25)',showinfo" -an -f null - 2>&1 | grep -o "pts_time:[0-9.]*"
```
If it has burned-in captions, read them from a strip: `ffmpeg -i ref.mp4 -vf "fps=3,crop=iw*0.8:ih*0.06:iw*0.1:ih*0.415,scale=420:-1,drawtext=text='%{pts\:hms}':x=2:y=2:fontsize=12:fontcolor=red,tile=3x20" caps%02d.jpg` (move the band to where the captions sit).
Write `~/edit/style.md`:
- **Timeline of beats:** time → layout (face full / split screen / full colour card / screen recording) → what's shown → what's said.
- **Palette:** 3–5 colours sampled from frames, text colours, accent.
- **Captions:** position, box or no box, font, case, highlight colour.
- **Type and stickers**, **pace** (shot length, layout changes), **sound** (where accents land; ignore music), **hook on frame 0**.

## 2. Prepare + transcribe the user's video
`prep.py` → `transcribe.py` → fix words → cuts (`keep.json`, `cuts.py apply`) → re-transcribe `voice_cut16.wav` → `subs.txt`/`subs.py`.
- **Mirror check:** selfie cameras often save a mirrored video. Look for text on clothes or posters in a frame. Ask the user once whether to flip it (`ffmpeg -vf hflip`), then do what they say. Many prefer it the way they shot it.
- **Screenshots as proof** (view counts, dashboards): iPhone screenshots arrive as `.heic`; `pip install pillow-heif` and convert to PNG. Crop out anything private.

## 3. Map their words onto the reference structure
Match each beat of the reference to the sentence in the user's video that plays the same role (hook, claim, list, proof, steps, CTA). Keep the reference's order of layouts and its rhythm. Every graphic illustrates the user's words and lands on the spoken word.

## 4. Build in the reference style
- `overlay.html` from `templates/overlay.html`: set `--acc` and card colours to the reference palette. Full colour cards = `card` beats; split screens = `pip.json` `split` state + panel beats; captions = `pill` / `st` / `in` modes.
- **Split-panel style** (dark UI panel on top, face below, boxed mono captions on the seam, lime accent; the "Claude just murdered LinkedIn" look): start from `examples/split-panel-overlay.html`. It has the boxed caption mode with the spoken word highlighted, proof cards with view counters, a heartbeat that flatlines on the hook word, a job grid, a research table, a script typing card, an editor timeline, a camera "REC" card, a comment-box CTA and a full-face ending with a keyword sticker. Its `pip.json`: `"split":[0,860,1080,1060,0,1.0,0,356]` (panel 0–860 px, face below), then switch to `"full"` for the CTA.
- Hook on frame 0, exactly like the reference does it.
- Logos: only for products the video is actually about (simple marks drawn in SVG). Never copy the reference's mascots, characters or the creator's branding.
- Numbers on screen must be the user's real numbers. Label examples as examples.
- Test sheet → look → fix → full render → composite.

## 5. Sound + finish
Put `air`/`pop`/`hit` where the reference puts its accents; keep levels clean (see engine reference). No music. `sfx.py`, `finish.py <name>`, compare `final_sheet.jpg` with `ref_sheet.jpg`. The rhythm should feel the same.

## 6. Several hooks, one body (trial reels)
When the user records 2–3 hook takes and one main take:
1. `bash $S/piece.sh hook1` (and `hook2`, `hook3`, `body`). Each piece gets its own work folder.
2. Run the whole pipeline per piece with `HOME=~/pieces/<name>` in front of every command (prep, transcribe, cuts, subs, render, composite, sfx). One `overlay.html` can serve all pieces: put `{"piece":"hook1"}` in each piece's `overlay_cfg.json` and pick the beats by `CFG.piece` (see the example).
3. Edit the body once. Join: `python3 $S/join.py v1 ~/pieces/hook1/edit ~/pieces/body/edit`, then `HOME=~/pieces/v1 python3 $S/finish.py <name>`.
4. Check the first frame of every version. It must show the hook graphic and a caption, not an empty panel.

## 7. Final message
What you kept from the reference (structure, layouts, caption style), what you changed (your words, your numbers), words you guessed, and **anything the video claims that isn't true or can't be backed up**. Viewers will call it out in the comments.
