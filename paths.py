"""Where things live, for a source checkout and for the packaged app."""
import os
import sys
import types
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
RES = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))  # shipped, read-only
MAC_APP = FROZEN and sys.platform == "darwin"
# The Mac app's bundle is read-only (and macOS may run it from a temporary copy), so its data goes in Application Support.
HOME = Path(os.environ.get("TAKEONE_HOME") or (Path.home() / "Library" / "Application Support" / "Take One" if MAC_APP
                                               else Path(sys.executable).parent if FROZEN else RES))  # yours, writable
DATA = HOME / "data"
MODELS = HOME / "models"


def find_model(name):
    for base in (MODELS, RES / "models"):
        if (base / name).exists():
            return base / name
    return None


def slim():
    """faster-whisper imports PyAV and huggingface_hub for features this app never uses (decoding, downloading).
    Standing in for them when they are not installed saves about 90 MB."""
    for name in ("av", "huggingface_hub"):
        try:
            __import__(name)
        except ImportError:
            sys.modules[name] = types.ModuleType(name)
