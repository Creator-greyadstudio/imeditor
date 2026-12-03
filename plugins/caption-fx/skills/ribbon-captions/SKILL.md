---
name: ribbon-captions
description: Ribbon talking-head captions: bold tilted tape strips unfurl with each phrase, key words stamp in on a contrasting ribbon, plus an animated name and role tag at the start. Use for talking-head reels (coaches, agents, founders, educators) when the user asks for ribbon, tape, banner, sticker or bold block captions.
---

# Ribbon talking-head captions

Each phrase arrives on a slightly tilted strip of tape with notched ends that wipes open from the left, with a soft drop shadow and a gentle idle wobble. Upcoming words are dimmed until spoken. The key word of a phrase stamps in on its own bigger ribbon in the contrasting colour. A name ribbon and a role ribbon slide in at the top-left for the first few seconds.

## Themes (`--theme`): ribbon A / ribbon B
`lime` (lime + black, default), `violet` (violet + white), `sunset` (orange + cream), `mono` (white + black), `candy` (pink + yellow).

## Editing captions.json
- Ask the user for their name and role/city for the tag (or set `title` to null).
- 2-4 words per page. Pages without an `emph` word are split across two ribbons when long.
- Keep ribbon words punchy; long words make long ribbons that get shrunk.

## How to run it
The engine is shared by all caption-fx skills and lives two folders up from this skill: `E=<this skill's folder>/../../engine`.
Read `$E/WORKFLOW.md` once, then run the steps in order (setup is one-time):

```bash
E="<this skill's folder>/../../engine"; WK=~/reels/<short-name>
bash "$E/setup.sh"                                   # first time only
python3 "$E/prep.py" "<input video>" "$WK"           # add --start/--end to trim, --audio for a voiceover
python3 "$E/transcribe.py" "$WK"                     # then fix misheard words in $WK/words.json
python3 "$E/plan.py" "$WK" --style ribbon [--theme lime|violet|sunset|mono|candy] [--name "Ava Cole" --role "Realtor, Austin TX"]
# edit $WK/captions.json (see "Editing" below), then:
python3 "$E/render.py" "$WK" --preview <4-8 times in seconds>   # look at $WK/preview/sheet.jpg
python3 "$E/render.py" "$WK" --out "$WK/final.mp4"
```
Always look at the preview sheet before the full render and fix what looks off. Tell the user where final.mp4 is.
