"""Shared helpers for the caption-fx engine."""
import glob, json, os, shutil, subprocess, sys

ENGINE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser(os.environ.get("CAPFX_HOME", "~/.capfx"))
MODELS = os.path.join(HOME, "models")
W, H, FPS = 1080, 1920, 30


def ff():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        sys.exit("ffmpeg not found. Run engine/setup.sh first.")


def load(path, default=None):
    if default is not None and not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def save(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def launch_chromium(p):
    """Launch Playwright Chromium, falling back to any Chromium already on disk."""
    try:
        return p.chromium.launch()
    except Exception as first:
        cands = []
        for root in ["/opt/pw-browsers", os.path.expanduser("~/.cache/ms-playwright"),
                     os.path.expanduser("~/Library/Caches/ms-playwright")]:
            cands += glob.glob(root + "/chromium-*/chrome-linux*/chrome")
            cands += glob.glob(root + "/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium")
            cands += glob.glob(root + "/chromium-*/chrome-mac*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
            cands += glob.glob(root + "/chromium-*/chrome-win*/chrome.exe")
        for c in sorted(cands, reverse=True):
            try:
                return p.chromium.launch(executable_path=c, args=["--no-sandbox"])
            except Exception:
                continue
        raise SystemExit("Could not start Chromium (%s). Run: python3 -m playwright install chromium" % str(first)[:160])


def probe(path):
    out = subprocess.run([ff().replace("ffmpeg", "ffprobe") if shutil.which("ffprobe") else ff(), "-v", "error",
                          "-show_entries", "stream=width,height,codec_type:format=duration", "-of", "json", path],
                         capture_output=True, text=True)
    try:
        j = json.loads(out.stdout)
        v = [s for s in j["streams"] if s["codec_type"] == "video"][0]
        return {"w": v["width"], "h": v["height"], "dur": float(j["format"]["duration"]),
                "audio": any(s["codec_type"] == "audio" for s in j["streams"])}
    except Exception:
        sys.exit("Could not read video: " + path)
