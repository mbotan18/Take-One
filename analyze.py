"""Turns one recorded answer into measurements and scores.

Speech: faster-whisper (words + timings), voice.py (pitch, loudness, silence),
audEERING wav2vec2 (vocal emotion, optional add-on). Face/gaze samples arrive from MediaPipe in the browser.
"""
import hashlib
import os
import re
from collections import Counter
from functools import lru_cache

import numpy as np

import frameworks
import paths
import voice

SR = voice.SR
WHISPER = os.environ.get("TAKEONE_WHISPER", "whisper-base.en")  # a folder in models/
# One natural sentence keeps fillers in. Lists of fillers, or hotwords, make Whisper loop "um um um".
VERBATIM = "So, um, I was working on the, uh, the project and, you know, erm, I- I think it went well."

HARD = re.compile(r"^(u+h*m+|u+h+|e+r+m*|a+h+|h+m+|m+m+)$")
SOFT = ["you know", "i mean", "sort of", "kind of", "basically", "literally", "obviously", "to be honest"]
HEDGES = ["i think", "i guess", "i feel like", "maybe", "probably", "hopefully", "a little bit", "a bit", "i would say"]
VAGUE = ["stuff", "things", "a lot of", "various", "and so on", "etc", "and everything", "something like that"]
CLICHES = ["passionate about", "team player", "hard working", "hardworking", "think outside the box", "fast-paced",
           "hit the ground running", "go-getter", "perfectionist", "synergy", "leverage my", "dynamic environment"]
STOP = set("a an the and or but if so to of in on at for with from by as is was were are be been it its that this these "
           "those i me my we our you your he she they them their which who what when where how then than there just not "
           "do did have had has would could can will about into because also really very all one more out up".split())


# ---------- helpers ----------
def ramp(x, zero, full):
    """0 at `zero`, 100 at `full`, linear between (works in either direction)."""
    return float(np.clip((x - zero) / (full - zero), 0, 1) * 100)


def band(x, lo0, lo, hi, hi0):
    return min(ramp(x, lo0, lo), ramp(x, hi0, hi))


def runs(mask):
    """[start, end) index pairs of True runs."""
    m = np.concatenate([[0], np.asarray(mask, int), [0]])
    d = np.diff(m)
    return [(int(a), int(b)) for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0])]


def r(x, n=2):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


# ---------- speech ----------
@lru_cache(1)
def whisper():
    paths.slim()
    from faster_whisper import WhisperModel
    folder = paths.find_model(WHISPER)
    if folder is None:
        raise RuntimeError(f"speech model '{WHISPER}' is missing, run setup again")
    return WhisperModel(str(folder), device="cpu", compute_type="int8", local_files_only=True,
                        cpu_threads=max(4, (os.cpu_count() or 8) // 2))


def transcribe(audio):
    segs, _ = whisper().transcribe(
        audio, language="en", beam_size=5, word_timestamps=True, temperature=0.0, vad_filter=True,
        vad_parameters=dict(threshold=0.3, min_silence_duration_ms=700, speech_pad_ms=250),
        condition_on_previous_text=False, initial_prompt=VERBATIM)
    return tidy_words([[w.word, w.start, w.end, w.probability] for s in segs
                       if not (s.no_speech_prob > 0.8 and s.avg_logprob < -0.8)  # hallucinated over silence
                       for w in s.words or []])


def tidy_words(raw):
    """[[text, start, end, probability], ...] from any Whisper (this computer's, or the phone's) as word records."""
    out = []
    for word, start, end, p in raw:
        txt = word.strip()
        if not re.search(r"\w", txt):
            continue
        if out and txt[0] == "-" and len(txt) > 1:  # "back" + "-end"
            out[-1].update(w=out[-1]["w"] + txt, e=r(end))
            continue
        out.append({"w": txt, "s": r(start), "e": r(end), "p": r(p)})
    return out


def norm(w):
    return re.sub(r"[^a-z'\-]", "", w.lower()).strip("-'")


_tracks = {}


def voice_tracks(audio):
    key = hashlib.blake2b(audio.tobytes(), digest_size=16).digest()  # the phone asks twice for the same take
    if key not in _tracks:
        _tracks.clear()
        _tracks[key] = _voice_tracks(audio)
    return _tracks[key]


def _voice_tracks(audio):
    t, f0 = voice.pitch(audio)
    db = voice.loudness(audio, t)
    voiced = f0 > 0
    if voiced.sum() > 20:  # drop octave errors
        med = np.median(f0[voiced])
        f0 = np.where((f0 > med * 0.55) & (f0 < med * 1.9), f0, 0)
    return t, f0, db


def sounding_mask(t, f0, db):
    """Speech vs silence: adaptive loudness threshold between the noise floor and the voice level."""
    voice = np.median(db[f0 > 0]) if (f0 > 0).any() else np.percentile(db, 90)
    floor = np.percentile(db, 5)
    m = db > max(voice - 25, floor + 0.35 * (voice - floor))
    for a, b in runs(~m):  # close gaps < 120 ms
        if b - a < 12 and a > 0 and b < len(m):
            m[a:b] = True
    for a, b in runs(m):  # drop clicks < 80 ms
        if b - a < 8:
            m[a:b] = False
    return m


def speech_regions(audio, longest=28.0):
    """Where the speech is, as [start, end] seconds, in pieces short enough for one pass of Whisper. The phone
    transcribes these one at a time, which does the job of the VAD filter on this computer."""
    t, f0, db = voice_tracks(audio)
    dur, out = len(audio) / SR, []
    for a, b in runs(sounding_mask(t, f0, db)):
        s, e = max(0.0, float(t[a]) - 0.3), min(dur, float(t[b - 1]) + 0.3)
        if out and e - out[-1][0] <= longest and s - out[-1][1] < 3:
            out[-1][1] = e
        else:
            out += [[x, min(x + longest, e)] for x in np.arange(s, e, longest)]  # rarely needed: 28 s with no gap
    return [[r(s), r(e)] for s, e in out if e - s >= 0.3]


def speech_metrics(audio, words=None):
    words = transcribe(audio) if words is None else words
    dur = len(audio) / SR
    t, f0, db = voice_tracks(audio)
    snd = sounding_mask(t, f0, db)

    # The verbatim prompt makes Whisper invent "um" over silence, so every word needs real voice behind it.
    # An ordinary word needs some voiced sound nearby. A filler needs it inside its own slot.
    def spoken(w):
        pad = 0.05 if HARD.match(norm(w["w"])) else 0.4
        slot = (t >= w["s"] - pad) & (t <= w["e"] + pad)
        return w["e"] - w["s"] >= 0.04 and (snd & (f0 > 0) & slot).sum() >= 5

    words = [w for w in words if spoken(w)]
    if not any(not HARD.match(norm(w["w"])) for w in words):
        words = []

    # --- fillers the transcript caught
    fillers, soft = [], []
    toks = [norm(w["w"]) for w in words]
    for w, k in zip(words, toks):
        if HARD.match(k):
            fillers.append({"t": w["s"], "e": w["e"], "text": k, "how": "heard"})
            w["f"] = 1
    for phrase in SOFT:
        p = phrase.split()
        for i in range(len(toks) - len(p) + 1):
            if toks[i:i + len(p)] == p:
                soft.append({"t": words[i]["s"], "text": phrase})
                for j in range(len(p)):
                    words[i + j]["sf"] = 1
    for i in range(1, len(toks)):  # filler "like" is set off by commas
        if toks[i] == "like" and words[i]["w"].endswith(",") and words[i - 1]["w"].endswith(","):
            soft.append({"t": words[i]["s"], "text": "like"})
            words[i]["sf"] = 1
    soft.sort(key=lambda q: q["t"])

    # --- fillers Whisper tidied away: a steady voiced sound on its own, between silences, where there is no word.
    # Standing alone matters: word timings drift, so the edge of a normal word must never count.
    covered = np.zeros(len(t), bool)
    for w in words:
        covered |= (t >= w["s"] - 0.06) & (t <= w["e"] + 0.06)
    voice_db = np.median(db[f0 > 0]) if (f0 > 0).any() else 0
    for a, b in runs(snd):
        seg = slice(a, b)
        v = (f0[seg] > 0) & (db[seg] > voice_db - 15)
        if not words or v.sum() < 16 or b - a > 130 or t[a] < words[0]["s"] - 1.5 or covered[seg].mean() > 0.5:
            continue
        known = any(f["t"] - 0.3 < t[b - 1] and f["e"] + 0.3 > t[a] for f in fillers)  # part of one already heard
        if np.std(12 * np.log2(f0[seg][v] / np.median(f0[seg][v]))) < 1.5 and not known:
            fillers.append({"t": r(t[a]), "e": r(t[b - 1]), "text": "um/uh?", "how": "sound"})
    fillers.sort(key=lambda q: q["t"])

    # --- stumbles: immediate repeats and cut-off words
    stumbles = [{"t": words[i]["s"], "text": f"{toks[i - 1]} {toks[i]}"} for i in range(1, len(toks))
                if toks[i] and toks[i] == toks[i - 1] and toks[i] not in ("very", "really", "that", "had")
                and not HARD.match(toks[i])]
    stumbles += [{"t": w["s"], "text": w["w"]} for w, k, nxt in zip(words, toks, toks[1:] + [""])
                  if re.search(r"\w-$", w["w"]) and k != nxt]
    stumbles.sort(key=lambda q: q["t"])

    # --- pauses from the audio itself (word timings from Whisper are too loose for this)
    sr = runs(snd)
    start, end = (float(t[sr[0][0]]), float(t[sr[-1][1] - 1])) if sr and words else (0.0, dur)
    if words:
        start = max(start, words[0]["s"] - 0.4)
    ends = [w["e"] for w in words if re.search(r"(?<!\.)[.?!]$", w["w"])]  # "..." trails off mid-thought
    pauses = []
    for a, b in runs(~snd):
        s0, s1 = t[a], t[min(b, len(t) - 1)]
        if s1 - s0 < 0.45 or s0 < start or s1 > end:
            continue
        mid = not any(s0 - 0.6 <= x <= s1 + 0.4 for x in ends)
        kind = "long" if s1 - s0 >= 2 else "hesitation" if mid and s1 - s0 >= 1 else "natural"
        pauses.append({"t": r(s0), "d": r(s1 - s0), "mid": mid, "kind": kind})

    # --- intelligibility: HireVue's AI only ever sees the transcript, so mumbled words are lost
    judged = [w for w, k in zip(words, toks) if not HARD.match(k)]
    unclear = [{"t": w["s"], "text": w["w"]} for w in judged if w["p"] < 0.4 and len(norm(w["w"])) > 3]
    clarity = 100 * np.mean([w["p"] for w in judged]) if judged else 0

    # --- pace
    real = [w for w, k in zip(words, toks) if not HARD.match(k)]
    span = max(end - start, 0.1)
    wpm = len(real) / span * 60
    pace = []
    for x in np.arange(0, max(dur - 5, 0.1), 5):
        n = sum(x <= w["s"] < x + 10 for w in real)
        pace.append({"t": r(x + 5, 1), "wpm": round(n * 60 / min(10, max(dur - x, 1)))})

    # --- pitch / loudness
    v = (f0 > 0) & snd
    contour, flat, st_sd, db_sd, fade = [], [], None, None, None
    if v.sum() > 100:
        st = np.full(len(t), np.nan)
        st[v] = 12 * np.log2(f0[v] / np.median(f0[v]))
        st_sd, db_sd = np.nanstd(st), np.std(db[v])
        for x in np.arange(0, dur, 0.25):
            m = (t >= x) & (t < x + 0.25) & v
            contour.append([r(x), r(np.median(st[m]), 1) if m.sum() > 4 else None])
        for x in np.arange(0, max(dur - 8, 0), 4):
            m = (t >= x) & (t < x + 8) & v
            if m.sum() > 150 and np.std(st[m]) < 1.7:
                if flat and x <= flat[-1][1]:
                    flat[-1][1] = r(x + 8, 1)
                else:
                    flat.append([r(x, 1), r(x + 8, 1)])
        tails = []
        for e in ends:  # do sentences trail off?
            a = (t > e - 0.6) & (t <= e) & v
            b = (t > e - 3) & (t <= e - 0.6) & v
            if a.sum() > 8 and b.sum() > 30:
                tails.append(np.mean(db[b]) - np.mean(db[a]))
        fade = np.median(tails) if tails else None

    return dict(clarity_pct=r(clarity, 0), unclear=unclear, duration=r(dur, 1), words=words, fillers=fillers, soft=soft, stumbles=stumbles, pauses=pauses,
                start_delay=r(start, 1), speaking_span=r(span, 1), word_count=len(real), wpm=round(wpm),
                pace=pace, pitch_sd=r(st_sd), loud_sd=r(db_sd), fade_db=r(fade, 1), flat=flat, contour=contour,
                silence_pct=r(100 * sum(p["d"] for p in pauses) / span, 0))


# ---------- vocal emotion ----------
@lru_cache(1)
def emotion_model():
    p = paths.find_model("emotion.onnx")
    if p is None:
        return None
    import onnxruntime as ort
    return ort.InferenceSession(str(p), providers=["CPUExecutionProvider"])


def emotion(audio):
    m = emotion_model()
    if m is None:
        return None
    pts = []
    for x in range(0, len(audio), 6 * SR):
        c = audio[x:x + 6 * SR]
        if len(c) < 2 * SR or np.sqrt(np.mean(c ** 2)) < 1e-3:
            continue
        c = (c - c.mean()) / (c.std() + 1e-7)
        out = m.run(["logits"], {m.get_inputs()[0].name: c[None].astype(np.float32)})[0][0]
        pts.append({"t": r(x / SR + 3, 1), "energy": r(out[0]), "confidence": r(out[1]), "positivity": r(out[2])})
    if not pts:
        return None
    avg = {k: r(np.mean([p[k] for p in pts])) for k in ("energy", "confidence", "positivity")}
    return {"avg": avg, "points": pts}


# ---------- face and gaze ----------
def face_metrics(face):
    """face = {calib: {lens: [x, y], screen: [x, y]}, samples: [{t, ok, x, y, smile, brow, frown, blink}]}
    x/y are degrees: head angle + eye angle. +x = speaker's left, +y = up."""
    S = (face or {}).get("samples") or []
    if len(S) < 30:
        return None
    t = np.array([s["t"] for s in S], float)
    ok = np.array([bool(s["ok"]) for s in S])

    def g(k):
        return np.array([float(s.get(k) or 0) for s in S])

    if ok.mean() < 0.3:
        return {"face_visible_pct": r(100 * ok.mean(), 0), "unreliable": "Face was not visible for most of the answer."}
    blink = ok & (g("blink") > 0.5)
    good = ok & ~blink
    if good.sum() < 15:
        return {"face_visible_pct": r(100 * ok.mean(), 0), "unreliable": "Eyes could not be tracked."}
    x, y = (np.interp(t, t[good], g(k)[good]) for k in ("x", "y"))  # carry gaze through blinks
    cal = face.get("calib") or {}
    lens, screen = cal.get("lens"), cal.get("screen")
    calibrated = bool(lens)
    if not lens:
        lens = [float(np.median(x[good])), float(np.median(y[good]))]

    def smooth(a):
        return np.array([np.median(a[max(0, i - 2):i + 3]) for i in range(len(a))])

    dx, dy = smooth(x) - lens[0], smooth(y) - lens[1]

    # Vertical limit: halfway to where your eyes sat when you looked at the screen.
    gap = abs(lens[1] - screen[1]) if screen else None
    ylim = float(np.clip(gap / 2, 4, 9)) if gap is not None else 7.0
    xlim = 9.0
    off = ~ok | (np.abs(dx) > xlim) | (dy < -ylim) | (dy > ylim + 3)
    dt = np.clip(np.diff(t, append=t[-1] + np.median(np.diff(t))), 0, 0.5)
    total = dt.sum()

    def where(a, b):
        if ok[a:b].mean() < 0.5:
            return "out of frame"
        mx, my = np.median(dx[a:b]), np.median(dy[a:b])
        if abs(mx) > xlim and abs(mx) > abs(my):
            return "left" if mx > 0 else "right"
        if my > 0:
            return "up"
        return "screen" if my > -(max(gap or 14, 10) * 1.5) else "down"

    glances = []
    for a, b in runs(off):
        d = dt[a:b].sum()
        if d >= 0.4:
            glances.append({"t": r(t[a]), "d": r(d), "dir": where(a, b)})

    # Reading: eyes drift slowly one way then snap back, several times close together.
    sweeps, i, anchor = [], 1, 0
    idx = np.arange(len(t))
    while i < len(t):
        j = min(max(0, int(np.searchsorted(t, t[i] - 0.3))), i - 1)
        if dx[i] - dx[j:i].min() >= 3.5:
            m = (t >= t[j] - 3.5) & (t <= t[j]) & (idx >= anchor)
            if m.sum() > 6 and t[m][-1] - t[m][0] >= 0.8 and dx[m][:3].mean() - dx[m][-3:].mean() >= 3 \
                    and np.polyfit(t[m], dx[m], 1)[0] < -0.8:
                sweeps.append(float(t[i]))
            while i + 1 < len(t) and dx[i + 1] >= dx[i] - 0.2 and t[i + 1] - t[j] < 0.8:
                i += 1
            anchor = i
        i += 1
    reading = []
    for s in sweeps:
        near = [q for q in sweeps if s <= q <= s + 10]
        if len(near) >= 3 and (not reading or s > reading[-1]["e"]):
            reading.append({"t": r(max(s - 2, 0)), "e": r(near[-1]), "why": f"{len(near)} line-by-line eye sweeps"})
    for q in glances:
        if q["d"] >= 4 and q["dir"] in ("screen", "down", "left", "right"):
            reading.append({"t": q["t"], "e": r(q["t"] + q["d"]), "why": f"eyes fixed {'on the screen' if q['dir'] == 'screen' else q['dir']} for {q['d']:.0f}s"})
    reading.sort(key=lambda q: q["t"])
    merged = []  # overlapping evidence is one moment, not several
    for q in reading:
        if merged and q["t"] <= merged[-1]["e"] + 1:
            m = merged[-1]
            m["e"] = max(m["e"], q["e"])
            if q["why"] not in m["why"] and not ("sweeps" in q["why"] and "sweeps" in m["why"]):
                m["why"] += " and " + q["why"]
        else:
            merged.append(q)
    reading = merged

    dirs = Counter()
    for q in glances:
        dirs[q["dir"]] += q["d"]
    return {
        "calibrated": calibrated, "face_visible_pct": r(100 * dt[ok].sum() / total, 0),
        "lens_pct": r(100 * dt[~off].sum() / total, 0), "glances": glances,
        # Research: sideways and steep downward looks hurt ratings. Evidence on slightly below the lens is mixed.
        "weighted_lens_pct": r(100 * (1 - sum(q["d"] * {"screen": 0.5, "up": 0.7}.get(q["dir"], 1) for q in glances) / total), 0),
        "longest_away": r(max([q["d"] for q in glances], default=0), 1),
        "away_by_direction": {k: r(v, 1) for k, v in dirs.most_common()}, "reading": reading,
        "smile_pct": r(100 * dt[good & (g("smile") > 0.3)].sum() / total, 0),
        "frown_pct": r(100 * dt[good & (g("frown") > 0.35)].sum() / total, 0),
        "expressiveness": r(np.mean([np.std(g(k)[good]) for k in ("smile", "brow", "frown")]), 3),
        "head_movement": r(np.std(g("x")[good]) + np.std(g("y")[good]), 1),
        "blinks_per_min": r(len(runs(blink)) / total * 60, 0),
        "calib_warning": "Lens and screen looked nearly identical in calibration, so treat eye contact as approximate."
        if gap is not None and gap < 4 else None,
        "track": [[r(a, 1), int(not o)] for a, o in zip(t[::3], off[::3])],
    }


# ---------- prose ----------
def count_phrases(text, phrases):
    c = {p: len(re.findall(rf"\b{re.escape(p)}\b", text)) for p in phrases}
    return {k: v for k, v in c.items() if v}


LINKS = (r"\b(firstly|secondly|thirdly|(?:first|second|third)(?=,| i | we )|then|next|after that|because|so that|so (?:i|we)|therefore|as a result|which meant|"
         r"in the end|finally|for example|however|but)\b")


# Named steps make a "what would you do" answer concrete in the way numbers do for a past story.
CONCRETE = (r"\b(logs?|error messages?|reproduce|root cause|roll ?back|monitoring|metrics|documentation|prototype|tests?|checklist|"
            r"manager|supervisor|security team|senior|mentor|ticket|meeting|call|email|deadline|timeline|priority|prioriti[sz]e|"
            r"escalate|report|review|follow up|one.to.one|feedback|customers?|clients?|users?|stakeholders?|database|server)\b")


def prose_metrics(words, question, kind="general", company=""):
    clean = [w["w"] for w in words if not HARD.match(norm(w["w"]))]
    text = " ".join(clean)
    low = text.lower().replace("’", "'")
    sents = [s for s in re.split(r"(?<=[.?!])\s+", text) if s.split()]
    toks = [k for k in map(norm, clean) if k]
    content = [x for x in toks if x not in STOP and len(x) > 3]
    lens = [len(s.split()) for s in sents] or [0]
    qk = {k for k in map(norm, question.split()) if k not in STOP and len(k) > 3}
    rep = [[w, c] for w, c in Counter(content).most_common(6) if c >= 4 and w not in qk]
    win = [len(set(content[i:i + 30])) / 30 for i in range(max(len(content) - 29, 0))]  # independent of answer length
    variety = np.mean(win) if win else None
    links = sorted(set(re.findall(LINKS, low)))
    numbers = re.findall(r"[£$€]?\d[\d,.]*%?|\b(?:hundred|thousand|million|billion|percent)\b", low)

    hedges = count_phrases(low, HEDGES)
    if kind == "insight":
        hedges.pop("i think", None)  # an opinion question invites it
    return {"text": text, "sentences": len(sents), "avg_sentence": r(np.mean(lens), 1), "longest_sentence": int(max(lens)),
            "hedges": hedges, "vague": count_phrases(low, VAGUE), "cliches": count_phrases(low, CLICHES),
            "repeated": rep, "numbers": numbers, "i": sum(k == "i" or k.startswith("i'") for k in toks),
            "we": sum(k == "we" or k.startswith("we'") for k in toks), "elements": frameworks.check(kind, text, company, question),
            "concrete": sorted(set(re.findall(CONCRETE, low))),
            "variety": r(variety), "links": links, "keyword_overlap": sorted(qk & set(toks))}


# ---------- scores ----------
def score(sp, em, fc, pr, kind, limit):
    mins = max(sp["speaking_span"] / 60, 0.25)
    n = max(sp["word_count"], 1)

    def rate(kindname):
        return sum(p["kind"] == kindname for p in sp["pauses"]) / mins

    S = {"fluency": float(np.clip(100 - 6 * len(sp["fillers"]) / mins - 3 * len(sp["soft"]) / mins - 9 * rate("long")
                                  - 5 * rate("hesitation") - 4 * len(sp["stumbles"]) / mins, 0, 100)),
         "pace": band(sp["wpm"], 80, 125, 165, 215)}
    if sp["pitch_sd"] is not None:
        voice = [(ramp(sp["pitch_sd"], 1.0, 3.0), 3), (ramp(sp["loud_sd"], 2, 5.5), 1)]
        if em:
            voice += [(ramp(em["avg"]["energy"], 0.25, 0.6), 1.5), (ramp(em["avg"]["confidence"], 0.3, 0.6), 1)]
        S["voice"] = sum(a * b for a, b in voice) / sum(b for _, b in voice)
    if fc and not fc.get("unreliable"):
        eye = ramp(fc["weighted_lens_pct"], 30, 85) - 6 * sum(q["d"] >= 2.5 and q["dir"] != "screen" for q in fc["glances"]) / mins
        S["eye_contact"] = float(np.clip(eye - 15 * min(len(fc["reading"]), 3), 0, 100))
        S["expression"] = 0.6 * ramp(fc["expressiveness"], 0.01, 0.07) + 0.4 * ramp(fc["smile_pct"], 0, 15)
    W = {"fluency": 30, "pace": 15, "voice": 20, "eye_contact": 25, "expression": 10}
    delivery = sum(S[k] * W[k] for k in S) / sum(W[k] for k in S)

    proof = len(pr["numbers"])
    if kind in frameworks.HYPOTHETICAL:
        proof += len(pr["concrete"])
    P = {"clarity": 0.6 * ramp(pr["avg_sentence"], 38, 20) + 0.4 * ramp(sum(pr["hedges"].values()) / n * 100, 4, 0.5),
         "specificity": float(np.clip(25 + 15 * min(proof, 4) + 20 * (pr["i"] * 3 >= pr["we"])
                                      - 8 * sum(pr["vague"].values()) - 10 * sum(pr["cliches"].values()), 0, 100)),
         "length": band(sp["speaking_span"] / max(limit, 1), 0.2, 0.55, 0.97, 1.1)}
    P["structure"] = 80 * np.mean([e["heard"] for e in pr["elements"]]) + 0.2 * ramp(len(pr["links"]), 0, 4)
    if pr["variety"] is not None:
        P["vocabulary"] = ramp(pr["variety"], 0.6, 0.9)
    prose = sum(P.values()) / len(P)
    if sp["word_count"] < 25:  # too little speech to judge
        delivery, prose = min(delivery, 30), min(prose, 20)

    def rd(d):
        return {k: round(v) for k, v in d.items()}

    return {"delivery": round(delivery), "prose": round(prose), "delivery_parts": rd(S), "prose_parts": rd(P)}


def tips(sp, em, fc, pr, kind):
    out = []

    def add(sev, msg, t=None, area="delivery"):
        out.append({"sev": r(sev, 1), "msg": msg, "t": t, "area": area})

    if sp["word_count"] < 25:
        add(9, "Very little speech was detected. Check the microphone, then try again.")
        return out
    if sp["word_count"] < 60:
        add(7, f"Only {sp['word_count']} words. HireVue's AI does not score answers with too little content and sends them to a "
               "person. It does not publish the cut-off, so 60 is this app's rough guide.", area="words")
    if sp["clarity_pct"] < 85 or len(sp["unclear"]) > max(3, 0.06 * sp["word_count"]):
        bits = ", ".join(q["text"].strip(".,?!") for q in sp["unclear"][:4])
        add(6, f"Some words were hard to transcribe ({sp['clarity_pct']:.0f}% confidence{': ' + bits if bits else ''}). "
               "An AI score sees only the transcript, so check the microphone and finish your words.",
            sp["unclear"][0]["t"] if sp["unclear"] else None)
    if sp["word_count"] >= 60 and len(pr["links"]) < 2:
        add(3, "Few linking words. Signpost the order: first, because, as a result, in the end.", area="words")
    if sp["fillers"]:
        c = len(sp["fillers"])
        rate = c / max(sp["speaking_span"] / 60, 0.25)
        add(min(8, 2 + rate), f"{c} filler sound{'s' * (c > 1)} ({rate:.1f} per minute). Pause silently instead.",
            sp["fillers"][0]["t"])
    if len(sp["soft"]) >= 3:
        top = Counter(q["text"] for q in sp["soft"]).most_common(2)
        add(3, "Verbal padding: " + ", ".join(f"“{a}” ×{b}" for a, b in top) + ".", sp["soft"][0]["t"])
    bad = [p for p in sp["pauses"] if p["kind"] != "natural"]
    if bad:
        p = max(bad, key=lambda q: q["d"])
        add(4 + min(p["d"], 4), f"{p['d']:.1f}s pause {'mid-sentence' if p['mid'] else 'between sentences'}.", p["t"])
    if len(sp["stumbles"]) >= 2:
        add(3, f"{len(sp['stumbles'])} restarts or repeated words, such as “{sp['stumbles'][0]['text']}”.",
            sp["stumbles"][0]["t"])
    if sp["wpm"] > 170:
        add(5, f"Fast at {sp['wpm']} words per minute. Aim for 125 to 165.")
    elif sp["wpm"] < 115:
        add(4, f"Slow at {sp['wpm']} words per minute. Aim for 125 to 165.")
    if sp["pitch_sd"] is not None and sp["pitch_sd"] < 2:
        add(5, f"Pitch is flat (varies by {sp['pitch_sd']:.1f} semitones; 2.5 or more sounds lively). "
               "Stress one key word per sentence.", sp["flat"][0][0] if sp["flat"] else None)
    elif sp["flat"]:
        add(2, "Your voice goes flat in one stretch.", sp["flat"][0][0])
    if sp["fade_db"] is not None and sp["fade_db"] > 7:
        add(3, "Sentences trail off. Finish the last word at full volume.")
    if em and em["avg"]["energy"] < 0.35:
        add(3, "Vocal energy reads as low. Sit up and smile slightly while talking.")
    if fc and fc.get("unreliable"):
        add(6, fc["unreliable"])
    elif fc:
        if fc["lens_pct"] < 70:
            d = next(iter(fc["away_by_direction"]), "away")
            add(6, f"Eyes on the lens {fc['lens_pct']:.0f}% of the time, mostly drifting to: {d}. "
                   + ("Just below the lens is the mildest kind, so move this window up under the camera."
                      if d == "screen" else "Sideways and steep downward looks cost the most."))
        if fc["reading"]:
            q = fc["reading"][0]
            add(8, f"Could look like reading: {q['why']}.", q["t"])
        elif fc["longest_away"] >= 2.5:
            q = max(fc["glances"], key=lambda z: z["d"])
            add(4, f"Looked away ({q['dir']}) for {q['d']:.1f}s.", q["t"])
        if fc["smile_pct"] < 3 and fc["expressiveness"] < 0.03:
            add(3, "Face stays neutral throughout. Smile in the first and last five seconds.")
    miss = [e for e in pr["elements"] if not e["heard"]]
    if miss:
        add(3.5 + len(miss), "Not mentioned (" + ", ".join(e["name"] for e in miss[:3]) + "). "
            + "; ".join(e["prompt"] for e in miss[:3]) + ".", area="words")
    if not pr["numbers"] and kind in ("behavioural", "self", "case"):
        add(3, "No numbers. One concrete figure makes the answer memorable.", area="words")
    if pr["we"] > pr["i"] * 3 and pr["we"] >= 4:
        add(4, f"You say “we” {pr['we']} times and “I” {pr['i']}. Make your own part clear.", area="words")
    if pr["longest_sentence"] > 45:
        add(3, f"One sentence runs {pr['longest_sentence']} words. Split it.", area="words")
    if sum(pr["hedges"].values()) >= 4:
        add(3, "Hedging: " + ", ".join(f"“{k}” ×{v}" for k, v in pr["hedges"].items()) + ".", area="words")
    if pr["cliches"]:
        add(3, "Cliché: " + ", ".join(f"“{k}”" for k in pr["cliches"]) + ". Show it with an example.", area="words")
    if sp["start_delay"] > 3:
        add(3, f"Waited {sp['start_delay']:.0f}s before speaking.", 0)
    return sorted(out, key=lambda q: -q["sev"])[:7]


def analyze(path, question="", kind="general", limit=90, face=None, company="", words=None):
    audio = voice.read_wav(path)
    if len(audio) < SR:
        raise ValueError("the recording is shorter than one second or has no audio")
    sp = speech_metrics(audio, words)
    em = emotion(audio)
    fc = face_metrics(face)
    pr = prose_metrics(sp["words"], question, kind, company)
    return {"scores": score(sp, em, fc, pr, kind, limit), "tips": tips(sp, em, fc, pr, kind),
            "speech": sp, "emotion": em, "face": fc, "prose": pr}
