"""Word-level timings with free, offline models.
usage: python3 transcribe.py <workdir> [--engine auto|whisper|parakeet|omni] [--lang en]
  auto: faster-whisper if installed (any language), else Parakeet (English) or Omnilingual (other languages) via sherpa-onnx.
Writes <workdir>/words.json: [{"w": "Hello", "s": 0.12, "e": 0.41}, ...] and prints the transcript with indexes."""
import argparse, json, os, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from common import MODELS, save

ap = argparse.ArgumentParser()
ap.add_argument("work"); ap.add_argument("--engine", default="auto"); ap.add_argument("--lang", default="en")
ap.add_argument("--model", default="small", help="faster-whisper model size")
a = ap.parse_args()
wav = os.path.join(a.work, "audio.wav")
eng = a.engine
if eng == "auto":
    try:
        import faster_whisper  # noqa
        eng = "whisper"
    except ImportError:
        eng = "parakeet" if a.lang == "en" else "omni"

words = []
if eng == "whisper":
    from faster_whisper import WhisperModel
    m = WhisperModel(a.model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(wav, word_timestamps=True, language=None if a.lang == "auto" else a.lang, vad_filter=True)
    for s in segs:
        for w in s.words:
            if w.word.strip():
                words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
else:
    import sherpa_onnx
    audio, sr = sf.read(wav, dtype="float32")
    if eng == "parakeet":
        d = os.path.join(MODELS, "parakeet") + "/"
        if not os.path.exists(d + "tokens.txt"):
            sys.exit("No speech model. Run: bash engine/setup.sh   (or pip install faster-whisper)")
        rec = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d + "encoder.int8.onnx", decoder=d + "decoder.int8.onnx",
                                                            joiner=d + "joiner.int8.onnx", tokens=d + "tokens.txt",
                                                            model_type="nemo_transducer", num_threads=4)
    else:
        d = os.path.join(MODELS, "omni") + "/"
        if not os.path.exists(d + "tokens.txt"):
            sys.exit("No multilingual model. Run: bash engine/setup.sh <lang>   (or pip install faster-whisper)")
        rec = sherpa_onnx.OfflineRecognizer.from_omnilingual_asr_ctc(model=d + "model.int8.onnx", tokens=d + "tokens.txt", num_threads=4)
    # split at the quietest point every ~6-12 s so long clips stay accurate
    hop = sr // 100
    db = 20 * np.log10(np.array([np.sqrt(np.mean(audio[i:i + hop] ** 2)) for i in range(0, len(audio) - hop, hop)]) + 1e-9)
    cuts, last = [0], 0
    while last < len(db) - 1200:
        lo, hi = last + 600, min(last + 1200, len(db) - 1)
        k = lo + int(np.argmin(db[lo:hi])); cuts.append(k); last = k
    cuts.append(len(db))
    for c0, c1 in zip(cuts[:-1], cuts[1:]):
        t0 = c0 / 100
        st = rec.create_stream(); st.accept_waveform(sr, audio[c0 * hop:c1 * hop]); rec.decode_stream(st)
        r = st.result; cur = None
        for tok, t in zip(r.tokens, r.timestamps):
            tt = round(t0 + t, 3)
            if eng == "parakeet":
                if tok.startswith(" ") or cur is None:
                    if cur: words.append(cur)
                    cur = {"w": tok.strip(), "s": tt}
                else:
                    cur["w"] += tok
            else:
                if tok.strip() == "":
                    if cur: words.append(cur); cur = None
                    continue
                if cur is None: cur = {"w": tok, "s": tt}
                else: cur["w"] += tok
        if cur: words.append(cur)
    words = [w for w in words if w["w"]]
    # end times: these models give starts only. Estimate from the next start and the loudness envelope.
    env = db; thr = np.percentile(env, 40)
    for i, w in enumerate(words):
        nxt = words[i + 1]["s"] if i + 1 < len(words) else len(audio) / sr
        guess = w["s"] + 0.09 + 0.065 * len(w["w"])
        e = min(nxt, max(w["s"] + 0.12, guess))
        # extend into the gap while it is still loud
        k = int(e * 100)
        while k < min(int(nxt * 100), len(env) - 1) and env[k] > thr:
            k += 1
        w["e"] = round(min(nxt, max(e, k / 100)), 3)

save(os.path.join(a.work, "words.json"), words)
print(" ".join(w["w"] for w in words)); print()
print(" ".join(f"{i}:{w['w']}@{w['s']}" for i, w in enumerate(words)))
print(f"\n{len(words)} words via {eng}")
