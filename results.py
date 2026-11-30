"""Turns a report (and the AI review, if there is one) into what the results page shows, most important first.

Order: what was said, then how it was said, then how it looked. HireVue states that its AI scores only the words, and
delivery counts when a person watches. Within each group, rows run from most to least influential on the score.
"""


def _answer_score(rep, rv):
    return rv["content_score"] if rv else rep["scores"]["prose"]


def overall(rep, rv=None):
    d, w = rep["scores"]["delivery"], rep["scores"]["prose"]
    return round(0.55 * rv["content_score"] + 0.15 * w + 0.30 * d if rv else 0.5 * w + 0.5 * d)


def headline(rep, rv=None):
    s, sp = rep["scores"], rep["speech"]
    if sp["word_count"] < 25:
        return "Too little speech to judge."
    a, d, parts = _answer_score(rep, rv), s["delivery"], s["delivery_parts"]
    if rv:
        first = "Strong answer" if a >= 80 else "Solid answer" if a >= 65 else "Uneven answer" if a >= 50 else "Thin answer"
    else:
        first = "Well shaped" if a >= 75 else "Partly shaped" if a >= 55 else "Loosely shaped"
    worst = min(parts, key=parts.get)
    name = {"fluency": "hesitant", "pace": "rushed" if sp["wpm"] > 145 else "slow", "voice": "flat in tone",
            "eye_contact": "off the lens", "expression": "a little still"}[worst]
    if parts[worst] >= 70:
        return f"{first}, clearly delivered."
    return f"{first}, {'and' if a < 65 else 'but'} {name}."


def fixes(rep, rv=None):
    tips = [{"text": t["msg"], "t": t.get("t"), "area": t.get("area", "delivery")} for t in rep["tips"]]
    if not rv:
        return tips
    mine = [{"text": x, "t": None, "area": "content"} for x in rv["fixes"]]
    out = []
    while mine or tips:  # the review leads, then alternate
        out += mine[:1] + tips[:1]
        mine, tips = mine[1:], tips[1:]
    return out


def ranked(rep, rv=None):
    s, sp, pr, fc, em = (rep[k] for k in ("scores", "speech", "prose", "face", "emotion"))
    W, D = s["prose_parts"], s["delivery_parts"]
    n = lambda c, one, many=None: f"{c} {one if c == 1 else many or one + 's'}"
    said = [("Content", rv["content_score"] if rv else None, f"Marked by {rv.get('by', 'Claude')}" if rv else "Not marked yet")]
    for c in (rv or {}).get("competencies", []):
        said.append((c["name"], c["level"] * 20, f"Level {c['level']} of 5"))
    if rv and rv.get("parts"):
        got = sum({"yes": 1, "partly": 0.5}.get(p["answered"], 0) for p in rv["parts"])
        said.append(("Question answered", round(100 * got / len(rv["parts"])), n(len(rv["parts"]), "part")))
    el = pr.get("elements") or []
    said += [("Structure", W.get("structure"), f"{sum(e['heard'] for e in el)} of {len(el)} elements heard" if el else ""),
             ("Specifics", W.get("specificity"), n(len(pr["numbers"]), "number") + (f", {n(len(pr['concrete']), 'concrete step')}" if pr.get("concrete") else "")),
             ("Clarity", W.get("clarity"), f"{pr['avg_sentence']:.0f} words a sentence"),
             ("Length", W.get("length"), f"{sp['speaking_span']:.0f}s of {rep['question']['limit']}s"),
             ("Vocabulary", W.get("vocabulary"), n(len(pr["repeated"]), "overused word"))]
    bad = sum(p["kind"] != "natural" for p in sp["pauses"])
    tone = "pitch not measured" if sp["pitch_sd"] is None else f"{sp['pitch_sd']:.1f} semitones of movement"
    voiced = [("Fluency", D.get("fluency"), f"{n(len(sp['fillers']), 'filler')}, {n(bad, 'hard pause')}"),
              ("Tone", D.get("voice"), tone + (f", energy {em['avg']['energy']:.2f}" if em else "")),
              ("Pace", D.get("pace"), f"{sp['wpm']} words a minute")]
    looked = []
    if fc and not fc.get("unreliable"):
        looked = [("Eye contact", D.get("eye_contact"), f"{fc['lens_pct']:.0f}% on the lens" + (f", {n(len(fc['reading']), 'reading sign')}" if fc["reading"] else "")),
                  ("Expression", D.get("expression"), f"smiling {fc['smile_pct']:.0f}% of the time")]
    groups = [("What you said", "Scored by AI and people", said), ("How you said it", "Noticed by people", voiced), ("How you looked", "Noticed by people", looked)]
    return [{"name": g, "why": w, "rows": [{"name": a, "value": v, "note": t} for a, v, t in rows if v is not None or a == "Content"]}
            for g, w, rows in groups if rows]


def summary(rep, rv=None):
    return {"overall": overall(rep, rv), "provisional": rv is None, "headline": headline(rep, rv),
            "fixes": fixes(rep, rv), "ranked": ranked(rep, rv)}
