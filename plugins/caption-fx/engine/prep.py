"""Prepare a clip: trim, face-aware crop to 1080x1920 at 30 fps, extract 16 kHz audio.
usage: python3 prep.py <input video> <workdir> [--start S] [--end E] [--audio voice.wav] [--zoom 1.0]
  --audio  replace the clip's sound with this file (for voiceovers)
  --zoom   extra punch-in on the speaker (1.0 = none, 1.15 = 15% tighter)
Writes <workdir>/src.mp4, audio.wav (16 kHz mono for speech), audio_full.m4a, meta.json."""
import argparse, os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
from common import ff, probe, save, MODELS, W, H, FPS

ap = argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("work")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float, default=0)
ap.add_argument("--audio", default=""); ap.add_argument("--zoom", type=float, default=1.0)
a = ap.parse_args()
os.makedirs(a.work, exist_ok=True)
info = probe(a.inp)
end = a.end or info["dur"]
dur = end - a.start
FF = ff()

# 1) find where the speaker is (sample a face every 0.5 s)
centers = []
try:
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(MODELS, "face_detector.tflite")), min_detection_confidence=0.5))
    cap = cv2.VideoCapture(a.inp)
    for k in range(int(dur * 2)):
        cap.set(cv2.CAP_PROP_POS_MSEC, (a.start + k * 0.5) * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
        if r.detections:
            b = max(r.detections, key=lambda d: d.bounding_box.width).bounding_box
            centers.append(((b.origin_x + b.width / 2) / fr.shape[1], (b.origin_y + b.height / 2) / fr.shape[0], b.height / fr.shape[0]))
except Exception as e:
    print("face detection skipped:", str(e)[:120])
cx, cy = (float(np.median([c[0] for c in centers])), float(np.median([c[1] for c in centers]))) if centers else (0.5, 0.4)

# 2) crop window: the tallest 9:16 box, centred on the face horizontally
sw, sh = info["w"], info["h"]
ch = sh / a.zoom
cw = ch * 9 / 16
if cw > sw:  # source narrower than 9:16 -> use full width
    cw = sw / a.zoom; ch = cw * 16 / 9
x = min(max(cx * sw - cw / 2, 0), sw - cw)
y = min(max(cy * sh - ch * 0.38, 0), sh - ch) if ch < sh else 0
crop = f"crop={int(cw)//2*2}:{int(ch)//2*2}:{int(x)}:{int(y)}"
vf = f"{crop},scale={W}:{H}:flags=lanczos,fps={FPS},setsar=1"
if ch > sh:  # still too short: pad with a blurred copy
    vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30[bg];"
          f"[b]scale={W}:-2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},setsar=1")
src = os.path.join(a.work, "src.mp4")
cmd = [FF, "-v", "error", "-y", "-ss", str(a.start), "-t", str(dur), "-i", a.inp]
cmd += ["-vf" if ";" not in vf else "-filter_complex", vf, "-an", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", src]
subprocess.run(cmd, check=True)

aud = a.audio or a.inp
aud_ss = [] if a.audio else ["-ss", str(a.start)]
if not a.audio and not info["audio"]:  # silent clip: make a silent track so the rest of the pipeline still works
    aud, aud_ss = "anullsrc=r=48000:cl=mono", ["-f", "lavfi"]
subprocess.run([FF, "-v", "error", "-y", *aud_ss, "-t", str(dur), "-i", aud, "-vn", "-ac", "1", "-ar", "16000", os.path.join(a.work, "audio.wav")], check=True)
subprocess.run([FF, "-v", "error", "-y", *aud_ss, "-t", str(dur), "-i", aud, "-vn", "-c:a", "aac", "-b:a", "256k", os.path.join(a.work, "audio_full.m4a")], check=True)
save(os.path.join(a.work, "meta.json"), {"dur": round(dur, 3), "w": W, "h": H, "fps": FPS, "source": os.path.abspath(a.inp), "crop": crop})
print(f"ok: {dur:.1f}s, crop {crop}, speaker at x={cx:.2f}")
