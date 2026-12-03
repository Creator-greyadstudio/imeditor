"""Render captions.json over the prepared clip.
usage: python3 render.py <workdir> [--out reel.mp4] [--preview 1.2,3.4,...] [--grade clean|film|none] [--workers 3]
  --preview  only render these times (seconds) to <workdir>/preview/*.jpg plus a contact sheet. Fast; use it to check the look.
Needs: src.mp4, audio_full.m4a, meta.json, captions.json (and masks/ + face.json for orbit)."""
import argparse, json, multiprocessing as mproc, os, shutil, subprocess, sys, time
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
from common import ENGINE, ff, launch_chromium, load, W, H, FPS

ap = argparse.ArgumentParser()
ap.add_argument("work"); ap.add_argument("--out", default="")
ap.add_argument("--preview", default=""); ap.add_argument("--grade", default="clean")
ap.add_argument("--workers", type=int, default=max(1, min(4, (os.cpu_count() or 2) - 1)))
a = ap.parse_args()
WK = os.path.abspath(a.work)
meta = load(os.path.join(WK, "meta.json")); cap = load(os.path.join(WK, "captions.json"))
N = int(round(meta["dur"] * FPS))
face = load(os.path.join(WK, "face.json"), [])
needs_mask = cap["style"] == "orbit" and bool(cap.get("moments"))
if needs_mask and not os.path.isdir(os.path.join(WK, "masks")):
    sys.exit("orbit needs the speaker cut-out first: python3 track.py " + a.work)
if cap["style"] == "orbit" and not face:
    sys.exit("orbit needs face.json: python3 track.py " + a.work)


def zoom_track():
    """Subtle punch-ins: a quick push on emphasis words (kinetic) and a slow lean-in during ring moments (orbit)."""
    z = np.ones(N)
    t = np.arange(N) / FPS
    if not cap.get("punch"):
        return z
    hits = []
    if cap["style"] == "kinetic":
        for p in cap["pages"]:
            for i in p["emph"]:
                hits.append(cap["words"][i]["s"])
        for h in hits:
            d = t - (h - 0.04)
            up = np.clip(d / 0.12, 0, 1); up = 1 - (1 - up) ** 3
            down = np.exp(-np.clip(d - 0.12, 0, None) / 0.55)
            z = np.maximum(z, 1 + 0.06 * np.where(d < 0, 0, up * down))
    if cap["style"] == "orbit":
        for m in cap.get("moments", []):
            d = (t - m["s"]) / max(0.1, m["e"] - m["s"])
            env = np.clip(np.minimum(d / 0.25, (1 - d) / 0.25), 0, 1)
            env = env * env * (3 - 2 * env)
            z = np.maximum(z, 1 + 0.05 * env)
    return z


ZOOM = zoom_track()
cfg = dict(cap); cfg["face"] = face; cfg["zoom"] = [round(float(v), 4) for v in ZOOM]
times = [float(x) for x in a.preview.split(",")] if a.preview else None
frames = [min(N - 1, int(round(x * FPS))) for x in times] if times else list(range(N))
LAY = os.path.join(WK, "layers"); shutil.rmtree(LAY, ignore_errors=True)
os.makedirs(LAY + "/front", exist_ok=True); os.makedirs(LAY + "/back", exist_ok=True)


def shard(args):
    k, m = args
    from playwright.sync_api import sync_playwright
    mine = [f for j, f in enumerate(frames) if j % m == k]
    with sync_playwright() as p:
        b = launch_chromium(p)
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto("file://" + os.path.join(ENGINE, "stage.html"))
        pg.evaluate("c => init(c)", cfg)
        t0 = time.time()
        for n, f in enumerate(mine):
            t = f / FPS
            for layer in (["front", "back"] if needs_mask else ["front"]):
                if pg.evaluate(f"draw({t}, '{layer}')"):
                    pg.screenshot(path=f"{LAY}/{layer}/{f:05d}.png", omit_background=True, type="png")
            if k == 0 and n % 60 == 0 and n:
                done = n / len(mine)
                print(f"  graphics {done * 100:4.0f}%  ({(time.time() - t0) / done * (1 - done):.0f}s left)", flush=True)
        b.close()


t0 = time.time()
m = min(a.workers, len(frames))
if m > 1:
    with mproc.Pool(m) as pool:
        pool.map(shard, [(k, m) for k in range(m)])
else:
    shard((0, 1))
print(f"graphics done in {time.time() - t0:.0f}s")


_v = np.arange(256, dtype=np.float32) / 255
_curve = _v + (_v - _v * _v) * (_v - 0.5) * 0.55            # gentle S-curve
LUT = {"clean": [_curve] * 3, "film": [_curve * 0.98 + 0.012, _curve, _curve * 0.97 + 0.02], "none": [_v] * 3}
LUT = {k: np.dstack([np.clip(c * 255 + 0.5, 0, 255).astype(np.uint8) for c in v]).reshape(1, 256, 3) for k, v in LUT.items()}
VIG = None


def grade(img):
    """Colour finish in uint8 with OpenCV (fast): S-curve LUT, +6% saturation, soft vignette."""
    global VIG
    if a.grade == "none":
        return img
    x = cv2.LUT(img, LUT.get(a.grade, LUT["clean"]))
    g = cv2.cvtColor(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
    x = cv2.addWeighted(x, 1.06, g, -0.06, 0)
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2)
        VIG = np.dstack([(1 - 0.28 * np.clip(d - 0.55, 0, 1) ** 1.6)] * 3).astype(np.float32)
    return (x * VIG).astype(np.uint8)


def over(dst, png, extra_alpha=None):
    """Alpha-blend a transparent PNG onto dst (uint8 RGB, in place), only inside the PNG's visible box."""
    if not os.path.exists(png):
        return dst
    o = cv2.imread(png, cv2.IMREAD_UNCHANGED)
    if o is None or o.shape[2] < 4:
        return dst
    x, y, w, h = cv2.boundingRect(o[..., 3])
    if w == 0 or h == 0:
        return dst
    o = o[y:y + h, x:x + w]
    al = o[..., 3:4].astype(np.float32) / 255
    if extra_alpha is not None:
        al = al * extra_alpha[y:y + h, x:x + w, None]
    d = dst[y:y + h, x:x + w].astype(np.float32)
    dst[y:y + h, x:x + w] = (d + (o[..., 2::-1].astype(np.float32) - d) * al + 0.5).astype(np.uint8)
    return dst


def compose(f, img):
    z = ZOOM[f]
    M = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H * 0.42 * (1 - z)]])
    if z > 1.0005:
        img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    x = np.ascontiguousarray(grade(img))
    back = f"{LAY}/back/{f:05d}.png"
    if os.path.exists(back):
        mk = cv2.imread(os.path.join(WK, "masks", f"{f:05d}.png"), cv2.IMREAD_GRAYSCALE)
        mk = cv2.resize(mk, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255 if mk is not None else np.zeros((H, W), np.float32)
        if z > 1.0005:
            mk = cv2.warpAffine(mk, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        x = over(x, back, 1 - np.clip(mk, 0, 1))
    return over(x, f"{LAY}/front/{f:05d}.png")


dec = subprocess.Popen([ff(), "-v", "error", "-i", os.path.join(WK, "src.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
fs = W * H * 3
if times:
    pv = os.path.join(WK, "preview"); shutil.rmtree(pv, ignore_errors=True); os.makedirs(pv)
    want = set(frames); f = 0; shots = []
    while want:
        b = dec.stdout.read(fs)
        if len(b) < fs: break
        if f in want:
            out = compose(f, np.frombuffer(b, np.uint8).reshape(H, W, 3))
            p = os.path.join(pv, f"t{f / FPS:06.2f}.jpg"); cv2.imwrite(p, out[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
            shots.append(cv2.resize(out, (W // 3, H // 3), interpolation=cv2.INTER_AREA)); want.discard(f)
        f += 1
    dec.kill()
    while len(shots) % 4: shots.append(np.zeros_like(shots[0]))
    rows = [np.hstack(shots[i:i + 4]) for i in range(0, len(shots), 4)]
    cv2.imwrite(os.path.join(pv, "sheet.jpg"), np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("preview ->", pv, "(sheet.jpg)")
    sys.exit(0)

out = a.out or os.path.join(WK, f"reel_{cap['style']}.mp4")
aud = os.path.join(WK, "audio_full.m4a")
enc = subprocess.Popen([ff(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        *(["-i", aud] if os.path.exists(aud) else []), "-map", "0:v", *(["-map", "1:a"] if os.path.exists(aud) else []),
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-profile:v", "high", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "256k", "-shortest", out],
                       stdin=subprocess.PIPE)
t1 = time.time()
for f in range(N):
    b = dec.stdout.read(fs)
    if len(b) < fs: break
    enc.stdin.write(compose(f, np.frombuffer(b, np.uint8).reshape(H, W, 3)).tobytes())
    if f % 150 == 0 and f:
        print(f"  compositing {f}/{N} ({time.time() - t1:.0f}s)", flush=True)
dec.kill(); enc.stdin.close(); enc.wait()
print("done ->", out, f"({time.time() - t0:.0f}s total)")
