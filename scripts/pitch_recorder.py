"""One-take camera recorder with a teleprompter, for the presentation part of the pitch (local only).

    python scripts/pitch_recorder.py            # opens http://127.0.0.1:8765 in your default browser

The page shows your camera beside the final script (PITCH_SCRIPT_6_MIN.md, V2 narration) as a scrolling
teleprompter. You only speak: no slides to advance. When you press Stop, the take is saved to
competition/video/pitch_talk_<date-time>.webm (never overwriting an earlier take), and the page builds the
presentation and the full pitch from it:

    build_pitch_presentation.py camera   -> slides synchronised to your speech, your audio unchanged
    build_pitch_video.py (pitch-cut)     -> the 1:52 demo + your presentation, at most 6:00, captions embedded

Nothing leaves this computer: the server listens on 127.0.0.1 only and writes only into competition/video/.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = Path(__file__).resolve().parent / "pitch_recorder" / "index.html"
VIDEO = ROOT / "competition" / "video"
DEMO = VIDEO / "take_2026-12-05T00-49-52" / "final.mp4"
MAX_UPLOAD = 4 * 1024**3
PY = sys.executable


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


STATE: dict = {"step": "idle", "log": []}


def build(take: Path) -> None:
    """Presentation from the take, then the full pitch; progress is shown on the page."""
    stamp = take.stem.removeprefix("pitch_talk_")
    pres, pitch = VIDEO / f"presentation_camera_{stamp}", VIDEO / f"pitch_{stamp}"
    steps = [
        ("syncing slides to your speech", [PY, str(ROOT / "scripts" / "build_pitch_presentation.py"), "camera",
                                           "--recording", str(take), "--out", str(pres)]),
        ("joining the demo and your presentation", [PY, str(ROOT / "scripts" / "build_pitch_video.py"), "--demo",
                                                    str(DEMO), "--talk", str(pres / "talk.mp4"), "--talk-srt",
                                                    str(pres / "talk_captions.srt"), "--out", str(pitch)]),
    ]
    for label, cmd in steps:
        STATE.update(step=label)
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        STATE["log"].append((r.stdout + r.stderr).strip())
        if r.returncode:
            STATE.update(step="failed", error=f"{label} failed; the take itself is saved at {take}")
            return
    STATE.update(step="done", pitch=str(pitch / "pitch_final.mp4"), timings=str(pres / "slide_timings.json"))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_: object) -> None:  # keep the console quiet
        pass

    def send(self, code: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/script":
            segs = load("build_pitch_presentation").segments()
            self.send(200, json.dumps([{"slide": n, "sentences": s} for n, s in segs]).encode())
        elif self.path == "/status":
            self.send(200, json.dumps(STATE).encode())
        else:
            self.send(404, b"{}")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/upload" or self.headers.get("Origin", "").split("//")[-1] not in {self.headers["Host"], ""}:
            return self.send(403, b'{"error":"refused"}')
        size = int(self.headers.get("Content-Length", 0))
        if not 0 < size <= MAX_UPLOAD:
            return self.send(413, b'{"error":"empty or too large"}')
        VIDEO.mkdir(parents=True, exist_ok=True)
        take = VIDEO / f"pitch_talk_{datetime.now():%Y-%m-%dT%H-%M-%S}.webm"
        with take.open("xb") as f:  # "x": never overwrite an earlier take
            left = size
            while left:
                chunk = self.rfile.read(min(left, 1 << 20))
                if not chunk:
                    break
                f.write(chunk)
                left -= len(chunk)
        STATE.clear()
        STATE.update(step="saved", take=str(take), log=[])
        if self.headers.get("X-Build", "1") == "1":
            threading.Thread(target=build, args=(take,), daemon=True).start()
        self.send(200, json.dumps({"take": str(take)}).encode())


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"Pitch recorder: {url}  (Ctrl+C to stop). Takes are saved in {VIDEO}")
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
