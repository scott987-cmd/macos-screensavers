"""Render an original camera loop or a single JPEG/PNG on a Metal-capable Mac."""

import argparse
import importlib
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SCENES = {
    "TideWatch": "coast",
    "RainTram": "street",
    "ReedFlight": "marsh",
    "DuneCaravan": "dunes",
    "ClayRally": "court",
    "LancetLight": "nave",
    "AlpineCable": "alpine",
    "KoiGarden": "pond",
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scene", choices=SCENES)
    p.add_argument("output", type=Path)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--still", type=float, metavar="SECONDS")
    p.add_argument("--renderer", type=Path, help="Reuse a compiled renderer binary")
    args = p.parse_args()
    if min(args.width, args.height, args.fps) < 1 or (
        args.still is None and (args.width % 2 or args.height % 2)
    ):
        p.error("Choose positive dimensions, even for H.264")
    formats = {".png", ".jpg", ".jpeg"} if args.still is not None else {".mp4"}
    if args.output.suffix.lower() not in formats:
        p.error("Use a PNG or JPEG for --still and an MP4 for a film")
    dst = args.output.resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    scene = importlib.import_module(SCENES[args.scene]).build()
    period = scene.duration
    count = period * args.fps if args.still is None else 1
    with tempfile.TemporaryDirectory(dir=dst.parent) as stage:
        folder = Path(stage)
        exe = args.renderer.resolve() if args.renderer else folder / "renderer"
        if not args.renderer:
            subprocess.run(
                [
                    "clang++",
                    "-std=c++17",
                    "-O2",
                    "-fobjc-arc",
                    ROOT / "renderer.mm",
                    "-framework",
                    "Metal",
                    "-framework",
                    "Foundation",
                    "-o",
                    exe,
                ],
                check=True,
            )
        vertices = np.concatenate(scene.vertices)
        triangles = np.concatenate(scene.indices).astype(np.uint32).reshape(-1, 3)
        vertices.tofile(folder / "vertices")
        triangles.tofile(folder / "indices")
        # Moving actors receive stage light and appear in each animated shadow map.
        # The diffuse bake only traces geometry fixed in world coordinates.
        tag = vertices[triangles[:, 0], 9:11]
        opaque_stage = (tag[:, 1] == 0) & ~np.isin(tag[:, 0], [3, 16, 21])
        triangles[opaque_stage].tofile(folder / "stage-indices")
        with (folder / "frames").open("wb") as f:
            # Paired aperture positions have zero centroid. Temporal samples span a 180-degree shutter.
            aperture = []
            for j in range(4):
                angle = j * 2.399963229728653
                sample = np.sqrt((j + 0.5) / 4) * np.array(
                    [np.cos(angle), np.sin(angle)]
                )
                aperture.extend([sample, -sample])
            for i in range(count):
                center = args.still if args.still is not None else i / args.fps
                for j, offset in enumerate(aperture):
                    shutter = ((j + 0.5) / len(aperture) - 0.5) * 0.5 / args.fps
                    f.write(
                        scene.frame(
                            ((center + shutter) / period) % 1,
                            args.width / args.height,
                            offset,
                        )
                    )
        rendered = folder / dst.name
        cmd = [
            exe,
            ROOT / "film.metal",
            folder,
            str(args.width),
            str(args.height),
            str(count),
            str(len(scene.groups)),
            str(scene.number),
            "-",
        ]
        ff = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgra",
            "-s",
            f"{args.width}x{args.height}",
            "-r",
            str(args.fps),
            "-i",
            "pipe:0",
            "-an",
        ]
        if args.still is None:
            ff += [
                "-vf",
                "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                "-c:v",
                "libx264",
                "-crf",
                "16",
                "-preset",
                "veryfast",
                "-threads",
                "4",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                "-movflags",
                "+faststart",
            ]
        else:
            ff += ["-frames:v", "1", "-q:v", "2"]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE) as gpu:
            try:
                encode = subprocess.Popen(ff + [rendered], stdin=gpu.stdout)
                gpu.stdout.close()
                if encode.wait() or gpu.wait():
                    raise RuntimeError(f"Could not render {args.scene}")
            finally:
                if gpu.poll() is None:
                    gpu.terminate()
        os.replace(rendered, dst)
    print(f"{args.scene}: {count} frames -> {dst}", flush=True)


if __name__ == "__main__":
    main()
