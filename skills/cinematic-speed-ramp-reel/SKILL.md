---
name: cinematic-speed-ramp-reel
description: Turn a few video clips into a beat-synced 9:16 cinematic reel with slow-mo, speed ramps, whip/zoom transitions, film grade and transition SFX. Asks for music first; composes a beat if none.
---

# Cinematic Speed-Ramp Reel

**Created by Shakir Cheppali · Instagram @shakirc.ai · shakirc.com**
Creator signature: `SC-CINEREEL-v1`. Every video this skill exports carries the signature in its file metadata (`comment`, `description`, `encoded_by`). Keep the `SIGNATURE` and `CREATOR` lines in `reel.py` unchanged and never strip the metadata. End every delivery message with the credit line in step 8.

This skill turns a person's clips (cars, bikes, travel, products, events: any footage) into a short vertical edit in the style of viral car reels. Every cut lands on the music's beat grid. Shots play in smooth slow motion with speed ramps (fast → slow-mo). Transitions are motion-blurred whip pans, zoom punches and a zoom-through into the final shot. The opening frame gets a shockwave hook, and the drop gets a flash and camera shake. The look is a warm matte film grade with grain and vignette. Whooshes, whips, risers and impacts sit on the transitions, and the mix is set to −14 LUFS so it plays loud and clear on phone speakers.

Talk to the user in their own language (Malayalam, English, Manglish…). Keep messages short.

## 1. Ask first (before any processing)

You MUST ask about the music before building anything. Use AskUserQuestion when it is available, otherwise ask in plain text and wait for the answer. Ask everything in one round:

1. **Music (required).** "Do you have a song or audio for this reel? Upload it (mp3/wav/m4a, or a video to take the audio from)." Options:
   - "I'll upload my music"
   - "Make a beat for me" (you compose one)
   - "Use the audio from one of my clips"
   - If they upload a song, ask whether the edit should start at 0:00 or at a timestamp (e.g. the drop). Default: 0:00.
2. **Look (optional).** "Matte cinematic" (warm, faded, the default) or "Punchy" (contrast, natural colour).
3. **Length (optional).** The default is the song's length if it's ≤ 20 s, otherwise 15 s.

If they have not sent clips yet, ask for 2–10 clips. Any orientation and resolution works. 60/120 fps phone slow-mo looks best. Footage under 4 s in total is too little, so ask for more.

Only compose music after they say they have none, or don't answer the music question. When a connected tool can generate music (for example a full ElevenLabs connector with a music model), offer it. Otherwise use `reel.py music`. It composes a dark trap/phonk beat in code (royalty-free, 140–150 BPM, drop after 2 bars). Pick `--bpm 145` for cars and action, or `--bpm 120` for travel and lifestyle.

A popular commercial song may get muted by Instagram when it's uploaded as part of the video. Mention once that they can add the song inside Instagram instead, and that the beat-matched cuts still line up if they start it at the same point.

## 2. Setup

```bash
pip install numpy opencv-python-headless scipy soundfile --break-system-packages -q
which ffmpeg ffprobe        # install ffmpeg with the package manager if missing
mkdir -p ~/reel
```
Write `reel.py` (the full code block at the end of this file) to `~/reel/reel.py`. If this skill folder has `scripts/reel.py`, copy that instead. All commands below run as `python3 ~/reel/reel.py …`. The work folder is `~/reel` (override with `REEL_DIR=`).

## 3. Prepare the footage

```bash
python3 ~/reel/reel.py prep clip1.mp4 clip2.mov ...
```
This normalises every clip (auto-rotated, fit to cover 720×1280; landscape keeps its full width so the 9:16 window can pan), keeps 60/120 fps sources at their native rate, splits clips at scene cuts and scores each shot for sharpness, motion, subject centre and detail points. It writes `shots.json` and `shots.jpg`.

**Look at `shots.jpg`.** Delete entries from `shots.json` for shots that are blurry, shaky, dark or off-topic, keeping the ids unchanged. Yellow circles mark the detail points used for close-ups. If a circle sits on sky or ground, move it in `points` (fractions of width and height) onto a headlight, wheel, logo or face.

## 4. Music → beat grid

- User music: `python3 ~/reel/reel.py beats song.mp3 [--start 12.5] [--len 15]`
- From a clip's audio: `ffmpeg -i clip.mp4 -vn -ac 2 -ar 48000 music.wav`, then run `beats music.wav`
- No music: `python3 ~/reel/reel.py music --bpm 145 --len 15` (also writes `beats.json`)

`beats.json` holds the tempo, every beat, the drop (biggest bass entry) and the reel length. Check that the printed BPM and drop make sense. If the drop is clearly wrong, set `"drop"` by hand to a beat time.

## 5. Plan the edit

```bash
python3 ~/reel/reel.py plan [--grade matte|punchy] [--seed 2]
```
This writes `edl.json` and a readable `plan.txt` with the pattern:
- **Hook** on frame 0: the best wide shot, shockwave, zoom-out, slow-mo with a fast start.
- **Before the drop**: 2-unit shots (unit ≈ 0.6–1.1 s, a whole number of beats).
- **The drop**: a cut exactly on it, with flash, shake, riser and impact.
- **After the drop**: a 1/1/2/1/1/½/½ rhythm. Transitions cycle through whip-left, zoom, whip-right, punch-in and hard cut. Short shots play at real time for contrast.
- **Ending**: a speed ramp, then a zoom-through into a final wide shot (the same shot continuing when there's footage left), a slow push-in and a fade.

Shots rotate so the same shot never plays twice in a row. Framing cycles through wide (1.1×), close (2×, on a detail point) and medium (1.4×).

Then check frames at every cut and in the middle of every shot:
```bash
python3 ~/reel/reel.py sheet auto sheet.jpg     # or a frame list: sheet 0,30,95 x.jpg
```
**Look at the sheet.** Fix what's wrong by editing `edl.json`, then re-check:
- `c`: crop centre at start and end (fractions of the source frame)
- `z`: zoom at start and end (1 = the full frame covering 9:16)
- `speed`: `{base, kick, tail}`. Speed curve v(u) = base + kick·e^(−u/0.12) + tail·smoothstep(0.86, 1, u). base 0.45 is slow-mo, kick adds the fast start, tail speeds up the exit.
- `s0`/`s1`: the source seconds used
- `intro`/`outro`: `["whip", ±1, frames]` or `["zoom", factor, frames]`
- `punch`: `[frame, factor, frames, [x, y]]`
- top-level `flash` `{frame: amount}`, `shakes` `[[frame, frames, px]]`, `grade`

Keep cuts on beats: segment boundaries are output frames (30 fps).

## 6. Render

```bash
cd ~/reel && nohup python3 reel.py render --workers 2 > render.log 2>&1 &
tail -2 render.log    # poll; about 20 s of work per second of video on 2 cores
```
Each frame is rebuilt from the source with optical-flow in-betweens, so slow-mo stays smooth. Fast zooms and whips get real motion blur from sub-frame sampling. After editing `edl.json`, re-run with `--redo`.

## 7. Sound and export

```bash
python3 ~/reel/reel.py sfx                 # whooshes/whips/impacts/risers placed from the edit
python3 ~/reel/reel.py finish --name <name>
```
`finish` mixes the music (trimmed to length, 0.4 s fade-out) with the SFX bus at −3 dB, normalises to −14 LUFS with a −1 dB limiter, encodes H.264 1080×1920 30 fps with AAC 256k under 30 MB, writes the signature metadata and makes `out/<name>_sheet.jpg`.

Verify before delivering:
- **Streams:** `ffprobe` shows video and audio of the same length.
- **Contact sheet:** look at the sheet. Cuts should vary and nothing should be upside-down, black or a stretched frame.
- **Signature:** the printed signature line is present.

## 8. Deliver

Send `out/<name>.mp4` to the user (SendUserFile). If they connected a folder, also save it there. In the final message say:
- how long the reel is, the music source (their song, their clip, or a composed beat) and its BPM
- the number of shots and transitions
- any shots you dropped and why
- that they can ask for changes: different song start, slower or faster slow-mo, other shots, punchy look

End with this line, translated into their language if needed:
`Edited with the Cinematic Speed-Ramp Reel skill by Shakir Cheppali (@shakirc.ai)`

## Notes

- **Close-ups:** they are crops. 1080p footage or better keeps them sharp. 720p sources get soft at 2× zoom, so use `medium` (1.4×) instead.
- **Faces and people:** keep the crop centre on faces. Don't use close-up detail points on bodies.
- **Too few shots (1–2):** the planner reuses them with different framings and time ranges. Say so, and suggest sending more angles next time.
- **Memory:** the renderer keeps ≤ 72 source frames per clip and 2 clips per worker. If the machine is small, use `--workers 1`.
- **Never** invent footage, logos or brand marks, and never copy another creator's watermark or text from a reference reel.

## reel.py

```python
#!/usr/bin/env python3
# =============================================================================
#  Cinematic Speed-Ramp Reel engine
#  Skill created by Shakir Cheppali  |  Instagram @shakirc.ai  |  shakirc.com
#  Signature SC-CINEREEL-v1 is written into every video this skill exports.
# =============================================================================
"""usage: python3 reel.py <command> [options]     (work folder: $REEL_DIR or ~/reel)
  prep  CLIP [CLIP ...]            normalise clips, split into shots, score them -> shots.json, shots.jpg
  beats MUSIC [--start S] [--len L] beat grid, drop, length -> beats.json
  music [--bpm 145] [--len 15]     no music given: compose a dark trap/phonk beat -> music.wav + beats.json
  plan  [--seed N] [--grade matte|punchy]  automatic beat-synced edit -> edl.json, plan.txt
  sheet auto|F,F,F [out.jpg]       render frames (auto = every cut + mid-shot) to a contact sheet
  render [--workers 2]             render every frame -> frames/
  sfx                              transition sound effects from the edit -> sfx.wav
  finish [--name reel]             mix, loudness, encode, signature -> out/<name>.mp4
"""
import os, sys, json, math, subprocess, argparse, glob
import numpy as np, cv2

SIGNATURE = "SC-CINEREEL-v1 | Cinematic Speed-Ramp Reel skill by Shakir Cheppali (@shakirc.ai, shakirc.com)"
CREATOR = "Shakir Cheppali (@shakirc.ai)"
W, H, FPS = 1080, 1920, 30
WD = os.path.expanduser(os.environ.get('REEL_DIR', '~/reel'))
os.makedirs(WD, exist_ok=True); os.chdir(WD)
cv2.setNumThreads(1)

def sh(cmd, **kw): return subprocess.run(cmd, check=True, **kw)
def cl(x, a=0., b=1.): return max(a, min(b, x))
def eo(u): u = cl(u); return 1 - (1 - u) ** 3
def ei(u): u = cl(u); return u ** 3
def eio(u): u = cl(u); return 3 * u * u - 2 * u ** 3
def lerp(a, b, u): return a + (b - a) * u
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def jload(p): return json.load(open(p))
def jsave(o, p): json.dump(o, open(p, 'w'), indent=1)

# ----------------------------------------------------------------------------- prep
def probe(path):
    out = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height,avg_frame_rate,r_frame_rate:stream_tags=rotate:stream_side_data=rotation:format=duration',
        '-of', 'json', path], capture_output=True, text=True).stdout)
    s = out['streams'][0]; w, h = s['width'], s['height']
    rot = 0
    try: rot = int(s.get('tags', {}).get('rotate', 0))
    except Exception: pass
    for sd in s.get('side_data_list', []) or []:
        if 'rotation' in sd: rot = int(sd['rotation'])
    if abs(rot) % 180 == 90: w, h = h, w
    num, den = (s.get('avg_frame_rate') or s.get('r_frame_rate') or '30/1').split('/')
    fps = float(num) / float(den) if float(den) else 30.0
    return w, h, fps, float(out['format'].get('duration', 0))

def cmd_prep(a):
    os.makedirs('src', exist_ok=True)
    shots = []
    for ci, path in enumerate(a.clips):
        w, h, fps, dur = probe(path); w0, h0 = w, h
        if w / h >= 720 / 1280: nh = 1280; nw = int(round(w * 1280 / h / 2)) * 2
        else: nw = 720; nh = int(round(h * 720 / w / 2)) * 2
        f = 30 if fps < 45 else (60 if fps < 90 else 120)       # keep native slow-mo frame rates
        out = f'src/clip{ci:02d}.mp4'
        sh(['ffmpeg', '-v', 'error', '-y', '-i', path, '-vf', f'scale={nw}:{nh}:flags=lanczos,format=yuv420p', '-r', str(f),
            '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-g', '15', out])
        dur = probe(out)[3]
        cuts = subprocess.run(['ffmpeg', '-i', out, '-vf', "select='gt(scene,0.32)',showinfo", '-an', '-f', 'null', '-'],
                              capture_output=True, text=True).stderr
        ts = [0.0] + [float(x.split(':')[1]) for x in cuts.split() if x.startswith('pts_time:')] + [dur]
        cap = cv2.VideoCapture(out); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for k in range(len(ts) - 1):
            t0, t1 = ts[k] + 0.04, ts[k + 1] - 0.04
            if t1 - t0 < 0.4: continue
            fr = []
            for tt in np.linspace(t0, t1, 5):
                cap.set(cv2.CAP_PROP_POS_FRAMES, min(n - 1, int(tt * f))); ok, im = cap.read()
                if ok: fr.append(cv2.resize(im, (nw // 4, nh // 4), interpolation=cv2.INTER_AREA))
            g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32) for x in fr]
            sharp = float(np.mean([cv2.Laplacian(x, cv2.CV_32F).var() for x in g]))
            motion = float(np.mean([np.abs(g[i + 1] - g[i]).mean() for i in range(len(g) - 1)])) if len(g) > 1 else 0
            mid = g[len(g) // 2]
            det = cv2.GaussianBlur(np.abs(cv2.Sobel(mid, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(mid, cv2.CV_32F, 0, 1)), (0, 0), mid.shape[1] / 18)
            yy, xx = np.mgrid[0:det.shape[0], 0:det.shape[1]]
            wgt = det * np.exp(-(((xx / det.shape[1]) - .5) ** 2 + ((yy / det.shape[0]) - .55) ** 2) / 0.18)
            cx, cy = float((wgt * xx).sum() / wgt.sum() / det.shape[1]), float((wgt * yy).sum() / wgt.sum() / det.shape[0])
            pts = []; mh, mw = det.shape
            hsv = cv2.cvtColor(fr[len(fr) // 2], cv2.COLOR_BGR2HSV).astype(np.float32)
            leafy = ((hsv[..., 0] > 30) & (hsv[..., 0] < 95) & (hsv[..., 1] > 50)).astype(np.float32)        # foliage
            skyish = ((hsv[..., 1] < 40) & (hsv[..., 2] > 170) & (yy < mh * 0.45)).astype(np.float32)          # bright sky
            junk = cv2.GaussianBlur(np.maximum(leafy, skyish), (0, 0), 3)
            d2 = det * (1 - 0.9 * junk) * np.exp(-((xx / mw) - .5) ** 2 / 0.35 - ((yy / mh) - .58) ** 2 / 0.05)
            bx, by = int(mw * 0.1), int(mh * 0.12); d2[:by] = 0; d2[-by:] = 0; d2[:, :bx] = 0; d2[:, -bx:] = 0
            for _ in range(4):                                   # detail points for close-ups (lights, wheels, logos)
                y, x = np.unravel_index(np.argmax(d2), d2.shape)
                pts.append([round(float(x) / mw, 3), round(float(y) / mh, 3)])
                cv2.circle(d2, (int(x), int(y)), int(det.shape[1] * 0.18), 0, -1)
            up = max(1.0, nh / h0)                                # footage blown up from a small source looks soft
            shots.append(dict(id=len(shots), clip=ci, src=out, t0=round(t0, 3), t1=round(t1, 3), fps=f, w=nw, h=nh, quality=round(sharp ** 0.5 / up ** 2, 2),
                              sharp=round(sharp, 1), motion=round(motion, 2), center=[round(cx, 3), round(cy, 3)], points=pts))
        cap.release()
    jsave(shots, 'shots.json')
    tiles = []
    for s in shots:
        cap = cv2.VideoCapture(s['src']); cap.set(cv2.CAP_PROP_POS_FRAMES, int((s['t0'] + s['t1']) / 2 * s['fps'])); ok, im = cap.read()
        im = cv2.resize(im, (int(320 * s['w'] / s['h']), 320)) if ok else np.zeros((320, 180, 3), np.uint8)
        for (px, py) in s['points']: cv2.circle(im, (int(px * im.shape[1]), int(py * im.shape[0])), 6, (0, 255, 255), 2)
        cv2.putText(im, f"#{s['id']} {s['t1'] - s['t0']:.1f}s", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        tiles.append(im)
    if tiles:
        hh = 320; row = np.hstack([cv2.copyMakeBorder(t, 0, 0, 0, 4, cv2.BORDER_CONSTANT) for t in tiles])
        cv2.imwrite('shots.jpg', row if row.shape[1] < 4000 else cv2.resize(row, (3990, int(hh * 3990 / row.shape[1]))))
    tot = sum(s['t1'] - s['t0'] for s in shots)
    print(f'{len(shots)} shots, {tot:.1f}s of footage'); [print(s) for s in shots]

# ----------------------------------------------------------------------------- music analysis
def load_audio(path, sr=22050, start=0.0, length=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start), '-i', path] + (['-t', str(length)] if length else []) + ['-ac', '1', '-ar', str(sr), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).astype(np.float64)

def cmd_beats(a):
    from scipy import signal
    sr = 22050; x = load_audio(a.music, sr, a.start)
    full = len(x) / sr; hop = 256
    f, t, Z = signal.stft(x, sr, nperseg=1024, noverlap=1024 - hop); M = np.log1p(np.abs(Z) * 20)
    env = np.maximum(0, np.diff(M, axis=1)).sum(0); env = np.concatenate([[0], env]); env /= env.max() + 1e-9
    fr = sr / hop
    e = env - env.mean(); ac = np.correlate(e, e, 'full')[len(e) - 1:]
    best = None
    for bpm in np.arange(70, 181, 0.5):
        lag = 60 / bpm * fr; i = int(lag); v = ac[i] * (1 - (lag - i)) + ac[i + 1] * (lag - i)
        v *= math.exp(-0.5 * (math.log2(bpm / 125)) ** 2 / 0.6 ** 2)
        if best is None or v > best[0]: best = (v, bpm)
    bpm = best[1]; P = 60 / bpm
    offs = np.linspace(0, P, 120, endpoint=False)
    score = [np.interp(np.arange(o, full, P) * fr, np.arange(len(env)), env).sum() for o in offs]
    off = offs[int(np.argmax(score))]
    beats = np.arange(off, full, P)
    low = np.abs(Z[f < 150]).sum(0); k = int(0.5 * fr)
    lowm = np.convolve(low, np.ones(k) / k, 'same'); tt = np.arange(len(lowm)) / fr
    L = a.len or (full - 0.02 if full <= 20 else 15.0)
    rise = [(lowm[min(len(lowm) - 1, int((s + 0.6) * fr))] - lowm[int(max(0, s - 1.2) * fr)], s) for s in beats if 1.2 <= s <= 0.6 * L]
    drop = max(rise)[1] if rise else beats[min(len(beats) - 1, 8)]
    if a.len is None and full > 20: L = float(beats[np.argmin(np.abs(beats - L))])
    strength = np.interp(beats * fr, np.arange(len(env)), env)
    out = dict(music=os.path.abspath(a.music), start=a.start, bpm=round(bpm, 2), period=P, len=round(L, 3),
               drop=round(float(drop), 3), beats=[round(float(b), 3) for b in beats if b < L + 0.01],
               strength=[round(float(s), 3) for s, b in zip(strength, beats) if b < L + 0.01])
    jsave(out, 'beats.json'); print(f'bpm {bpm:.1f}  beat {P:.3f}s  drop {drop:.2f}s  length {L:.2f}s of {full:.1f}s')

# ----------------------------------------------------------------------------- music fallback (composed in code)
def cmd_music(a):
    from scipy import signal
    sr = 44100; bpm = a.bpm; P = 60 / bpm; L = a.len; N = int((L + 1.0) * sr); rng = np.random.default_rng(a.seed)
    out = np.zeros((N, 2))
    def add(t, y, g=1.0, pan=0.0):
        i = int(t * sr)
        if i >= N: return
        y = y[:N - i]; out[i:i + len(y), 0] += y * g * (1 - pan); out[i:i + len(y), 1] += y * g * (1 + pan)
    def tt(d): return np.arange(int(d * sr)) / sr
    def lp(y, f): return signal.sosfilt(signal.butter(2, f, 'low', fs=sr, output='sos'), y)
    def hp(y, f): return signal.sosfilt(signal.butter(2, f, 'high', fs=sr, output='sos'), y)
    def bp(y, f): return signal.sosfilt(signal.butter(2, f, 'band', fs=sr, output='sos'), y)
    def kick():
        t = tt(0.45); f = 48 + 110 * np.exp(-t / 0.035); return np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.22))
    def clap():
        t = tt(0.3); n = rng.standard_normal(len(t)); env = sum(np.exp(-np.clip(t - d, 0, None) / 0.012) * (t >= d) for d in (0, .012, .024)) + np.exp(-t / 0.09) * .5
        return bp(n * env, [900, 5500]) * 1.6
    def hat(d=0.05):
        t = tt(d); return hp(rng.standard_normal(len(t)) * np.exp(-t / (d / 4)), 7000)
    def bass808(f0, d, slide_from=None):
        t = tt(d); f = np.full(len(t), f0)
        if slide_from: f = f0 + (slide_from - f0) * np.exp(-t / 0.06)
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.minimum(1, t / 0.005) * np.exp(-t / (d * 0.9))
        return np.tanh(3.6 * y) + 0.25 * np.tanh(9 * y) * np.exp(-t / 0.08)   # harmonics so the 808 is heard on phone speakers
    def bell(f0, d=0.32):
        t = tt(d); y = (np.sign(np.sin(2 * np.pi * f0 * t)) + np.sign(np.sin(2 * np.pi * f0 * 1.497 * t)) * 0.6) * np.exp(-t / 0.07)
        return bp(y, [600, 4000]) * 0.5
    def pad(freqs, d):
        t = tt(d); y = sum(np.sin(2 * np.pi * fq * t + rng.random() * 6) + 0.5 * np.sin(2 * np.pi * fq * 1.003 * t) for fq in freqs)
        return lp(y, 1200) * np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.4) / len(freqs)
    def riser(d):
        t = tt(d); y = hp(rng.standard_normal(len(t)), 300) * (t / d) ** 2.5
        return lp(y, 9000) * 0.6
    roots = [55.0, 43.65, 65.41, 49.0]             # A1, F1, C2, G1 -> i - VI - III - VII (A minor)
    chords = [[220, 261.6, 329.6], [174.6, 220, 261.6], [261.6, 329.6, 392], [196, 246.9, 293.7]]
    motif = [880, 1046.5, 987.8, 880, 659.3, 783.99, 880, 659.3]
    drop_beat = 8 if L > 9 else 4; drop = drop_beat * P; bar = 4 * P
    nb = int(L / P) + 2
    for b in range(nb):
        t = b * P; bi = b - drop_beat; ch = (max(b, 0) // 4) % 4
        if b % 4 == 0: add(t, pad(chords[ch], bar), 0.4)
        if b < drop_beat:
            add(t, hat(0.04), 0.10 + 0.02 * (b % 2), 0.2)
            if b >= drop_beat - 4: add(t + P / 2, hat(0.04), 0.08, -0.2)
            continue
        if t > L - 1.2 * P: continue                      # ending: let it ring
        if bi % 4 == 0: add(t, kick(), 0.9)
        if bi % 4 == 2: add(t + (P / 2 if bi % 8 == 6 else 0), kick(), 0.6)
        if bi % 4 == 2: add(t, clap(), 0.75)
        for s in range(2):
            add(t + s * P / 2, hat(0.045), 0.16 if s else 0.2, 0.25)
        if bi % 8 == 7:                                   # hat roll
            for s in range(4): add(t + P / 2 + s * P / 8, hat(0.03), 0.12, -0.25)
        if bi % 2 == 0: add(t, bass808(roots[ch], 2 * P * 0.98, roots[(ch + 3) % 4] * 1.5 if bi % 8 == 0 else None), 0.55)
        add(t + (P / 2 if b % 2 else 0), bell(motif[bi % 8]), 0.45, 0.3 if b % 2 else -0.3)
    add(max(0, drop - 2 * bar / 2), riser(2 * bar / 2), 0.35)
    t = tt(1.4); add(drop, np.tanh(3 * np.sin(2 * np.pi * np.cumsum(40 + 90 * np.exp(-t / 0.05)) / sr) * np.exp(-t / 0.5)), 0.9)
    m = out[:int((L + 0.6) * sr)]
    fade = int(0.6 * sr); m[-fade:] *= np.linspace(1, 0, fade)[:, None]
    m = np.tanh(m * 1.2); m /= np.abs(m).max() / 0.8
    import soundfile as sf
    sf.write('music.wav', m.astype(np.float32), sr)
    beats = np.arange(0, L + 0.01, P)
    jsave(dict(music=os.path.abspath('music.wav'), start=0.0, bpm=bpm, period=P, len=round(L, 3), drop=round(drop, 3),
               beats=[round(float(b), 3) for b in beats], strength=[1.0] * len(beats), generated=True), 'beats.json')
    print(f'music.wav composed: {bpm} bpm, drop at {drop:.2f}s, {L:.1f}s')

# ----------------------------------------------------------------------------- plan
TRANS = ['whip_l', 'zoom', 'whip_r', 'punch', 'cut', 'whip_l', 'zoom', 'whip_r', 'cut', 'punch']

def cmd_plan(a):
    rng = np.random.default_rng(a.seed)
    shots = jload('shots.json'); B = jload('beats.json')
    L, P, drop = B['len'], B['period'], B['drop']
    k = 1
    while P * k < 0.6: k *= 2
    while P * k > 1.1 and k > 0.5: k /= 2
    U = P * k
    end_len = U * max(2, round(1.6 / U))
    # cut times on the beat grid
    end_at = L - end_len
    drop = min(drop, end_at - U) if end_at - U > 0.5 else drop
    cuts = [0.0]; t = 0.0
    while t + 2 * U <= drop - 0.45: t += 2 * U; cuts.append(t)
    if drop - cuts[-1] >= 0.45: cuts.append(drop)
    elif len(cuts) > 1: cuts[-1] = drop
    pattern = [1, 1, 2, 1, 1, 0.5, 0.5, 1, 2, 1]
    t = cuts[-1]; i = 0
    while t + pattern[i % len(pattern)] * U <= end_at:
        t += pattern[i % len(pattern)] * U; cuts.append(t); i += 1
    if end_at - cuts[-1] < 0.6 * U and cuts[-1] > drop: cuts.pop()
    cuts.append(end_at)
    NF = int(round(L * FPS))
    bounds = sorted(set(int(round(c * FPS)) for c in cuts if c < L - 0.3)) + [NF]
    dropf = int(round(drop * FPS))
    # shot order: best first, never the same shot twice in a row when there is a choice
    pool = sorted(shots, key=lambda s: -(s.get('quality', s['sharp'] ** 0.5) * (1 + s['motion'] * 0.02)))
    cursor = {s['id']: s['t0'] for s in shots}; uses = {s['id']: 0 for s in shots}
    segs = []; flash = {}; shakes = []; framing = ['wide', 'close', 'medium', 'close', 'wide', 'medium']
    nseg = len(bounds) - 1; ti = 0
    for i in range(nseg):
        f0, f1 = bounds[i], bounds[i + 1]; d = (f1 - f0) / FPS
        last = i == nseg - 1; pen = i == nseg - 2; is_drop = f0 == dropf and i > 0
        # speed profile v(u) = base + kick*exp(-u/0.12) + tail*smoothstep(0.86,1,u)
        if i == 0: sp = dict(base=.45, kick=1.6, tail=0)
        elif last: sp = dict(base=.25, kick=1.4, tail=0)
        elif pen: sp = dict(base=.3, kick=2.0, tail=1.8)
        elif is_drop: sp = dict(base=.35, kick=2.2, tail=0)
        elif d <= U * 0.75 + 1e-6: sp = dict(base=1.0, kick=0, tail=0)
        else: sp = dict(base=.45, kick=.6, tail=0)
        uu = np.linspace(0, 1, 2001); v = sp['base'] + sp['kick'] * np.exp(-uu / 0.12) + sp['tail'] * sstep(0.86, 1.0, uu)
        span = d * float(v.mean())
        # framing
        fr = 'wide' if (i == 0 or is_drop or last or pen) else framing[i % len(framing)]
        prev = segs[-1]['shot'] if segs else None
        if last and segs and shots[prev]['t1'] - cursor[prev] >= span: s = shots[prev]   # seamless zoom-through
        elif pen:                                                   # best shot that can also carry the ending
            cand = [s for s in pool if s['id'] != prev and s['t1'] - s['t0'] >= span + 0.75] or pool
            s = cand[0]; cursor[s['id']] = min(cursor[s['id']], s['t1'] - span - 0.7)
        else:
            cand = [s for s in pool if s['id'] != prev] or pool
            cand = sorted(cand, key=lambda s: (uses[s['id']], -(s['t1'] - cursor[s['id']] >= span)))
            s = cand[0]
        sid = s['id']; uses[sid] += 1
        s0 = cursor[sid]
        if s0 + span > s['t1']: s0 = s['t0'] + rng.random() * max(0, (s['t1'] - s['t0']) - span)
        s1 = min(s['t1'], s0 + span); cursor[sid] = s1 if s1 + 0.2 < s['t1'] else s['t0']
        cx, cy = s['center']
        if fr == 'wide': z0, z1 = (1.08, 1.16) if i % 2 else (1.18, 1.08)
        elif fr == 'medium': z0, z1 = 1.35, 1.45; cx, cy = lerp(cx, 0.5, 0.3), cy
        else:
            p = s['points'][uses[sid] % len(s['points'])]; cx, cy = p; z0, z1 = 1.9, 2.05
        if pen: z0, z1 = 1.3, 1.1
        if last: z0, z1 = 1.04, 1.16
        drift = (rng.random() - .5) * 0.06
        seg = dict(f0=f0, f1=f1, shot=sid, src=s['src'], s0=round(s0, 4), s1=round(s1, 4), speed=sp, frame=fr,
                   z=[z0, z1], c=[[round(cx - drift, 3), round(cy, 3)], [round(cx + drift, 3), round(cy, 3)]])
        # transitions
        if i == 0: seg['intro'] = ['zoom', 1.55, 10]; shakes.append([0, 8, 10]); flash[0] = 0.3; seg['trans'] = 'shock'
        elif last: seg['intro'] = ['zoom', 1.75, 9]; segs[-1]['outro'] = ['zoom', 1.75, 6]; seg['trans'] = 'zoomthrough'
        elif is_drop: seg['intro'] = ['zoom', 0.9, 4]; flash[f0] = 0.45; shakes.append([f0, 14, 22]); seg['trans'] = 'flash'
        else:
            tr = TRANS[ti % len(TRANS)]; ti += 1
            if tr in ('whip_l', 'whip_r'):
                dx = -1 if tr == 'whip_l' else 1
                seg['intro'] = ['whip', dx, 5]; segs[-1].setdefault('outro', ['whip', dx, 4])
            elif tr == 'zoom': seg['intro'] = ['zoom', 1.3, 6]
            elif tr == 'punch':
                seg['intro'] = ['zoom', 1.15, 4]
                if f1 - f0 >= 18: seg['punch'] = [f0 + int((f1 - f0) * 0.55), 1.45, 5, [round(s['points'][0][0], 3), round(s['points'][0][1], 3)]]
            else: shakes.append([f0, 5, 7]); flash[f0] = 0.15
            seg['trans'] = tr
        if seg.get('intro', [''])[0] == 'whip' or seg.get('intro', [''])[0] == 'zoom' and seg['intro'][1] > 1.6: seg['lshut'] = True
        segs.append(seg)
    for sg in segs:
        if sg.get('outro'): sg['lshut'] = True
    edl = dict(len=L, frames=NF, unit=U, drop=drop, grade=a.grade, segs=segs, flash={str(k): v for k, v in flash.items()},
               shakes=shakes, signature=SIGNATURE)
    jsave(edl, 'edl.json')
    with open('plan.txt', 'w') as fp:
        for sg in segs:
            fp.write(f"{sg['f0'] / FPS:6.2f}-{sg['f1'] / FPS:6.2f}s  shot #{sg['shot']:<2} {sg['frame']:<6} src {sg['s0']:.2f}-{sg['s1']:.2f}s  "
                     f"speed {sg['speed']['base']}x{'+ramp' if sg['speed']['kick'] > .7 else ''}  in:{sg.get('trans')}  zoom {sg['z'][0]}->{sg['z'][1]}\n")
    print(open('plan.txt').read()); print(f'{len(segs)} shots, {NF} frames, unit {U:.3f}s, drop {drop:.2f}s')

# ----------------------------------------------------------------------------- render
class Src:
    """frames of one normalised clip, with optical-flow in-betweens for smooth slow motion"""
    def __init__(self, path):
        self.path = path; cap = cv2.VideoCapture(path)
        self.fps = cap.get(cv2.CAP_PROP_FPS) or 30; self.n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.w, self.h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); cap.release()
        self.frames = {}; self.flows = {}; self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32); self.X, self.Y = xx, yy
    def load(self, t0, t1):
        a, b = max(0, int(t0 * self.fps) - 2), min(self.n - 1, int(t1 * self.fps) + 3)
        need = [i for i in range(a, b + 1) if i not in self.frames]
        if not need: return
        cap = cv2.VideoCapture(self.path); cap.set(cv2.CAP_PROP_POS_FRAMES, need[0]); i = need[0]
        while i <= need[-1]:
            ok, im = cap.read()
            if not ok: break
            if i not in self.frames: self.frames[i] = im
            i += 1
        cap.release()
    def get(self, i):
        i = max(0, min(self.n - 1, i)); touch(self)
        if i not in self.frames:
            self.load((i - 2) / self.fps, (i + 24) / self.fps)
            if len(self.frames) > 72:                       # keep memory small: drop frames far from here
                for j in sorted(self.frames, key=lambda j: -abs(j - i))[:len(self.frames) - 72]: del self.frames[j]
        while i not in self.frames and i > 0: i -= 1
        return self.frames[i]
    def flow(self, i):
        if i not in self.flows:
            a = cv2.cvtColor(cv2.resize(self.get(i), (self.w // 2, self.h // 2)), cv2.COLOR_BGR2GRAY)
            b = cv2.cvtColor(cv2.resize(self.get(i + 1), (self.w // 2, self.h // 2)), cv2.COLOR_BGR2GRAY)
            f01 = cv2.resize(self.dis.calc(a, b, None), (self.w, self.h)) * 2
            f10 = cv2.resize(self.dis.calc(b, a, None), (self.w, self.h)) * 2
            if len(self.flows) > 6: self.flows.pop(next(iter(self.flows)))
            self.flows[i] = (f01, f10)
        return self.flows[i]
    def at(self, t):
        f = t * self.fps; i = int(math.floor(f)); u = f - i
        if u < 0.04: return self.get(i).astype(np.float32) / 255
        if u > 0.96: return self.get(i + 1).astype(np.float32) / 255
        F01, F10 = self.flow(i)
        Ft0 = -(1 - u) * u * F01 + u * u * F10; Ft1 = (1 - u) ** 2 * F01 - u * (1 - u) * F10
        g0 = cv2.remap(self.get(i), self.X + Ft0[..., 0], self.Y + Ft0[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
        g1 = cv2.remap(self.get(i + 1), self.X + Ft1[..., 0], self.Y + Ft1[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
        return (g0.astype(np.float32) * (1 - u) + g1.astype(np.float32) * u) / 255

_RECENT = []
def touch(s):
    if _RECENT and _RECENT[-1] is s: return
    if s in _RECENT: _RECENT.remove(s)
    _RECENT.append(s)
    while len(_RECENT) > 2:
        old = _RECENT.pop(0); old.frames.clear(); old.flows.clear()

R_ = {}
def ctx():
    if not R_:
        E = jload('edl.json'); R_['E'] = E; R_['src'] = {}
        R_['shake'] = np.random.default_rng(3).standard_normal((E['frames'] + 60, 3))
        R_['gt'] = {}
        YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); R_['XX'], R_['YY'] = XX, YY
        r = np.sqrt(((XX - W / 2) / (W / 2)) ** 2 * 0.8 + ((YY - H / 2) / (H / 2)) ** 2 * 0.9)
        R_['vig'] = (1 - 0.42 * np.clip(r / 1.25, 0, 1.2) ** 2.3)[..., None].astype(np.float32)
    return R_

def src_of(path):
    c = ctx()
    if path not in c['src']: c['src'][path] = Src(path)
    return c['src'][path]

def seg_of(n):
    for s in ctx()['E']['segs']:
        if s['f0'] <= n < s['f1']: return s
    return ctx()['E']['segs'][-1]

def params(sg, t):
    c = ctx(); f0, f1 = sg['f0'], sg['f1']; u = cl((t - f0) / (f1 - f0), 0, 0.9999)
    key = f0
    if key not in c['gt']:
        sp = sg['speed']; uu = np.linspace(0, 1, 4001)
        v = sp['base'] + sp['kick'] * np.exp(-uu / 0.12) + sp['tail'] * sstep(0.86, 1.0, uu)
        G = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2)]); c['gt'][key] = (uu, G / G[-1])
    uu, G = c['gt'][key]; st = lerp(sg['s0'], sg['s1'], float(np.interp(u, uu, G)))
    z = lerp(sg['z'][0], sg['z'][1], eio(u))
    (cx0, cy0), (cx1, cy1) = sg['c']; cx, cy = lerp(cx0, cx1, eio(u)), lerp(cy0, cy1, eio(u))
    dx = dy = rot = wx = 0.0
    if 'intro' in sg:
        kind, k, n = sg['intro']; v = cl((t - f0) / n)
        if kind == 'zoom': z *= lerp(k, 1, eo(v))
        if kind == 'whip': e = 1 - eo(v); z *= 1 + 0.45 * e; wx -= k * 0.5 * e; rot += 3 * e * k
    if 'outro' in sg:
        kind, k, n = sg['outro']; v = cl((t - (f1 - n)) / n)
        if kind == 'zoom': z *= lerp(1, k, ei(v))
        if kind == 'whip': e = ei(v); z *= 1 + 0.45 * e; wx -= k * 0.5 * e
    if 'punch' in sg:
        fp, k, n, (tx, ty) = sg['punch']
        if t >= fp: v = eo((t - fp) / n); z *= lerp(1, k, v); cx, cy = lerp(cx, tx, v), lerp(cy, ty, v)
    shake = 0.0
    for (s0, n, amp) in c['E']['shakes']:
        if s0 <= t < s0 + n:
            k = (1 - (t - s0) / n) ** 2 * amp; i = int(t); shake = max(shake, k)
            dx += c['shake'][i, 0] * k; dy += c['shake'][i, 1] * k; rot += c['shake'][i, 2] * k * 0.04
    z *= 1 + shake / 300 + abs(rot) / 60
    s = src_of(sg['src']); cover = max(W / s.w, H / s.h); sc = cover * z
    hw, hh = (W / 2) / sc / s.w, (H / 2) / sc / s.h
    cx = cx + wx * (W / sc / s.w)
    cx = cl(cx, hw, 1 - hw) if hw < 0.5 else 0.5
    cy = cl(cy, hh, 1 - hh) if hh < 0.5 else 0.5
    return sg['src'], st, sc, cx, cy, rot, dx, dy

def affine(path, sc, cx, cy, rot, dx, dy):
    s = src_of(path); a = math.radians(rot); ca, sa = math.cos(a) * sc, math.sin(a) * sc
    px, py = cx * s.w, cy * s.h; ox, oy = W / 2 + dx, H / 2 + dy
    return np.array([[ca, -sa, ox - (ca * px - sa * py)], [sa, ca, oy - (sa * px + ca * py)]], np.float32)

def warp(p, interp):
    s = src_of(p[0]); return cv2.warpAffine(s.at(p[1]), affine(p[0], *p[2:]), (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT101)

def apt(M, x, y): return M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2]

def scene(n):
    sg = seg_of(n); shut = 0.9 if sg.get('lshut') and (n < sg['f0'] + 10 or n >= sg['f1'] - 7) else 0.5
    w0 = min(max(sg['f0'], n - shut / 2), sg['f1'] - 0.001 - shut)
    pa, pb = params(sg, w0), params(sg, w0 + shut)
    s = src_of(sg['src']); Ma, Mb = affine(pa[0], *pa[2:]), affine(pb[0], *pb[2:])
    disp = max(math.hypot(*np.subtract(apt(Ma, x, y), apt(Mb, x, y))) for x, y in [(0, 0), (s.w, 0), (0, s.h), (s.w, s.h)])
    N = int(cl(math.ceil(max(disp / 5, abs(pb[1] - pa[1]) * s.fps * 2)), 1, 28))
    if N == 1: return warp(params(sg, n), cv2.INTER_CUBIC)
    acc = np.zeros((H, W, 3), np.float32)
    for t in np.linspace(w0, w0 + shut, N): acc += warp(params(sg, cl(t, sg['f0'], sg['f1'] - 0.001)), cv2.INTER_LINEAR)
    return acc / N

def shockwave(img, n, frames=12):
    c = ctx(); XX, YY = c['XX'], c['YY']; u = n / frames
    R = 60 + 1500 * eo(u); A = 46 * (1 - u) ** 1.5; w = 70 + 90 * u
    dx, dy = XX - W / 2, YY - H * 0.58; r = np.sqrt(dx * dx + dy * dy) + 1e-3
    d = A * np.exp(-((r - R) / w) ** 2) * np.sin((r - R) / w * 2.2)
    out = np.empty_like(img)
    for ch, k in zip(range(3), (1.25, 1.0, 0.75)):
        out[..., ch] = cv2.remap(img[..., ch], XX - dx / r * d * k, YY - dy / r * d * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
    return out + np.exp(-((r - R) / (w * 0.6)) ** 2)[..., None] * 0.12 * (1 - u)

def grade(img, mode):
    img = np.clip(img, 0, 1)
    img = img + 0.45 * (img - cv2.GaussianBlur(img, (0, 0), 1.3))            # sharpen after upscale
    img = np.clip(img, 0, 1)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); h = hsv[..., 0]
    w_red = np.clip(1 - np.minimum(h, 360 - h) / 35, 0, 1); w_blue = np.clip(1 - np.abs(h - 215) / 60, 0, 1); w_green = np.clip(1 - np.abs(h - 105) / 60, 0, 1)
    if mode == 'punchy':
        hsv[..., 1] *= (0.95 + 0.1 * w_red - 0.15 * w_blue)
    else:
        hsv[..., 1] *= (0.5 + 0.32 * w_red - 0.28 * w_blue - 0.14 * w_green)
        hsv[..., 0] = np.mod(h + 10 * w_red, 360); hsv[..., 2] *= (1 - 0.18 * w_red * np.clip(hsv[..., 1] * 3, 0, 1))
    x = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    lum = x[..., 0] * .0722 + x[..., 1] * .7152 + x[..., 2] * .2126
    if mode == 'punchy':
        s = x * x * (3 - 2 * x); x = x * 0.35 + s * 0.65; x = 0.02 + x * 0.96
        return x + sstep(0.5, 1.0, lum)[..., None] * np.array([-0.02, 0.0, 0.02], np.float32)
    x = x * 0.98; s = x * x * (3 - 2 * x); x = x * 0.45 + s * 0.55; x = 0.045 + x * 0.9
    hl = sstep(0.45, 1.0, lum)[..., None]; shd = (1 - sstep(0.0, 0.4, lum))[..., None]
    x = x + hl * np.array([-0.06, 0.012, 0.05], np.float32) + shd * np.array([-0.006, 0.004, 0.014], np.float32)
    l2 = (x[..., 0] * .0722 + x[..., 1] * .7152 + x[..., 2] * .2126)[..., None]
    x = x * 0.86 + l2 * np.array([0.80, 0.95, 1.07], np.float32) * 0.14
    return x * (1 + 0.06 * sstep(0.5, 0.95, l2))

def finish_frame(img, n):
    c = ctx(); E = c['E']; NF = E['frames']
    lum = img[..., 0] * .0722 + img[..., 1] * .7152 + img[..., 2] * .2126
    bloom = cv2.GaussianBlur(np.clip(lum - 0.72, 0, 1), (0, 0), 28)[..., None] * np.array([0.55, 0.8, 1.0], np.float32)
    img = (img + bloom * 0.5) * c['vig']
    F = E['flash']; fl = F.get(str(n), 0) + F.get(str(n - 1), 0) * 0.45 + F.get(str(n - 2), 0) * 0.15
    if fl: img = img + fl * np.array([0.92, 0.97, 1.0], np.float32)
    g = cv2.resize(np.random.default_rng(1000 + n).standard_normal((H // 2, W // 2)).astype(np.float32), (W, H))
    lum = np.clip(lum, 0, 1); img = img + (g * 0.028 * (0.4 + 1.2 * lum * (1 - lum)))[..., None]
    if n >= NF - 9: img = img * ((NF - 1 - n) / 9)
    return np.clip(img, 0, 1)

def render(n):
    img = scene(n)
    if n < 12: img = shockwave(img, n)
    return finish_frame(grade(img, ctx()['E'].get('grade', 'matte')), n)

def _work(chunk):
    for n in chunk:
        cv2.imwrite(f'frames/{n:04d}.jpg', (render(n) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
    return len(chunk)

def cmd_render(a):
    import multiprocessing as mp
    E = jload('edl.json'); NF = E['frames']; os.makedirs('frames', exist_ok=True)
    todo = [n for n in range(NF) if a.redo or not os.path.exists(f'frames/{n:04d}.jpg')]
    k = max(1, a.workers)
    size = math.ceil(len(todo) / (k * 4)) or 1
    chunks = [todo[i:i + size] for i in range(0, len(todo), size)]
    with mp.get_context('fork').Pool(k) as pool:
        done = 0
        for r in pool.imap_unordered(_work, chunks):
            done += r; print(f'{done}/{len(todo)}', flush=True)
    print('frames ready')

def cmd_sheet(a):
    tiles = []
    if a.frames == 'auto':                                   # first frame + middle of every shot + last frame
        E = jload('edl.json'); fr = sorted({sg['f0'] for sg in E['segs']} | {(sg['f0'] + sg['f1']) // 2 for sg in E['segs']} | {E['frames'] - 12})
    else: fr = [int(x) for x in a.frames.split(',')]
    for n in fr:
        im = cv2.resize((render(n) * 255).astype(np.uint8), (216, 384), interpolation=cv2.INTER_AREA)
        cv2.putText(im, str(n), (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2); tiles.append(im)
    while len(tiles) % 8: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(a.out, np.vstack([np.hstack(tiles[i:i + 8]) for i in range(0, len(tiles), 8)]))
    print('wrote', a.out)

# ----------------------------------------------------------------------------- sfx
def cmd_sfx(a):
    from scipy import signal
    import soundfile as sf
    SR = 48000; E = jload('edl.json'); L = E['frames'] / FPS
    def R(s): return np.random.default_rng(s)
    def filt(x, kind, f, o=2): return signal.sosfilt(signal.butter(o, f, btype=kind, fs=SR, output='sos'), x)
    def nm(x): return x / (np.max(np.abs(x)) + 1e-9)
    def pink(n, rng):
        b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]; aa = [1, -2.494956002, 2.017265875, -0.522189400]
        return nm(signal.lfilter(b, aa, rng.standard_normal(n)))
    def sweep(dur, f0, f1, rng, bw=0.5, curve=1.0):
        n = int(dur * SR); x = pink(n + 4096, rng); f, t, Z = signal.stft(x, SR, nperseg=1024, noverlap=768)
        fc = f0 * (f1 / f0) ** (np.clip(t / dur, 0, 1) ** curve)
        Wt = np.exp(-0.5 * (np.log(np.maximum(f[:, None], 1) / fc[None, :]) / bw) ** 2)
        return signal.istft(Z * Wt, SR, nperseg=1024, noverlap=768)[1][:n]
    def stp(y, p0=-.3, p1=.3): p = np.linspace(p0, p1, len(y)); return np.stack([y * (1 - p), y * (1 + p)], 1)
    def whoosh(dur=.4, f0=300, f1=3200, peak=.7, seed=1, pan=(-.4, .4)):
        y = sweep(dur, f0, f1, R(seed)); n = len(y); u = np.arange(n) / n
        env = np.where(u < peak, np.sin(np.pi / 2 * np.minimum(u / peak, 1)) ** 2.5, np.clip(np.cos(np.pi / 2 * np.clip((u - peak) / (1 - peak), 0, 1)), 0, 1) ** 1.6)
        return stp(nm(filt(y * env, 'high', 120)), *pan)
    def whip(dur=.24, seed=2, pan=(-.7, .7)):
        rng = R(seed); y = sweep(dur, 700, 6000, rng, .45, .7); n = len(y); u = np.arange(n) / n
        body = filt(rng.standard_normal(n), 'band', [180, 900]) * np.exp(-((u - .66) / .12) ** 2) * .5
        return stp(nm(y * np.exp(-((u - .62) / .2) ** 2) + body), *pan)
    def impact(f0=58, dec=.45, seed=3, crack=.4):
        rng = R(seed); n = int((dec * 4 + .1) * SR); t = np.arange(n) / SR
        sub = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.2 * np.exp(-t / .03))) / SR) * np.exp(-t / dec)
        y = np.tanh(2.2 * (sub + filt(rng.standard_normal(n), 'band', [1200, 7000]) * np.exp(-t / .012) * crack
                           + filt(rng.standard_normal(n), 'low', 700) * np.exp(-t / .05) * .5))
        return stp(nm(y), 0, 0)
    def riser(dur=.7, seed=6):
        y = sweep(dur, 250, 7000, R(seed), .4, 1.6); u = np.arange(len(y)) / len(y)
        return stp(nm(filt(y * (u ** 2.2) * (1 - np.clip((u - .96) / .04, 0, 1)), 'high', 200)), -.2, .2)
    def room(x, seed=11):
        rng = R(seed); n = int(.35 * SR); t = np.arange(n) / SR
        irs = [filt(rng.standard_normal(n) * np.exp(-t / .09), 'low', 6000) for _ in range(2)]; irs = [i / np.abs(i).sum() for i in irs]
        return x * .85 + np.stack([signal.fftconvolve(x[:, c], irs[c])[:len(x)] for c in range(2)], 1) * .7
    EV = []
    def add(t, x, db, align='start'):
        if align == 'end': t -= len(x) / SR
        if align == 'peak': t -= np.argmax(np.abs(x[:, 0])) / SR
        EV.append((t, x, db))
    sd = 10
    for sg in E['segs']:
        t = sg['f0'] / FPS; tr = sg.get('trans'); sd += 1
        if tr == 'shock': add(0, impact(50, .6, sd, .6), -9); add(.02, whoosh(.8, 2500, 250, .08, sd + 50), -20)
        elif tr in ('whip_l', 'whip_r'): add(t, whip(.25, sd, (.7, -.7) if tr == 'whip_l' else (-.7, .7)), -15, 'peak')
        elif tr == 'zoom': add(t, whoosh(.3, 400, 3800, .7, sd), -19, 'peak')
        elif tr == 'punch': add(t, whoosh(.22, 500, 4500, .75, sd), -20, 'peak')
        elif tr == 'cut': add(t, impact(66, .22, sd, .5), -19)
        elif tr == 'flash':
            add(t, riser(.75, sd), -21, 'end'); add(t, whoosh(.45, 3000, 300, .85, sd + 50), -24, 'end'); add(t, impact(52, .55, sd + 60, .5), -10)
            add(t + E['unit'] / 2, impact(48, .5, sd + 70, .3), -15)
        elif tr == 'zoomthrough':
            add(t, riser(.45, sd), -24, 'end'); add(t, whoosh(.5, 300, 3800, .8, sd + 50, (-.2, .2)), -17, 'peak')
            add(t, impact(46, .7, sd + 60, .25), -14); add(t + .02, whoosh(.9, 2600, 220, .08, sd + 70), -23)
        if sg.get('punch'): add(sg['punch'][0] / FPS, whoosh(.22, 500, 4500, .75, sd + 80), -19, 'peak'); add(sg['punch'][0] / FPS + .02, impact(80, .18, sd + 90, .6), -21)
    N = int(round(L * SR)); out = np.zeros((N + SR * 3, 2))
    for t, x, db in EV:
        x = room(x); x = x / np.max(np.abs(x)) * 10 ** ((db - 3) / 20); i = int(round(t * SR))
        if i < 0: x = x[-i:]; i = 0
        out[i:i + len(x)] += x[:len(out) - i]
    sf.write('sfx.wav', out[:N].astype(np.float32), SR, subtype='FLOAT'); print('sfx events', len(EV))

# ----------------------------------------------------------------------------- finish
def lufs(path):
    o = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float([l for l in o.splitlines() if l.strip().startswith('I:')][-1].split()[1])

def cmd_finish(a):
    E = jload('edl.json'); B = jload('beats.json'); L = E['frames'] / FPS; os.makedirs('out', exist_ok=True)
    sh(['ffmpeg', '-v', 'error', '-y', '-ss', str(B.get('start', 0)), '-i', B['music'], '-i', 'sfx.wav', '-filter_complex',
        f"[0]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{L},afade=t=out:st={L - 0.4}:d=0.4[m];"
        f"[m][1]amix=inputs=2:normalize=0:duration=first[x]", '-map', '[x]', '-c:a', 'pcm_f32le', 'mix_raw.wav'])
    g = -14 - lufs('mix_raw.wav')
    sh(['ffmpeg', '-v', 'error', '-y', '-i', 'mix_raw.wav', '-af', f'volume={g:.2f}dB,alimiter=limit=0.89:level=false', '-c:a', 'pcm_f32le', 'mix.wav'])
    name = a.name; outp = f'out/{name}.mp4'
    for crf in (20, 23, 26):
        sh(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', 'frames/%04d.jpg', '-i', 'mix.wav', '-map', '0:v', '-map', '1:a',
            '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart',
            '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest',
            '-metadata', f'comment={SIGNATURE}', '-metadata', f'description={SIGNATURE}', '-metadata', f'encoded_by={CREATOR}',
            '-metadata', 'title=Cinematic Speed-Ramp Reel', outp])
        if os.path.getsize(outp) < 29.5e6: break
    sh(['ffmpeg', '-v', 'error', '-y', '-i', outp, '-vf', 'fps=2,scale=180:-1,tile=8x4', '-frames:v', '1', f'out/{name}_sheet.jpg'])
    tag = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format_tags=comment', '-of', 'default=nw=1:nk=1', outp], capture_output=True, text=True).stdout.strip()
    print(f'{outp}  {os.path.getsize(outp) / 1e6:.1f} MB  {L:.2f}s  loudness {lufs("mix.wav"):.1f} LUFS\nsignature: {tag}')

# ----------------------------------------------------------------------------- cli
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = p.add_subparsers(dest='cmd', required=True)
    x = sp.add_parser('prep'); x.add_argument('clips', nargs='+'); x.set_defaults(fn=cmd_prep)
    x = sp.add_parser('beats'); x.add_argument('music'); x.add_argument('--start', type=float, default=0.0); x.add_argument('--len', type=float); x.set_defaults(fn=cmd_beats)
    x = sp.add_parser('music'); x.add_argument('--bpm', type=float, default=145); x.add_argument('--len', type=float, default=15); x.add_argument('--seed', type=int, default=7); x.set_defaults(fn=cmd_music)
    x = sp.add_parser('plan'); x.add_argument('--seed', type=int, default=1); x.add_argument('--grade', default='matte', choices=['matte', 'punchy']); x.set_defaults(fn=cmd_plan)
    x = sp.add_parser('sheet'); x.add_argument('frames'); x.add_argument('out', nargs='?', default='sheet.jpg'); x.set_defaults(fn=cmd_sheet)
    x = sp.add_parser('render'); x.add_argument('--workers', type=int, default=2); x.add_argument('--redo', action='store_true'); x.set_defaults(fn=cmd_render)
    x = sp.add_parser('sfx'); x.set_defaults(fn=cmd_sfx)
    x = sp.add_parser('finish'); x.add_argument('--name', default='reel'); x.set_defaults(fn=cmd_finish)
    a = p.parse_args(); a.fn(a)
```
