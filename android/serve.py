"""Preview the Android app in a desktop browser: the same page and engine, with no Python server behind them.

  python setup_models.py --phone
  python android/serve.py [PORT]        then open http://phone.localhost:8791

Serves static/ and the Python files the engine runs, with the isolation headers the Android app sends so
Whisper can use several threads. Standard library only. Listens on this computer only.
"""
import http.server
import mimetypes
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"
PY = {f"/py/{n}.py": ROOT / f"{n}.py" for n in ("paths", "voice", "frameworks", "results", "store", "reviews", "analyze", "service")}
EXTRA = os.environ.get("TAKEONE_PREVIEW_EXTRA")  # a folder served at /_t/, for test rigs
for ext, kind in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".wasm", "application/wasm"),
                  (".woff2", "font/woff2"), (".onnx", "application/octet-stream"), (".whl", "application/zip")):
    mimetypes.add_type(kind, ext)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(STATIC), **k)

    def translate_path(self, path):
        clean = path.split("?")[0].split("#")[0]
        if clean in PY:
            return str(PY[clean])
        if EXTRA and clean.startswith("/_t/"):
            return str(Path(EXTRA) / Path(clean[4:]).name)
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
    print(f"Phone preview at http://phone.localhost:{port}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
