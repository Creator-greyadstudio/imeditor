---
name: kinetic-word-captions
description: Kinetic word-by-word captions for vertical reels: each word springs in on the beat, one hero word per line lands huge in an accent style with a camera punch-in. Use for podcasts, real estate, coaching and any talking-head or voiceover reel when the user asks for dynamic, animated, word-by-word or kinetic captions.
---

# Kinetic word captions

Words appear exactly as they are spoken: each one springs up out of a soft blur with a small overshoot, stacked in 1-3 word lines in the lower-middle of the frame. One meaning word per line becomes the hero: much larger, in an accent face and colour, with a light sweep across it and a quick camera push on the video. A soft shadow pool behind the text keeps it readable on bright footage.

## Themes (`--theme`)
- `editorial` (default): white Inter Tight 800 + gold *italic serif* hero words. Classy; real estate, luxury, coaching.
- `bold`: condensed Anton caps, yellow hero words. Loud; podcasts, hooks, sports.
- `clean`: Bricolage Grotesque, mint hero words. Modern, techy.
- `sunset`: heavy caps + coral italic serif hero words. Lifestyle, travel.

## Editing captions.json
- Pick hero words (`emph`) that carry the point: numbers, prices, places, the twist word. About one page in two or three.
- 1-3 words per page. Break at phrase ends ("in the first / 10 seconds", not "in the / first 10 seconds").
- `punch: false` turns off the camera push if the footage is already moving.

## How to run it
The engine is shared by all caption-fx skills and lives two folders up from this skill: `E=<this skill's folder>/../../engine`.
Read `$E/WORKFLOW.md` once, then run the steps in order (setup is one-time):

```bash
E="<this skill's folder>/../../engine"; WK=~/reels/<short-name>
bash "$E/setup.sh"                                   # first time only
python3 "$E/prep.py" "<input video>" "$WK"           # add --start/--end to trim, --audio for a voiceover
python3 "$E/transcribe.py" "$WK"                     # then fix misheard words in $WK/words.json
python3 "$E/plan.py" "$WK" --style kinetic [--theme editorial|bold|clean|sunset]
# edit $WK/captions.json (see "Editing" below), then:
python3 "$E/render.py" "$WK" --preview <4-8 times in seconds>   # look at $WK/preview/sheet.jpg
python3 "$E/render.py" "$WK" --out "$WK/final.mp4"
```
Always look at the preview sheet before the full render and fix what looks off. Tell the user where final.mp4 is.
