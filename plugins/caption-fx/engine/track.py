"""Person cut-out masks + face track, for text that goes behind / around the speaker.
usage: python3 track.py <workdir> [--every 1]
Writes <workdir>/masks/NNNNN.png (540x960, soft alpha, temporally smoothed) and face.json
(per frame [cx, cy, w, h] in pixels of the 1080x1920 frame, smoothed)."""
import argparse, os, subprocess, sys, time
import numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
sys.path.insert(0, os.path.dirname(__file__))
from common import ff, load, save, MODELS, W, H

ap = argparse.ArgumentParser(); ap.add_argument("work"); a = ap.parse_args()
os.makedirs(os.path.join(a.work, "masks"), exist_ok=True)
seg_model = os.path.join(MODELS, "selfie_multiclass.tflite")
if not os.path.exists(seg_model):
    seg_model = os.path.join(MODELS, "selfie_segmenter.tflite")
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path=seg_model), running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True))
det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
    base_options=BaseOptions(model_asset_path=os.path.join(MODELS, "face_detector.tflite")), running_mode=vision.RunningMode.VIDEO,
    min_detection_confidence=0.4))
multiclass = "multiclass" in seg_model

mw, mh = 540, 960
dec = subprocess.Popen([ff(), "-v", "error", "-i", os.path.join(a.work, "src.mp4"), "-vf", f"scale={mw}:{mh}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
fs = mw * mh * 3; i = 0; prev = None; faces = []; t0 = time.time()
while True:
    b = dec.stdout.read(fs)
    if len(b) < fs:
        break
    img = np.frombuffer(b, np.uint8).reshape(mh, mw, 3)
    ts = int(i * 1000 / 30)
    im = mp.Image(image_format=mp.ImageFormat.SRGB, data=img)
    r = seg.segment_for_video(im, ts)
    m = (1.0 - r.confidence_masks[0].numpy_view()) if multiclass else r.confidence_masks[-1].numpy_view()
    m = cv2.resize(np.clip(m, 0, 1).astype(np.float32), (mw, mh), interpolation=cv2.INTER_LINEAR)
    # sharpen the soft edge a little, then smooth over time to kill flicker
    m = np.clip((m - 0.5) * 1.8 + 0.5, 0, 1)
    if prev is not None:
        diff = np.abs(m - prev)
        k = np.clip(diff * 3, 0.35, 1.0)  # big changes (motion) follow fast, small jitter is damped
        m = prev + (m - prev) * k
    prev = m
    cv2.imwrite(os.path.join(a.work, "masks", f"{i:05d}.png"), (cv2.GaussianBlur(m, (3, 3), 0) * 255).astype(np.uint8))
    d = det.detect_for_video(im, ts)
    if d.detections:
        bb = max(d.detections, key=lambda x: x.bounding_box.width).bounding_box
        s = W / mw
        faces.append([(bb.origin_x + bb.width / 2) * s, (bb.origin_y + bb.height / 2) * s, bb.width * s, bb.height * s])
    else:
        faces.append(None)
    i += 1
    if i % 150 == 0:
        print(f"{i} frames, {time.time() - t0:.0f}s", flush=True)

# fill gaps, then smooth (critically damped follow) so graphics glide with the head
known = [f for f in faces if f]
fallback = known[0] if known else [W / 2, H * 0.36, W * 0.3, W * 0.36]
last = fallback
for k in range(len(faces)):
    if faces[k] is None:
        faces[k] = last
    last = faces[k]
arr = np.array(faces, dtype=np.float64)
sm = arr.copy()
for k in range(1, len(sm)):
    sm[k] = sm[k - 1] + (arr[k] - sm[k - 1]) * 0.18
for k in range(len(sm) - 2, -1, -1):  # backward pass removes lag
    sm[k] = sm[k + 1] + (sm[k] - sm[k + 1]) * 0.82
save(os.path.join(a.work, "face.json"), [[round(v, 1) for v in f] for f in sm.tolist()])
print(f"tracked {i} frames in {time.time() - t0:.0f}s ({'multiclass' if multiclass else 'selfie'} model, faces found in {len(known)})")
