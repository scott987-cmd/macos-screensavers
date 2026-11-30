"""Build a universal macOS screen saver from a catalog entry and its rendered film."""
import argparse
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def build(name, scene, video, output, *, poster=None):
    output.mkdir(parents=True, exist_ok=True)
    destination = output / (name + ".saver")
    if destination.exists():
        raise SystemExit(f"Already exists: {destination}. Choose a fresh output directory.")
    with tempfile.TemporaryDirectory(dir=output) as staging:
        bundle = Path(staging) / destination.name
        contents = bundle / "Contents"
        resources = contents / "Resources"
        resources.mkdir(parents=True)
        (contents / "MacOS").mkdir()

        subprocess.run([
            "clang", "-arch", "arm64", "-arch", "x86_64", "-mmacosx-version-min=12.0",
            "-O2", "-fobjc-arc", "-bundle", "-DSAVER_VIEW_CLASS=" + scene["principal"],
            str(ROOT / "native/VideoSaverView.m"), "-framework", "Cocoa",
            "-framework", "ScreenSaver", "-framework", "AVFoundation",
            "-framework", "QuartzCore", "-o", str(contents / "MacOS" / name)
        ], check=True)
        info = dict(
            CFBundleDevelopmentRegion="en", CFBundleInfoDictionaryVersion="6.0",
            CFBundleDisplayName=f"{scene['title']} · {name}", CFBundleName=name,
            CFBundleIdentifier=scene["bundle_id"], CFBundleExecutable=name,
            CFBundlePackageType="BNDL", CFBundleVersion=str(scene["build"]),
            CFBundleShortVersionString=f"{scene['build']}.0",
            NSPrincipalClass=scene["principal"], LSMinimumSystemVersion="12.0",
        )
        (contents / "Info.plist").write_bytes(plistlib.dumps(info))
        shutil.copyfile(video, resources / "Flight.mp4")
        shutil.copyfile(poster if poster is not None else ROOT / "previews" / (name + ".jpg"), resources / "Poster.jpg")
        shutil.copyfile(ROOT / "LICENSE", resources / "LICENSE.txt")
        subprocess.run([
            "sips", "-Z", "280", str(resources / "Poster.jpg"), "-s", "format", "tiff",
            "--out", str(resources / "thumbnail.tiff")
        ], stdout=subprocess.DEVNULL, check=True)
        subprocess.run(["codesign", "--force", "--sign", "-", "--timestamp=none", str(bundle)], check=True)
        subprocess.run(["codesign", "--verify", "--strict", str(bundle)], check=True)
        bundle.rename(destination)
    print(destination)


if __name__ == "__main__":
    catalog = json.loads((ROOT / "catalog.json").read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", choices=catalog)
    parser.add_argument("--video", type=Path, required=True, help="Rendered MP4 for the selected scene")
    parser.add_argument("--output", type=Path, default=Path("dist"))
    args = parser.parse_args()
    if not args.video.is_file():
        parser.error(f"Video file not found: {args.video}")
    build(args.scene, catalog[args.scene], args.video, args.output)
