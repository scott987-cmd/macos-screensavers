"""Finish a 24 fps shot as a silent, looping H.264 film. See cinema/README.md."""

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

import cv2
import numpy as np

FPS = 24
BASE = Path(__file__).resolve().parent


def probe(path):
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError(f"Could not read {path}")
    fields = [
        cv2.CAP_PROP_FRAME_COUNT,
        cv2.CAP_PROP_FRAME_WIDTH,
        cv2.CAP_PROP_FRAME_HEIGHT,
    ]
    count, width, height = (round(capture.get(k)) for k in fields)
    rate = capture.get(cv2.CAP_PROP_FPS)
    capture.release()
    if abs(rate - FPS) > 0.01 or (width, height) != (1920, 1080) or count < FPS * 3:
        raise ValueError(
            f"Expected 1920x1080 at 24 fps; found {width}x{height} at {rate:g} fps"
        )
    return count


def choose_edit(source, overlap):
    """Search near the head and tail for similar composition and motion."""
    capture = cv2.VideoCapture(str(source))
    thumbnails = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        thumbnails.append(
            cv2.resize(frame, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)
        )
    capture.release()
    frames = np.array(thumbnails)
    length = len(frames)
    margin = min(35, length // 8)
    offsets = np.arange(0, overlap, 3)
    best = None
    for start in range(0, margin + 1, 2):
        head = frames[start + offsets]
        for end in range(length - margin, length + 1, 2):
            tail = frames[end - overlap + offsets]
            contrast = np.abs(head - tail).mean()
            movement = np.abs(np.diff(head, axis=0) - np.diff(tail, axis=0)).mean()
            lost = start + length - end
            score = float(contrast + 0.55 * movement + 0.035 * lost)
            if best is None or score < best[0]:
                best = score, start, end
    _, start, end = best
    return {"start": start, "end": end, "overlap": overlap, "transition": "flow"}


def motion_blend(tail, head, weight):
    """Register both sides at an intermediate time before changing exposure."""
    if weight <= 0:
        return tail
    if weight >= 1:
        return head
    height, width = tail.shape[:2]
    size = (480, 270)

    def luminance(frame):
        return cv2.cvtColor(
            cv2.resize(frame, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY
        )

    a, b = luminance(tail), luminance(head)

    def field(a, b):
        flow = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 5, 25, 5, 7, 1.4, 0)
        flow = cv2.GaussianBlur(flow, (0, 0), 1.6)
        flow[:, :, 0] = np.clip(flow[:, :, 0], -45, 45) * width / size[0]
        flow[:, :, 1] = np.clip(flow[:, :, 1], -30, 30) * height / size[1]
        return cv2.resize(flow, (width, height), interpolation=cv2.INTER_LINEAR)

    yy, xx = np.mgrid[:height, :width].astype(np.float32)

    def warp(frame, flow, amount):
        return cv2.remap(
            frame,
            xx - flow[:, :, 0] * amount,
            yy - flow[:, :, 1] * amount,
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT101,
        )

    outgoing = warp(tail, field(a, b), weight)
    incoming = warp(head, field(b, a), 1 - weight)
    return cv2.addWeighted(outgoing, 1 - weight, incoming, weight, 0)


@contextmanager
def video_writer(destination):
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgr24",
        "-video_size",
        "1920x1080",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-map_metadata",
        "-1",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-threads",
        "4",
        "-crf",
        "16",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(destination),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        try:
            yield proc.stdin
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg could not encode the film")
        except BaseException:
            proc.kill()
            raise


def cut_in(source, destination, edit):
    """Cut on movement to a closer framing and wrap inside the continuous wide shot."""
    start, end = edit["start"], edit["end"]
    first, last = edit["detail"]
    cx, cy = edit["center"]
    zoom = edit["zoom"]
    width = round(1920 / zoom / 2) * 2
    height = round(1080 / zoom / 2) * 2
    x = max(0, min(1920 - width, round(cx * 1920 - width / 2)))
    y = max(0, min(1080 - height, round(cy * 1080 - height / 2)))
    roll = edit["roll"]
    if not (start <= first < last <= end and start < roll < end):
        raise ValueError("Cut points outside source range")
    boundaries = sorted({start, end, first, last, roll})
    pieces = list(pairwise(boundaries))
    pieces = [span for span in pieces if span[0] >= roll] + [
        span for span in pieces if span[0] < roll
    ]
    chains = []
    for i, (a, b) in enumerate(pieces):
        chain = f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS"
        if a >= first and b <= last:
            chain += f",crop={width}:{height}:{x}:{y},scale=1920:1080:flags=lanczos"
        chains.append(chain + f",setsar=1[s{i}]")
    seq = "".join(f"[s{i}]" for i in range(len(pieces)))
    chains.append(seq + f"concat=n={len(pieces)}:v=1:a=0,settb=expr=1/24,setpts=N[v]")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(source),
            "-filter_complex",
            ";".join(chains),
            "-map",
            "[v]",
            "-r",
            "24",
            "-fps_mode",
            "cfr",
            "-an",
            "-map_metadata",
            "-1",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-movflags",
            "+faststart",
            str(destination),
        ],
        check=True,
    )


def camera_return(source, destination, edit):
    """A gliding architectural camera comes gently to rest and retraces its path."""
    start, end = edit["start"], edit["end"]
    count = edit["frames"]
    capture = cv2.VideoCapture(str(source))

    @lru_cache(maxsize=2)
    def block(number):
        first = number * 12
        capture.set(cv2.CAP_PROP_POS_FRAMES, first)
        frames = []
        for _ in range(first, min(first + 12, end)):
            ok, frame = capture.read()
            if not ok:
                raise EOFError("Incomplete camera shot")
            frames.append(frame)
        return frames

    def get(index):
        return block(index // 12)[index % 12]

    def eased(value):
        margin = 0.10
        if value > 1 - margin:
            return 1 - eased(1 - value)
        if value >= margin:
            return value
        t = value / margin
        return margin * t * t * (2 - t)

    try:
        with video_writer(destination) as stream:
            for i in range(count):
                phase = ((i + edit["roll"]) % count) / count
                t = eased(1 - abs(2 * phase - 1))
                at = start + (end - 1 - start) * t
                low = math.floor(at)
                weight = at - low
                frame = get(low)
                if weight > 0.001 and low + 1 < end:
                    frame = cv2.addWeighted(frame, 1 - weight, get(low + 1), weight, 0)
                stream.write(frame.tobytes())
    finally:
        block.cache_clear()
        capture.release()


def encode(source, destination, edit):
    total = probe(source)
    start, end, overlap = (edit[k] for k in ("start", "end", "overlap"))
    if not (0 <= start < end <= total and 0 <= overlap < (end - start) // 2):
        raise ValueError(f"Invalid edit {edit} for {total} frames")
    if edit["transition"] == "return":
        return camera_return(source, destination, edit)
    if edit["transition"] == "cut-in":
        return cut_in(source, destination, edit)
    if not overlap:
        if start != 0 or end != total:
            raise ValueError("A periodic master must use its entire frame range")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-i",
                str(source),
                "-an",
                "-map",
                "0:v:0",
                "-map_metadata",
                "-1",
                "-c:v",
                "copy",
                "-movflags",
                "+faststart",
                str(destination),
            ],
            check=True,
        )
        return
    capture = cv2.VideoCapture(str(source))
    capture.set(cv2.CAP_PROP_POS_FRAMES, start)

    def read():
        ok, frame = capture.read()
        if not ok:
            raise EOFError(f"Unexpected end of {source}")
        return frame

    head = [read() for _ in range(overlap)]
    try:
        with video_writer(destination) as stream:
            for _ in range(start + overlap, end - overlap):
                stream.write(read().tobytes())
            for number, first in enumerate(head):
                w = number / (overlap - 1)
                w = w * w * (3 - 2 * w)
                last = read()
                if edit["transition"] == "dissolve":
                    frame = cv2.addWeighted(last, 1 - w, first, w, 0)
                else:
                    frame = motion_blend(last, first, w)
                stream.write(frame.tobytes())
    finally:
        capture.release()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scene")
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--suggest",
        action="store_true",
        help="Print suggested edit frames without encoding",
    )
    p.add_argument(
        "--overlap", type=int, default=20, help="Transition length for --suggest"
    )
    args = p.parse_args()
    if args.suggest:
        if args.overlap < 4 or args.overlap > FPS * 2:
            p.error("Choose an overlap between 4 and 48 frames")
        print(json.dumps(choose_edit(args.source, args.overlap)))
    else:
        edit = json.loads((BASE / "edits.json").read_text())[args.scene]
        if args.output.exists():
            p.error(f"Output already exists: {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as stage:
            film = Path(stage) / "film.mp4"
            encode(args.source, film, edit)
            shutil.move(film, args.output)
