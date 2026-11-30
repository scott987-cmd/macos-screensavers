"""Render one of the Three.js screen savers with a browser and FFmpeg."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
PERIOD = 150


class SceneHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def scene_server():
    handler = partial(SceneHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def capture(args, directory):
    from playwright.sync_api import sync_playwright
    total = PERIOD * args.fps
    overlap = round(2.5 * args.fps) if args.scene == "GalaxySaver" else 0
    with scene_server() as base, sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--use-angle=metal", "--enable-gpu"])
        page = browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"{base}/scenes/{args.scene}/?record=1")
        page.wait_for_function("window.__recordReady === true", timeout=60000)
        if args.still_at is None:
            samples = ((i / args.fps, directory / f"f{i:06d}.jpg") for i in range(total + overlap))
        else:
            samples = [(args.still_at, args.output)]
        for index, (seconds, path) in enumerate(samples):
            page.evaluate("(seconds) => window.__renderAt(seconds)", seconds)
            page.screenshot(path=str(path), type="jpeg", quality=92)
            if errors:
                raise RuntimeError(errors[0])
            if args.still_at is None and index % 300 == 0:
                print(f"{index}/{total + overlap} frames", flush=True)
        browser.close()
    if args.still_at is not None:
        return
    if overlap:
        # The moving galaxy also contains transient novae and meteors.
        from PIL import Image
        for i in range(overlap):
            first = directory / f"f{i:06d}.jpg"
            with Image.open(directory / f"f{total+i:06d}.jpg") as tail, Image.open(first) as head:
                mixed = Image.blend(tail, head, i / overlap)
            mixed.save(first, quality=92)
    subprocess.run([
        "ffmpeg", "-nostdin", "-n", "-loglevel", "error", "-framerate", str(args.fps),
        "-i", str(directory / "f%06d.jpg"), "-frames:v", str(total),
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx265", "-crf", "20", "-tag:v", "hvc1",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", str(args.output)
    ], check=True)


if __name__ == "__main__":
    scenes = json.loads((ROOT / "catalog.json").read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", choices=[s for s in scenes if (ROOT / "scenes" / s / "index.html").is_file()])
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=3840)
    parser.add_argument("--height", type=int, default=2160)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--still-at", type=float, help="Capture a single JPEG at this time in seconds")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"File already exists: {args.output}")
    if args.width < 2 or args.height < 2 or args.fps < 1 or args.width % 2 or args.height % 2:
        parser.error("Use positive even dimensions and a positive frame rate.")
    if not (ROOT / "node_modules/three/build/three.module.js").exists():
        parser.error("Run npm ci in the repository root to install Three.js.")
    if args.still_at is not None and not 0 <= args.still_at <= PERIOD:
        parser.error("Choose a still time from 0 to 150 seconds.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        capture(args, Path(scratch))
