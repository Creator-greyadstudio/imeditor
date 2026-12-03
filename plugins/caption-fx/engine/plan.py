"""Turn words.json into an editable captions.json for one style.
usage: python3 plan.py <workdir> --style kinetic|glow|orbit|ribbon [--theme NAME] [--name "Ava Cole"] [--role "Realtor, Austin"]
                       [--max-words N] [--moments 3]
captions.json holds pages (what is on screen together), emphasis words and, for orbit, 3D ring moments.
Review and edit it before rendering: fix words, move emphasis, change moment text."""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load, save

STYLES = {
    #          max words, max chars, default theme
    "kinetic": (3, 20, "editorial"),
    "glow":    (4, 26, "ice"),
    "orbit":   (4, 24, "chrome"),
    "ribbon":  (4, 22, "lime"),
}
STOP = set("""a an the and or but so if of to in on at by for with from as is are was were be been being am i you he she it we they
me my your his her its our their this that these those there here then than too very just really not no do does did done have has had
will would can could should shall may might must about into over under up down out off again also only even still yet ever all any
each both some such own same other more most what which who whom whose when where why how gonna wanna like get got go going im it's i'm
you're we're they're don't can't won't that's let's okay ok yeah oh um uh""".split())

ap = argparse.ArgumentParser()
ap.add_argument("work"); ap.add_argument("--style", required=True, choices=list(STYLES))
ap.add_argument("--theme", default=""); ap.add_argument("--name", default=""); ap.add_argument("--role", default="")
ap.add_argument("--max-words", type=int, default=0); ap.add_argument("--moments", type=int, default=0)
a = ap.parse_args()
words = load(os.path.join(a.work, "words.json"))
meta = load(os.path.join(a.work, "meta.json"))
maxw, maxc, theme = STYLES[a.style]
maxw = a.max_words or maxw


def clean(w):
    return re.sub(r"[^\w$%€£₹']", "", w.lower())


def score(w):
    c = clean(w["w"])
    if not c or c in STOP:
        return 0
    s = min(len(c), 10) / 10
    if re.search(r"\d|[$%€£₹]", w["w"]): s += 0.9
    if w["w"].isupper() and len(c) > 1: s += 0.5
    if w["e"] - w["s"] > 0.45: s += 0.25  # stretched in delivery = stressed
    return s


# 1) pages: split into clauses (punctuation / pauses), then cut long clauses into balanced chunks
clauses, cur = [], []
for i, w in enumerate(words):
    cur.append(i)
    nxt = words[i + 1] if i + 1 < len(words) else None
    if nxt is None or re.search(r"[.!?,;:]$", w["w"]) or nxt["s"] - w["e"] > 0.35:
        clauses.append(cur); cur = []
pages = []
for cl in clauses:
    chars = sum(len(words[k]["w"]) + 1 for k in cl)
    if len(cl) <= maxw + 1 and chars <= maxc + 6:
        pages.append(cl); continue
    n = max(-(-len(cl) // maxw), -(-chars // maxc))
    size = len(cl) / n
    cuts = [round(size * j) for j in range(n + 1)]
    pages += [cl[cuts[j]:cuts[j + 1]] for j in range(n) if cl[cuts[j]:cuts[j + 1]]]
out_pages = []
for k, p in enumerate(pages):
    s = words[p[0]]["s"]
    nxt_s = words[pages[k + 1][0]]["s"] if k + 1 < len(pages) else meta["dur"]
    e = min(nxt_s, words[p[-1]]["e"] + 0.7)
    best = max(p, key=lambda i: score(words[i]))
    emph = [best] if score(words[best]) >= 0.75 and len(p) > 1 else []
    out_pages.append({"s": round(s, 3), "e": round(e, 3), "words": p, "emph": emph})

# 2) orbit moments: the strongest words, spaced out
moments = []
if a.style == "orbit":
    n = a.moments or max(1, min(6, round(meta["dur"] / 5.5)))
    ranked = sorted(range(len(words)), key=lambda i: -score(words[i]))
    for i in ranked:
        if len(moments) >= n or score(words[i]) < 0.6:
            break
        if len(clean(words[i]["w"])) < 4:
            continue
        t = words[i]["s"]
        if all(abs(t - m["s"]) > 3.6 for m in moments) and t + 2.6 < meta["dur"] + 0.5:
            txt = re.sub(r"[^\w$%€£₹'-]", "", words[i]["w"]).upper()
            moments.append({"s": round(t - 0.05, 3), "e": round(t + 2.7, 3), "text": txt, "kind": "ring", "word": i})
    moments.sort(key=lambda m: m["s"])
    for k, m in enumerate(moments):  # alternate in a big headline behind the head for variety
        if k % 3 == 2:
            m["kind"] = "behind"

cap = {"style": a.style, "theme": a.theme or theme, "dur": meta["dur"], "fps": meta["fps"], "words": words,
       "pages": out_pages, "moments": moments, "punch": a.style in ("kinetic", "orbit"),
       "title": {"name": a.name, "role": a.role, "s": 0.25, "e": 3.6} if a.name else None}
save(os.path.join(a.work, "captions.json"), cap)
for p in out_pages:
    print(f"{p['s']:6.2f}-{p['e']:6.2f}  " + " ".join(("*" + words[i]["w"] + "*") if i in p["emph"] else words[i]["w"] for i in p["words"]))
for m in moments:
    print(f"moment {m['kind']:6s} {m['s']:6.2f}-{m['e']:6.2f}  {m['text']}")
print(f"{len(out_pages)} pages -> {os.path.join(a.work, 'captions.json')}")
