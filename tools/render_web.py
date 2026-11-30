"""Render a browser scene with Chromium and FFmpeg."""
import base64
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


def capture_illustration(page, args, total):
    def jpeg(t):
        data = page.evaluate("""time => {
            window.__renderAt(time);
            return document.querySelector('canvas').toDataURL('image/jpeg', .95).split(',')[1];
        }""", t)
        return base64.b64decode(data)

    if args.still_at is not None:
        args.output.write_bytes(jpeg(args.still_at))
        return
    with tempfile.TemporaryDirectory(dir=args.output.parent) as staging:
        film = Path(staging) / "render.mp4"
        command = [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg",
            "-framerate", str(args.fps), "-i", "pipe:0", "-an", "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "17",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-movflags", "+faststart", str(film)
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                for index in range(total):
                    encoder.stdin.write(jpeg(index / args.fps))
                encoder.stdin.close()
                if encoder.wait():
                    raise RuntimeError("FFmpeg could not encode the illustration")
            except BaseException:
                encoder.kill()
                raise
        film.rename(args.output)


def capture(args, directory):
    from playwright.sync_api import sync_playwright
    total = args.seconds * args.fps
    overlap = round(2.5 * args.fps) if args.scene == "GalaxySaver" else 0
    with scene_server() as base, sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--use-angle=metal", "--enable-gpu"])
        page = browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        entry = "illustration.html" if args.archive else "index.html"
        page.goto(f"{base}/scenes/{args.scene}/{entry}?record=1")
        page.wait_for_function("window.__recordReady === true", timeout=60000)
        if args.illustration:
            capture_illustration(page, args, total)
            browser.close()
            return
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
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--fps", type=int)
    parser.add_argument("--still-at", type=float, help="Capture a single JPEG at this time in seconds")
    parser.add_argument("--illustration", action="store_true", help="Render the archived v1.1 illustration of a cinematic scene")
    args = parser.parse_args()
    scene = scenes[args.scene]
    args.archive = "illustration" in scene
    if args.archive and not args.illustration:
        tool = "procedural/render.py" if scene["renderer"] == "procedural" else "cinema/finish.py"
        parser.error(f"The current film uses {tool}. Use --illustration for the v1.1 artwork.")
    if args.illustration and not args.archive:
        parser.error("--illustration applies to the ten scenes with archived v1.1 artwork.")
    if args.archive:
        scene = scene["illustration"]
    args.seconds = scene.get("seconds", PERIOD)
    args.illustration = scene.get("renderer") == "canvas"
    for key, default in [("width", 3840), ("height", 2160), ("fps", 30)]:
        if getattr(args, key) is None:
            setattr(args, key, scene.get(key, default))
    if args.output.exists():
        parser.error(f"File already exists: {args.output}")
    if args.width < 2 or args.height < 2 or args.fps < 1 or args.width % 2 or args.height % 2:
        parser.error("Use positive even dimensions and a positive frame rate.")
    if not args.illustration and not (ROOT / "node_modules/three/build/three.module.js").exists():
        parser.error("Run npm ci in the repository root to install Three.js.")
    if args.still_at is not None and not 0 <= args.still_at <= args.seconds:
        parser.error(f"Choose a still time from 0 to {args.seconds} seconds.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        capture(args, Path(scratch))
