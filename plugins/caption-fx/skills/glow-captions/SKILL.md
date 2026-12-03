---
name: glow-captions
description: Glowing captions for vertical reels: a full line is shown, each word lights up with a neon bloom as it is spoken, and key words get a glowing capsule and a lens-flare streak. Use when the user asks for glow, neon, highlighted, karaoke-style or premium subtitle captions on a talking-head or voiceover reel.
---

# Glow captions

The whole phrase (up to 4 words) fades in softly, dimmed. As each word is spoken it lights up white with a coloured glow and lifts slightly, then settles into a faint afterglow. Key words are set in caps inside a glowing outlined capsule that wipes open, with a horizontal lens-flare streak across it for a moment.

## Themes (`--theme`): glow colour
`ice` (cool blue, default), `ember` (warm amber), `violet`, `lime`, `rose`, `gold`. Match the brand or the footage: warm footage looks best with ember/gold, cool or night footage with ice/violet.

## Editing captions.json
- 2-4 words per page. Capsule words (`emph`) should be short (one word, under ~10 letters) so the capsule stays elegant.
- At most one capsule per page and not on every page.

## How to run it
The engine is shared by all caption-fx skills and lives two folders up from this skill: `E=<this skill's folder>/../../engine`.
Read `$E/WORKFLOW.md` once, then run the steps in order (setup is one-time):

```bash
E="<this skill's folder>/../../engine"; WK=~/reels/<short-name>
bash "$E/setup.sh"                                   # first time only
python3 "$E/prep.py" "<input video>" "$WK"           # add --start/--end to trim, --audio for a voiceover
python3 "$E/transcribe.py" "$WK"                     # then fix misheard words in $WK/words.json
python3 "$E/plan.py" "$WK" --style glow [--theme ice|ember|violet|lime|rose|gold]
# edit $WK/captions.json (see "Editing" below), then:
python3 "$E/render.py" "$WK" --preview <4-8 times in seconds>   # look at $WK/preview/sheet.jpg
python3 "$E/render.py" "$WK" --out "$WK/final.mp4"
```
Always look at the preview sheet before the full render and fix what looks off. Tell the user where final.mp4 is.
