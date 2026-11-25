"""Plain files on disk, shared by the web app and by Claude. Standard library only."""
import json
import re
from datetime import datetime
from pathlib import Path

import frameworks
import paths
import results

ATTEMPTS = paths.DATA / "attempts"
COMPANIES = paths.DATA / "companies"
QUESTIONS = paths.DATA / "questions.json"
ID = re.compile(r"^\d{8}-\d{6}(-[a-z0-9-]{1,40})?$")
# HireVue's published competency library (Assessment Science white paper, Figure 1), interview-relevant part.
# The patterns only suggest a default. A question with no match falls back to Communication.
COMPETENCIES = {
    "Team Orientation": r"\bteam|colleague|group|disagree|conflict",
    "Relationship Building": r"relationship|trust|network|rapport",
    "Service Orientation": r"\bclients?\b|\bcustomers?\b|customer service",
    "Developing Others": r"mentor|coach|morale|team feels confident",
    "Negotiation & Persuasion": r"persua|convince|influence|negotiat",
    "Coordination of People and Resources": r"\blead|manage|organi[sz]e|delegate",
    "Emotional Intelligence": r"emotion|empath|feedback|upset",
    "Dependability": r"deadline|commitment|priorit|reliab|integrity|mistake|unethical",
    "Safety & Compliance": r"sensitive|security|breach|complian|confidential|expos|regulat|data protection|privacy|safety",
    "Job Specific Knowledge": r"technolog|technical|programming|software|industry|market|sector|business operates|news",
    "Composure": r"pressure|stress|calm",
    "Adaptability": r"adapt|\bchange|unexpected|not go|didn.t go",
    "Willingness to Learn": r"\blearn|\bgrow|weakness|new skill|never used|unfamiliar",
    "Drive for Results & Initiative": r"initiative|\bgoal|achiev|self-starter|entrepreneur|proud|thrive",
    "Problem Solving": r"problem|solve|decision|analy|investigat|troubleshoot|overcome|stops working|estimate",
    "Compassion": r"compassion|helped someone",
    "Communication": r"explain|communicat|present",
}


BOOST = {"technical": ("Problem Solving", 2), "learning": ("Willingness to Learn", 3), "integrity": ("Safety & Compliance", 1),
         "insight": ("Job Specific Knowledge", 2), "market": ("Job Specific Knowledge", 3), "case": ("Problem Solving", 3), "pitch": ("Negotiation & Persuasion", 2)}


def suggest(text, kind=None):
    kind = kind or frameworks.detect(text)
    hits = {c: len(re.findall(p, text.lower())) for c, p in COMPETENCIES.items()}
    if kind in BOOST:
        hits[BOOST[kind][0]] += BOOST[kind][1]
    if kind == "integrity":
        hits["Dependability"] += 1
    best = max(hits, key=hits.get)
    return best if hits[best] else "Communication"


KINDS = tuple(frameworks.TYPES)


def slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:n].strip("-")


def load(p, default=None):
    return json.loads(p.read_text("utf-8")) if p.exists() else default


def save(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), "utf-8")
    tmp.replace(p)


def questions():
    return load(QUESTIONS, [])


def clean_question(q):
    text = str(q.get("text", "")).strip()[:600]
    if not text:
        raise ValueError("question text is empty")

    def num(k, d, lo, hi):
        v = q.get(k)
        return max(lo, min(hi, int(d if v in (None, "") else v)))

    kind = q["kind"] if q.get("kind") in KINDS else frameworks.detect(text)
    return {"text": text, "company": str(q.get("company") or "").strip()[:80], "role": str(q.get("role") or "").strip()[:120],
            "competency": q["competency"] if q.get("competency") in COMPETENCIES else suggest(text, kind),
            "kind": kind,
            "think": num("think", 30, 0, 300), "limit": num("limit", 90, 15, 600)}


def add_question(q):
    q = clean_question(q)
    qs = [x for x in questions() if (x["text"].lower(), x["company"].lower()) != (q["text"].lower(), q["company"].lower())] + [q]
    save(QUESTIONS, qs)
    return q


def remove_question(text, company):
    qs = questions()
    keep = [x for x in qs if (x["text"], x["company"]) != (text, company)]
    if len(keep) == len(qs):
        raise KeyError(text)
    save(QUESTIONS, keep)


def attempt_dir(aid):
    if not ID.match(aid or ""):
        raise KeyError(aid)
    d = ATTEMPTS / aid
    if not d.is_dir():
        raise KeyError(aid)
    return d


def new_attempt(q):
    aid = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + (slug(q["text"], 36) or "answer")
    (ATTEMPTS / aid).mkdir(parents=True)
    return aid


def attempts():
    out = []
    for d in sorted(ATTEMPTS.glob("*/"), reverse=True):
        rep = load(d / "report.json")
        if rep:
            rv = load(d / "review.json")
            out.append({"id": d.name, "question": rep["question"], "scores": rep["scores"], "created": rep["created"],
                        "content": rv["content_score"] if rv else None, "overall": results.overall(rep, rv)})
    return out


def brief_path(company):
    name = re.sub(r"[\W_]+", "-", (company or "").lower()).strip("-")[:60]  # keeps accents and non-Latin names
    return COMPANIES / f"{name}.md" if name else None


def marked_transcript(sp):
    ev = [(w["s"], f"[{w['w']}]" if w.get("f") else w["w"]) for w in sp["words"]]
    ev += [(f["t"], f"[{f['text']}]") for f in sp["fillers"] if f["how"] == "sound"]
    ev += [(p["t"] + 0.01, f"[pause {p['d']:.1f}s]") for p in sp["pauses"] if p["d"] >= 0.8]
    return " ".join(x for _, x in sorted(ev, key=lambda e: e[0]))


def markdown(aid):
    rep = load(attempt_dir(aid) / "report.json")
    if not rep:
        raise KeyError(aid)
    q, s, sp, pr, fc, em = (rep[k] for k in ("question", "scores", "speech", "prose", "face", "emotion"))
    bp = brief_path(q["company"])
    brief = "no company set" if not bp else str(bp) if bp.exists() else f"none yet (write it to {bp})"
    long_pauses = ", ".join(f"{p['d']}s at {p['t']}s" + (" mid-sentence" if p["mid"] else "")
                            for p in sp["pauses"] if p["d"] >= 1) or "none"
    L = [f"# Attempt {aid}", f"Question: {q['text']}",
         f"Company: {q['company'] or '-'} | Role: {q['role'] or '-'} | Type: {frameworks.label(q['kind'], q['text'])} | Limit: {q['limit']}s",
         f"Competency probably tested: {q.get('competency') or suggest(q['text'])}",
         f"Company brief: {brief}", "",
         "## What to judge", "Parts of the question: " + " | ".join(frameworks.parts(q["text"])),
         "Expected in this kind of answer: " + "; ".join(f"{e['name']} ({e['prompt']})" for e in frameworks.check(q["kind"], "", "", q["text"])),
         *(f"{frameworks.TYPES[k]['label']}. Strong: {frameworks.TYPES[k]['strong']} Weak: {frameworks.TYPES[k]['weak']}"
           for k in frameworks.kinds(q["kind"], q["text"])),
         "Word cues heard: " + (", ".join(e["name"] for e in pr["elements"] if e["heard"]) or "none")
         + " | not heard: " + (", ".join(e["name"] for e in pr["elements"] if not e["heard"]) or "none")
         + " (cues only, check the transcript)", "",
         f"Delivery {s['delivery']}/100 {s['delivery_parts']}", f"Words quick check {s['prose']}/100 {s['prose_parts']}", "",
         "## Transcript (speech recognition, so names and numbers may be misheard)", marked_transcript(sp), "",
         "## Speech",
         f"{sp['speaking_span']}s, {sp['word_count']} words, {sp['wpm']} wpm, {len(sp['fillers'])} fillers, "
         f"{len(sp['soft'])} padding phrases, {len(sp['stumbles'])} stumbles, pitch variation {sp['pitch_sd']} semitones",
         f"Transcription confidence {sp.get('clarity_pct')}%, unclear words: "
         + (", ".join(x["text"] for x in sp.get("unclear", [])) or "none"),
         f"Pauses over 1s: {long_pauses}"]
    if em:
        L.append(f"Vocal emotion (0-1): {em['avg']}")
    if fc:
        L += ["", "## Face and gaze", ", ".join(f"{k}: {v}" for k, v in fc.items() if k not in ("track", "glances"))]
    L += ["", "## Prose", ", ".join(f"{k}: {v}" for k, v in pr.items() if k not in ("text", "elements")), "", "## Automatic tips"]
    L += [f"- {t['msg']}" for t in rep["tips"]]
    return "\n".join(L)
