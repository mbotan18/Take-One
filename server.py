import json
import mimetypes
import os
import shutil
import socket
import sys
import threading
import time
import webbrowser
from datetime import datetime

import uvicorn
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

import analyze
import frameworks
import paths
import results
import reviews
import setup_models
import store

for ext, kind in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".wasm", "application/wasm"), (".woff2", "font/woff2")):
    mimetypes.add_type(kind, ext)  # the Windows registry sometimes says otherwise

PORT = int(os.environ.get("TAKEONE_PORT", 8770))
ORIGINS = {f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"}
URL = f"http://localhost:{PORT}"
VIDEO = {"video/mp4": ".mp4", "audio/mp4": ".mp4"}
busy = threading.Lock()


async def body(req):
    try:
        d = await req.json()
        if not isinstance(d, dict):
            raise ValueError
        return d
    except ValueError:
        raise HTTPException(400, "Expected a JSON object.")


async def state(req):
    return JSONResponse({"questions": store.questions(), "attempts": store.attempts(), "competencies": list(store.COMPETENCIES),
                         "kinds": {k: v["label"] for k, v in frameworks.TYPES.items()}, "emotion": setup_models.emotion_status()})


async def questions(req):
    q = await body(req)
    if req.method == "DELETE":
        try:
            store.remove_question(q.get("text"), q.get("company", ""))
        except KeyError:
            raise HTTPException(404, "No such question.")
        return JSONResponse({"ok": True})
    try:
        return JSONResponse(store.add_question(q))
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e))


async def outline(req):
    try:
        q = store.clean_question(await body(req))
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e))
    return JSONResponse(frameworks.outline(q["kind"], q["text"]) | {"competency": q["competency"]})


def work(q, face, video, audio, ext):
    with busy:
        aid = store.new_attempt(q)
        d = store.ATTEMPTS / aid
        with (d / f"video{ext}").open("wb") as f:
            shutil.copyfileobj(video, f)
        wav = d / "audio.wav"
        with wav.open("wb") as f:
            shutil.copyfileobj(audio, f)
        store.save(d / "face.json", face or {})
        try:
            rep = analyze.analyze(wav, q["text"], q["kind"], q["limit"], face, q["company"])
        except Exception as e:
            raise HTTPException(422, f"Could not analyse this recording: {e}. It is kept in data/attempts/{aid}.")
        wav.unlink()
        rep |= {"question": q, "created": datetime.now().isoformat(timespec="seconds")}
        store.save(d / "report.json", rep)
        (d / "report.md").write_text(store.markdown(aid), "utf-8")
    return aid


async def take(req):
    async with req.form(max_part_size=32 << 20) as form:
        try:
            m = json.loads(form["meta"])
            q = store.clean_question(m["question"])
            video, audio = form["video"], form["audio"]
            ext = VIDEO.get((video.content_type or "").split(";")[0], ".webm")
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            raise HTTPException(400, f"Bad request: {e}")
        return JSONResponse({"id": await run_in_threadpool(work, q, m.get("face"), video.file, audio.file, ext)})


def folder(req):
    try:
        return store.attempt_dir(req.path_params["aid"])
    except KeyError:
        raise HTTPException(404, "No such take.")


async def attempt(req):
    d = folder(req)
    if req.method == "DELETE":
        shutil.rmtree(d)
        return JSONResponse({"ok": True})
    rep, rv = store.load(d / "report.json"), store.load(d / "review.json")
    if not rep:
        raise HTTPException(404, "No report for this take.")
    q = rep["question"]
    return JSONResponse({"id": d.name, "report": rep, "review": rv, "summary": results.summary(rep, rv),
                         "request": reviews.request(d.name), "outline": frameworks.outline(q["kind"], q["text"])})


async def review(req):
    d, b = folder(req), await body(req)
    if not (d / "report.json").exists():
        raise HTTPException(404, "No report for this take.")
    try:
        rv = reviews.read(b.get("text"), d.name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    rv["by"] = b["by"] if b.get("by") in reviews.CHATS else "AI chat"
    store.save(d / "review.json", rv)
    return JSONResponse({"ok": True})


async def context(req):
    """Company and role can be added after the take, so marking still gets them."""
    d, b = folder(req), await body(req)
    rep = store.load(d / "report.json")
    if not rep:
        raise HTTPException(404, "No report for this take.")
    rep["question"] |= {k: str(b.get(k) or "").strip()[:n] for k, n in (("company", 80), ("role", 120)) if k in b}
    store.save(d / "report.json", rep)
    (d / "report.md").write_text(store.markdown(d.name), "utf-8")
    return JSONResponse(rep["question"])


async def media(req):
    for f in folder(req).glob("video.*"):
        return FileResponse(f, media_type="video/mp4" if f.suffix == ".mp4" else "video/webm")
    raise HTTPException(404, "No video for this take.")


async def emotion(req):
    if req.method == "POST":
        setup_models.emotion_start()
    return JSONResponse(setup_models.emotion_status())


async def failed(req, exc):
    return JSONResponse({"detail": exc.detail}, exc.status_code)


class SameOrigin:
    """Blocks other websites from driving the app, and stops browsers caching old pages after an update."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        origin = dict(scope["headers"]).get(b"origin", b"").decode("latin-1")
        if scope["method"] not in ("GET", "HEAD") and origin not in ORIGINS:
            return await JSONResponse({"detail": "cross-site request blocked"}, 403)(scope, receive, send)

        async def tagged(msg):
            if msg["type"] == "http.response.start":
                fixed = scope["path"].startswith(("/vendor/", "/fonts/"))
                msg["headers"].append((b"cache-control", b"max-age=604800" if fixed else b"no-cache"))
            await send(msg)

        await self.app(scope, receive, tagged)


app = Starlette(routes=[
    Route("/api/state", state), Route("/api/questions", questions, methods=["POST", "DELETE"]),
    Route("/api/outline", outline, methods=["POST"]), Route("/api/analyze", take, methods=["POST"]),
    Route("/api/attempts/{aid}", attempt, methods=["GET", "DELETE"]), Route("/api/attempts/{aid}/review", review, methods=["POST"]),
    Route("/api/attempts/{aid}/question", context, methods=["POST"]), Route("/media/{aid}", media),
    Route("/api/emotion", emotion, methods=["GET", "POST"]),
    Mount("/", StaticFiles(directory=paths.RES / "static", html=True)),
], middleware=[Middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"]), Middleware(SameOrigin)],
    exception_handlers={HTTPException: failed})


def listening():
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def open_when_ready():
    for _ in range(300):
        if listening():
            return webbrowser.open(URL)
        time.sleep(0.1)


def main():
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):  # TakeOne.exe list | show | review ...
        import claude_tool
        return claude_tool.main()
    if listening():  # already running: just show it
        if "--no-open" not in sys.argv:
            webbrowser.open(URL)
        return
    threading.Thread(target=analyze.whisper, daemon=True).start()
    if "--no-open" not in sys.argv:
        threading.Thread(target=open_when_ready, daemon=True).start()
    print(f"Take One is running at {URL}\nClose this window to stop it.", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
