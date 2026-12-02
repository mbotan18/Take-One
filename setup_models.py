"""Fetches the open-source models for a source checkout. The packaged app ships with them already inside."""
import hashlib
import shutil
import ssl
import threading
import urllib.request
import zipfile

import paths

HF = "https://huggingface.co/Systran/faster-whisper-base.en/resolve/main/"
MP = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/"
VENDOR = paths.RES / "static" / "vendor"
WHISPER = paths.MODELS / "whisper-base.en"
FILES = {
    VENDOR / "vision_bundle.mjs": MP + "vision_bundle.mjs",
    VENDOR / "wasm/vision_wasm_internal.js": MP + "wasm/vision_wasm_internal.js",
    VENDOR / "wasm/vision_wasm_internal.wasm": MP + "wasm/vision_wasm_internal.wasm",
    VENDOR / "face_landmarker.task": "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
    **{WHISPER / f: HF + f for f in ("config.json", "tokenizer.json", "vocabulary.txt", "model.bin")},
}
# The Android app's engine (static/engine.js): Python in WebAssembly, and Whisper base.en as int8 ONNX with word timings.
# About 125 MB. Only the Android build needs these, so `python setup_models.py --phone` fetches them.
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/"
NPM = "https://cdn.jsdelivr.net/npm/"
ONNX = "https://huggingface.co/onnx-community/whisper-base.en_timestamped/resolve/fa239a41836c3305f6beec180e5940f3823ff5b8/"
ENGINE = VENDOR / "engine"
PHONE = {
    **{ENGINE / "pyodide" / f: PYODIDE + f for f in ("pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip",
                                                       "pyodide-lock.json", "numpy-2.2.5-cp313-cp313-pyemscripten_2025_0_wasm32.whl")},
    ENGINE / "transformers.min.js": NPM + "@huggingface/transformers@4.3.2/dist/transformers.min.js",
    **{ENGINE / "ort" / f: NPM + "onnxruntime-web@1.31.0-dev.20260914-8d85527a0/dist/" + f
       for f in ("ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm")},
    **{ENGINE / "models/whisper-base.en" / f: ONNX + f
       for f in ("config.json", "generation_config.json", "preprocessor_config.json", "tokenizer.json", "tokenizer_config.json",
                 "onnx/encoder_model_quantized.onnx", "onnx/decoder_model_merged_quantized.onnx")},
}
EMOTION = "https://zenodo.org/api/records/6221127/files/w2v2-L-robust-12.6bc4a7fd-1.1.0.zip/content"
EMOTION_MD5 = "76fef8c090addd7fcee60c64e9536ced"
EMOTION_BYTES = 609889780
_job = {"running": False, "error": None}


def tls():
    """python.org's Mac Python has no root certificates until you run its Install Certificates step, so use certifi's."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def get(url, dest):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print("downloading", dest.name, flush=True)
    part = dest.with_name(dest.name + ".part")
    with urllib.request.urlopen(url, context=tls()) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    part.replace(dest)


def install_emotion():
    out, z = paths.MODELS / "emotion.onnx", paths.MODELS / "emotion.zip"
    if paths.find_model("emotion.onnx"):
        return
    get(EMOTION, z)
    h = hashlib.md5()
    with z.open("rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    if h.hexdigest() != EMOTION_MD5:
        z.unlink()
        raise RuntimeError("the download was damaged, please try again")
    with zipfile.ZipFile(z) as a:
        name = next(n for n in a.namelist() if n.endswith(".onnx"))
        tmp = paths.MODELS / "emotion.part"
        with a.open(name) as src, tmp.open("wb") as dst:
            while chunk := src.read(1 << 20):
                dst.write(chunk)
        tmp.replace(out)
    z.unlink()


def emotion_status():
    part = paths.MODELS / "emotion.zip.part"
    done = part.stat().st_size if _job["running"] and part.exists() else 0
    return {"installed": paths.find_model("emotion.onnx") is not None, "running": _job["running"], "error": _job["error"],
            "pct": min(99, round(100 * done / EMOTION_BYTES))}


def emotion_start():
    if _job["running"] or paths.find_model("emotion.onnx"):
        return
    _job.update(running=True, error=None)

    def go():
        try:
            install_emotion()
            import analyze
            analyze.emotion_model.cache_clear()
        except Exception as e:
            _job["error"] = str(e)
        finally:
            _job["running"] = False

    threading.Thread(target=go, daemon=True).start()


if __name__ == "__main__":
    import sys
    for dest, url in (FILES | PHONE if "--phone" in sys.argv else FILES).items():
        get(url, dest)
    print("ready")
