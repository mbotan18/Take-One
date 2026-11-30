"""Renders the Play icon and feature graphic from play/graphics/src with a headless Chrome or Edge.

  python play/render.py            (set TAKEONE_BROWSER to the browser's path if it is not found)
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = {"icon-512.png": ("icon.html", 512, 512), "feature-1024x500.png": ("feature.html", 1024, 500)}
GUESSES = [os.environ.get("TAKEONE_BROWSER"), shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chrome"),
           r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def main():
    browser = next((b for b in GUESSES if b and Path(b).exists()), None)
    if not browser:
        raise SystemExit("No Chrome or Edge found. Set TAKEONE_BROWSER.")
    with tempfile.TemporaryDirectory() as profile:
        for out, (src, w, h) in JOBS.items():
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                            f"--user-data-dir={profile}", f"--window-size={w},{h}", "--default-background-color=F7F5F0FF",
                            f"--screenshot={HERE / 'graphics' / out}", (HERE / "graphics" / "src" / src).as_uri()],
                           check=True, capture_output=True, timeout=60)
            print("wrote", out)
    try:  # Play asks for a 32-bit icon
        from PIL import Image
        Image.open(HERE / "graphics" / "icon-512.png").convert("RGBA").save(HERE / "graphics" / "icon-512.png")
    except ImportError:
        print("Pillow is not installed, so icon-512.png has no alpha channel. Play may ask for a 32-bit PNG.")


if __name__ == "__main__":
    main()
