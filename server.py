import json
import mimetypes
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser

import uvicorn
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

import analyze
import paths
import service
import setup_models

for ext, kind in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".wasm", "application/wasm"), (".woff2", "font/woff2")):
    mimetypes.add_type(kind, ext)  # the Windows registry sometimes says otherwise

PORT = int(os.environ.get("TAKEONE_PORT", 8770))
ORIGINS = {f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"}
URL = f"http://localhost:{PORT}"
VIDEO = {"video/mp4": ".mp4", "audio/mp4": ".mp4"}
busy = threading.Lock()
# The Mac app has no window to close, so its server stops once no page has called for this many seconds (0: never).
IDLE = float(os.environ.get("TAKEONE_IDLE_EXIT") or (600 if paths.MAC_APP else 0))
seen = [time.monotonic()]


async def body(req):
    try:
        d = await req.json()
        if not isinstance(d, dict):
            raise ValueError
        return d
    except ValueError:
        raise HTTPException(400, "Expected a JSON object.")


def run(f, *a):
    try:
        return f(*a)
    except service.Fail as e:
        raise HTTPException(e.status, e.msg)


async def state(req):
    return JSONResponse(service.state(setup_models.emotion_status()))


async def questions(req):
    q = await body(req)
    return JSONResponse(run(service.remove_question if req.method == "DELETE" else service.add_question, q))


async def outline(req):
    return JSONResponse(run(service.outline, await body(req)))


def work(q, face, video, audio, ext):
    with busy, tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "audio.wav")
        with open(wav, "wb") as f:
            shutil.copyfileobj(audio, f)
        return run(service.take, q, face, wav, video, ext)


async def take(req):
    async with req.form(max_part_size=32 << 20) as form:
        try:
            m = json.loads(form["meta"])
            video, audio = form["video"], form["audio"]
            ext = VIDEO.get((video.content_type or "").split(";")[0], ".webm")
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            raise HTTPException(400, f"Bad request: {e}")
        q = run(service.question, m)
        return JSONResponse({"id": await run_in_threadpool(work, q, m.get("face"), video.file, audio.file, ext)})


async def attempt(req):
    aid = req.path_params["aid"]
    return JSONResponse(run(service.delete if req.method == "DELETE" else service.attempt, aid))


async def review(req):
    return JSONResponse(run(service.review, req.path_params["aid"], await body(req)))


async def context(req):
    """Company and role can be added after the take, so marking still gets them."""
    return JSONResponse(run(service.context, req.path_params["aid"], await body(req)))


async def media(req):
    for f in run(service.folder, req.path_params["aid"]).glob("video.*"):
        return FileResponse(f, media_type="video/mp4" if f.suffix == ".mp4" else "video/webm")
    raise HTTPException(404, "No video for this take.")


async def emotion(req):
    if req.method == "POST":
        setup_models.emotion_start()
    return JSONResponse(setup_models.emotion_status())


async def alive(req):
    """The page calls this every minute while it is open, so the Mac app's server keeps running."""
    return Response(status_code=204)


async def failed(req, exc):
    return JSONResponse({"detail": exc.detail}, exc.status_code)


class SameOrigin:
    """Blocks other websites from driving the app, and stops browsers caching old pages after an update."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        seen[0] = time.monotonic()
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
    Route("/api/emotion", emotion, methods=["GET", "POST"]), Route("/api/alive", alive),
    Mount("/", StaticFiles(directory=paths.RES / "static", html=True)),
], middleware=[Middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"]), Middleware(SameOrigin)],
    exception_handlers={HTTPException: failed})


def listening():
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def show():
    if sys.platform == "darwin":
        # Safari has not been tested, so use Chrome or Edge when installed. `open` needs no extra permission.
        for name in ("Google Chrome", "Microsoft Edge"):
            if subprocess.run(["open", "-a", name, URL], capture_output=True).returncode == 0:
                return
    webbrowser.open(URL)


def open_when_ready():
    for _ in range(300):
        if listening():
            return show()
        time.sleep(0.1)


def launch():
    """The Mac app has no window. Opening it starts the server in the background unless it is already running, shows
    the page and quits, so opening it again always brings the page back. The server stops by itself (IDLE)."""
    if not listening():
        paths.HOME.mkdir(parents=True, exist_ok=True)
        with open(paths.HOME / "takeone.log", "wb") as log:
            subprocess.Popen([sys.executable, *([] if paths.FROZEN else [__file__]), "--serve"], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                             start_new_session=True)
        for _ in range(600):
            if listening():
                break
            time.sleep(0.1)
    if "--no-open" not in sys.argv:
        show()


def serve():
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="warning"))

    def watch():
        while not server.should_exit:
            time.sleep(min(15, IDLE / 3))
            if time.monotonic() - seen[0] > IDLE and not busy.locked():
                server.should_exit = True

    if IDLE:
        threading.Thread(target=watch, daemon=True).start()
    server.run()


def main():
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):  # TakeOne.exe list | show | review ...
        import claude_tool
        return claude_tool.main()
    if paths.MAC_APP and "--serve" not in sys.argv:
        return launch()
    if listening():  # already running: just show it
        if "--no-open" not in sys.argv:
            show()
        return
    threading.Thread(target=analyze.whisper, daemon=True).start()
    if "--no-open" not in sys.argv and "--serve" not in sys.argv:
        threading.Thread(target=open_when_ready, daemon=True).start()
    stop = f"It stops by itself {IDLE / 60:.0f} minutes after you close the page." if IDLE else "Close this window to stop it."
    print(f"Take One is running at {URL}\n{stop}", flush=True)
    serve()


if __name__ == "__main__":
    main()
