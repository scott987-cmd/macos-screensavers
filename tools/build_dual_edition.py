"""Combine the v1.4 code and v1.2 video editions into 16 co-installable macOS savers."""

import argparse
import json
import plistlib
import shutil
import tempfile
from copy import copy
from pathlib import Path
from zipfile import ZipFile

from build import ROOT, build


def save_bundle(archive, bundle):
    for path in sorted(bundle.rglob("*")):
        if path.is_file():
            archive.write(
                path, "HappyHorse-Video/" + path.relative_to(bundle.parent).as_posix()
            )


def combine(code_path, model_path, destination):
    catalog = json.loads((ROOT / "catalog.json").read_text())
    names = [
        name for name, scene in catalog.items() if scene.get("renderer") == "procedural"
    ]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        staging = Path(scratch)
        result = staging / "both.zip"
        with (
            ZipFile(code_path) as code,
            ZipFile(model_path) as model,
            ZipFile(result, "w") as out,
        ):
            for name in names:
                contents = f"{name}.saver/Contents/"
                meta = plistlib.loads(code.read(contents + "Info.plist"))
                original = plistlib.loads(model.read(contents + "Info.plist"))
                if original["CFBundleIdentifier"] != meta["CFBundleIdentifier"]:
                    raise ValueError(f"Source editions do not match for {name}")
                # Preserve every byte, mode and signature of the public code bundle.
                for member in code.infolist():
                    if member.filename.startswith(contents):
                        target = copy(member)
                        target.filename = "Astra-Code/" + member.filename
                        out.writestr(target, code.read(member))
                # A distinct filename, bundle ID and Objective-C class allow simultaneous installation.
                movie_name = name + "Film"
                scene = dict(
                    catalog[name],
                    principal=movie_name + "SaverView",
                    bundle_id=original["CFBundleIdentifier"] + ".film",
                    title=catalog[name]["title"] + "（视频模型）",
                    build=int(original["CFBundleVersion"]),
                )
                movie = staging / "movie.mp4"
                poster = staging / "poster.jpg"
                for filename, output in [("Flight.mp4", movie), ("Poster.jpg", poster)]:
                    with (
                        model.open(contents + "Resources/" + filename) as source,
                        output.open("wb") as target,
                    ):
                        shutil.copyfileobj(source, target)
                build(movie_name, scene, movie, staging, poster=poster)
                save_bundle(out, staging / (movie_name + ".saver"))
        result.replace(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "code", type=Path, help="Procedural-Screensavers.zip from v1.4.0"
    )
    parser.add_argument(
        "model", type=Path, help="Cinematic-Screensavers.zip from v1.2.0"
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    combine(args.code, args.model, args.output)
