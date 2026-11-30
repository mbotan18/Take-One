"""Everything the app can do, in one place.

The desktop server (server.py) wraps these in HTTP routes. The phone app runs this same file in Pyodide inside the
page (static/engine.js), so a change here lands on both. Standard library and numpy only.
"""
import json
import re
import shutil
from datetime import datetime

import analyze
import frameworks
import results
import reviews
import store


class Fail(Exception):
    """A request the app cannot do, with the HTTP status and a message for the user."""

    def __init__(self, status, msg):
        super().__init__(msg)
        self.status, self.msg = status, msg


def state(emotion):
    return {"questions": store.questions(), "attempts": store.attempts(), "competencies": list(store.COMPETENCIES),
            "kinds": {k: v["label"] for k, v in frameworks.TYPES.items()}, "emotion": emotion}


def add_question(q):
    try:
        return store.add_question(q)
    except (ValueError, TypeError) as e:
        raise Fail(400, str(e))


def remove_question(q):
    try:
        store.remove_question(q.get("text"), q.get("company", ""))
    except KeyError:
        raise Fail(404, "No such question.")
    return {"ok": True}


def outline(q):
    try:
        q = store.clean_question(q)
    except (ValueError, TypeError) as e:
        raise Fail(400, str(e))
    return frameworks.outline(q["kind"], q["text"]) | {"competency": q["competency"]}


def question(meta):
    try:
        return store.clean_question(meta["question"])
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise Fail(400, f"Bad request: {e}")


def take(q, face, wav, video=None, ext=".webm", words=None):
    """Analyses one answer and saves it. `wav` is a path to the audio. `video` is a file object, or None when the
    caller keeps the video itself (the phone does). `words` comes from the phone's own Whisper."""
    aid = store.new_attempt(q)
    d = store.ATTEMPTS / aid
    if video is not None:
        with (d / f"video{ext}").open("wb") as f:
            shutil.copyfileobj(video, f)
    store.save(d / "face.json", face or {})
    try:
        rep = analyze.analyze(wav, q["text"], q["kind"], q["limit"], face, q["company"], words=words)
    except Exception as e:
        if video is not None:
            shutil.copy(wav, d / "audio.wav")  # kept beside the video, to look into
        raise Fail(422, f"Could not analyse this recording: {e}. It is kept in data/attempts/{aid}.")
    rep |= {"question": q, "created": datetime.now().isoformat(timespec="seconds")}
    store.save(d / "report.json", rep)
    (d / "report.md").write_text(store.markdown(aid), "utf-8")
    return aid


def folder(aid):
    try:
        return store.attempt_dir(aid)
    except KeyError:
        raise Fail(404, "No such take.")


def attempt(aid):
    d = folder(aid)
    rep, rv = store.load(d / "report.json"), store.load(d / "review.json")
    if not rep:
        raise Fail(404, "No report for this take.")
    q = rep["question"]
    return {"id": d.name, "report": rep, "review": rv, "summary": results.summary(rep, rv),
            "request": reviews.request(d.name), "outline": frameworks.outline(q["kind"], q["text"])}


def delete(aid):
    shutil.rmtree(folder(aid))
    return {"ok": True}


def review(aid, b):
    d = folder(aid)
    if not (d / "report.json").exists():
        raise Fail(404, "No report for this take.")
    try:
        rv = reviews.read(b.get("text"), d.name)
    except ValueError as e:
        raise Fail(400, str(e))
    rv["by"] = b["by"] if b.get("by") in reviews.CHATS else "AI chat"
    store.save(d / "review.json", rv)
    return {"ok": True}


def context(aid, b):
    """Company and role can be added after the take, so marking still gets them."""
    d = folder(aid)
    rep = store.load(d / "report.json")
    if not rep:
        raise Fail(404, "No report for this take.")
    rep["question"] |= {k: str(b.get(k) or "").strip()[:n] for k, n in (("company", 80), ("role", 120)) if k in b}
    store.save(d / "report.json", rep)
    (d / "report.md").write_text(store.markdown(d.name), "utf-8")
    return rep["question"]


# ---------- the phone ----------
PHONE_EMOTION = {"installed": False, "running": False, "error": None, "pct": 0, "unavailable": True}
ATTEMPT = re.compile(r"^/api/attempts/([^/]+)(/review|/question)?$")


def route(method, path, body_json):
    """The JSON part of server.py's routes, for the phone. Returns (status, JSON text)."""
    b = json.loads(body_json) if body_json else {}
    try:
        if not isinstance(b, dict):
            raise Fail(400, "Expected a JSON object.")
        m = ATTEMPT.match(path)
        if path == "/api/state":
            out = state(PHONE_EMOTION)
        elif path == "/api/questions":
            out = remove_question(b) if method == "DELETE" else add_question(b)
        elif path == "/api/outline":
            out = outline(b)
        elif path == "/api/emotion":
            out = PHONE_EMOTION
        elif m and m[2]:
            out = review(m[1], b) if m[2] == "/review" else context(m[1], b)
        elif m:
            out = delete(m[1]) if method == "DELETE" else attempt(m[1])
        else:
            raise Fail(404, "Not found.")
        return 200, json.dumps(out, ensure_ascii=False)
    except Fail as e:
        return e.status, json.dumps({"detail": e.msg})


def phone_prepare(wav):
    """Step one of a phone take: the audio as 16 kHz float32 bytes, and where the speech is, for Whisper."""
    import voice
    audio = voice.read_wav(wav)
    return audio.tobytes(), json.dumps(analyze.speech_regions(audio))


def phone_take(meta_json, wav, words_json):
    """Step two: analyse with the words the phone heard. Returns (status, JSON text)."""
    try:
        meta = json.loads(meta_json)
        aid = take(question(meta), meta.get("face"), wav, words=analyze.tidy_words(json.loads(words_json)))
        return 200, json.dumps({"id": aid})
    except Fail as e:
        return e.status, json.dumps({"detail": e.msg})
