---
name: orbit-text-3d
description: 3D text that orbits around the speaker: a ring of words spins around the head, passing behind them and in front of them, plus giant headline words placed behind the speaker. Uses a free person cut-out so text really goes behind the person. Use when the user asks for 3D text, text around or behind the speaker, orbiting or wrapping text on a reel.
---

# 3D text orbiting the speaker

At the strongest moments a ring of text wraps around the speaker's head in real 3D: it unwinds in with a spin, keeps turning slowly, the far side passes behind the head and hair (person cut-out), the near side passes in front of the chin, and it bursts out at the end. The ring follows the face as the speaker moves. Some moments use a giant headline word placed behind the head instead. Between moments, clean glowing word captions run at the bottom.

## Themes (`--theme`)
`chrome` (white + ice blue, default), `gold`, `neon` (mint), `fire` (orange-red), `violet`.

## Editing captions.json
- `moments`: the showpieces. `text` = 1-2 short words in caps (they repeat around the ring with a dot separator). 2.5-3.2 s each, at least ~4 s apart, timed to start on the word (`s` ~ the word's start time).
- `kind: "ring"` for the orbit, `"behind"` for the headline behind the head. Mix them: e.g. ring, ring, behind.
- Works best when the speaker's head and shoulders are in frame with some space around them. If the face is very close to the camera, use fewer, shorter ring words.
- Requires `track.py` (cut-out + face). Rerun it if you re-prep the clip.

## How to run it
The engine is shared by all caption-fx skills and lives two folders up from this skill: `E=<this skill's folder>/../../engine`.
Read `$E/WORKFLOW.md` once, then run the steps in order (setup is one-time):

```bash
E="<this skill's folder>/../../engine"; WK=~/reels/<short-name>
bash "$E/setup.sh"                                   # first time only
python3 "$E/prep.py" "<input video>" "$WK"           # add --start/--end to trim, --audio for a voiceover
python3 "$E/transcribe.py" "$WK"                     # then fix misheard words in $WK/words.json
python3 "$E/track.py" "$WK"                          # speaker cut-out + face track
python3 "$E/plan.py" "$WK" --style orbit [--theme chrome|gold|neon|fire|violet] [--moments N]
# edit $WK/captions.json (see "Editing" below), then:
python3 "$E/render.py" "$WK" --preview <4-8 times in seconds>   # look at $WK/preview/sheet.jpg
python3 "$E/render.py" "$WK" --out "$WK/final.mp4"
```
Always look at the preview sheet before the full render and fix what looks off. Tell the user where final.mp4 is.
