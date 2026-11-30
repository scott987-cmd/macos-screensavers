"""Cut the two published screen saver editions into a captioned portrait film."""

import argparse
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont
from score import soundtrack

WIDTH, HEIGHT, FPS = 1080, 1440, 24
BG = (15, 19, 21, 255)
PAPER = "#f4f0e8"
MUTED = "#b6bdbb"
COPPER = "#efb182"
BLUE = "#9ed5e1"
FONTS = Path("/System/Library/Fonts")


@dataclass(frozen=True)
class Shot:
    scene: str
    title: str
    style: str
    seconds: float
    code_start: float
    film_start: float
    lines: tuple[str, str]


SHOTS = [
    Shot(
        "KoiGarden",
        "离视频模型还有多远？",
        "",
        4,
        0.25,
        0.05,
        ("先看锦鲤转身时，鳞片上的光。", "八组同题 Mac 屏保，上下原速播放"),
    ),
    Shot(
        "TideWatch",
        "潮汐灯塔",
        "海面低机位",
        6.5,
        0.7,
        0.1,
        ("同样是灯塔，先看浪头撞礁。", "上方还能辨出波列，下方的白浪已经碎成了水雾。"),
    ),
    Shot(
        "RainTram",
        "雨巷电车",
        "街头夜景",
        5,
        0.65,
        0.5,
        ("两辆车都把暖光投进雨夜。", "上方倒影边界整齐，下方的光被积水打散。"),
    ),
    Shot(
        "DuneCaravan",
        "沙海驼铃",
        "斜向航拍",
        5,
        3.2,
        1,
        (
            "代码已经能用一列小小的驼队交代尺度。",
            "再看远处，上方的沙脊重复得更规律。",
        ),
    ),
    Shot(
        "AlpineCable",
        "雪岭索道",
        "高山横移",
        5,
        5.6,
        0.9,
        ("红色吊厢在两片山谷里都很小。", "下方雪面被裸岩切开，山脊的层次更复杂。"),
    ),
    Shot(
        "LancetLight",
        "彩窗午后",
        "建筑推镜",
        5.5,
        5.8,
        0.6,
        ("看窗，也看它脚下那块石板。", "上方的彩光落点，可以回到代码里重新打光。"),
    ),
    Shot(
        "ClayRally",
        "红土对打",
        "贴地慢动作",
        6,
        0.55,
        0.45,
        ("上方能逐帧重算球的落点和压缩。", "下方球一触地，细土就在球后散成扇形。"),
    ),
    Shot(
        "ReedFlight",
        "苇洲飞鹤",
        "黑白长焦",
        6,
        0.4,
        0.45,
        ("把目光放在最外侧的几根飞羽上。", "上方羽片成排起落，下方翼尖张合更不规则。"),
    ),
    Shot(
        "KoiGarden",
        "锦鲤回游",
        "水下近摄",
        7,
        0.4,
        0.15,
        ("两条鱼转身时，差别最容易看清。", "下方的鳞片逐片接光，上方的色斑更成块。"),
    ),
    Shot(
        "LancetLight",
        "差距藏在水花和翼尖里。",
        "",
        5,
        12.0,
        5.0,
        ("两套 Mac 屏保已开源，可以同时安装。", "scott987-cmd/macos-screensavers"),
    ),
]


@cache
def font(family, size):
    file, index = {
        "serif": ("Supplemental/Songti.ttc", 1),
        "sans": ("Hiragino Sans GB.ttc", 0),
        "bold": ("Hiragino Sans GB.ttc", 2),
        "latin": ("Supplemental/DIN Alternate Bold.ttf", 0),
    }[family]
    return ImageFont.truetype(FONTS / file, size=size, index=index)


def text(draw, pos, words, family, size, color, anchor="lt"):
    face = font(family, size)
    bounds = draw.textbbox(pos, words, font=face, anchor=anchor)
    if bounds[0] < 0 or bounds[2] > WIDTH or bounds[1] < 0 or bounds[3] > HEIGHT:
        raise ValueError(f"Caption does not fit: {words}")
    draw.text(pos, words, fill=color, font=face, anchor=anchor)


def plate(shot, index):
    bookend = index in (0, len(SHOTS) - 1)
    width, height = (960, 540) if bookend else (1024, 576)
    x = (WIDTH - width) // 2
    y1, y2 = (194, 746) if bookend else (114, 704)
    img = Image.new("RGBA", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    if bookend:
        if index == 0:
            text(draw, (60, 27), "GPT-6.2 Astra  /  纯代码影像", "bold", 31, COPPER)
            text(draw, (60, 84), shot.title, "serif", 78, PAPER)
        else:
            text(draw, (60, 27), "八组 Mac 屏保  /  作品对照", "sans", 31, COPPER)
            text(draw, (60, 84), shot.title, "serif", 72, PAPER)
    else:
        text(draw, (42, 25), shot.title, "serif", 63, PAPER)
        text(draw, (335, 50), shot.style, "sans", 31, MUTED)
        text(draw, (1039, 39), f"{index:02d}  /  08", "latin", 37, COPPER, "rt")
    for y, english, label, color in [
        (y1, "GPT-6.2 Astra", "代码渲染", COPPER),
        (y2, "HappyHorse 1.1", "视频生成", BLUE),
    ]:
        draw.rectangle((x, y, x + width - 1, y + height - 1), fill=(0, 0, 0, 0))
        # A localized scrim keeps attribution legible over white plumage and snow.
        draw.rounded_rectangle(
            (x + 13, y + 13, x + 422, y + 68), 4, fill=(11, 17, 19, 215)
        )
        draw.rectangle((x + 22, y + 24, x + 26, y + 56), fill=color)
        text(draw, (x + 38, y + 24), english, "latin", 37, PAPER)
        text(draw, (x + 274, y + 27), label, "bold", 29, color)
    if index == 0:
        text(draw, (60, 1318), shot.lines[0], "bold", 40, PAPER)
        text(draw, (60, 1375), shot.lines[1], "sans", 31, MUTED)
    elif index == len(SHOTS) - 1:
        text(draw, (60, 1317), shot.lines[0], "bold", 37, PAPER)
        text(draw, (60, 1374), shot.lines[1], "latin", 37, COPPER)
    else:
        text(draw, (40, 1312), shot.lines[0], "bold", 40, PAPER)
        text(draw, (40, 1373), shot.lines[1], "sans", 35, MUTED)
    return img, (x, y1, y2, width, height)


def ffmpeg(*args):
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            *map(str, args),
        ],
        check=True,
    )


def extract_films(bundle, work):
    with ZipFile(bundle) as archive:
        for name in sorted({s.scene for s in SHOTS}):
            for suffix, path in [
                ("code", f"Astra-Code/{name}.saver"),
                ("model", f"HappyHorse-Video/{name}Film.saver"),
            ]:
                with (
                    archive.open(path + "/Contents/Resources/Flight.mp4") as source,
                    (work / f"{name}-{suffix}.mp4").open("wb") as output,
                ):
                    shutil.copyfileobj(source, output)


def edit(bundle, dest, poster=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        work = Path(folder)
        extract_films(bundle, work)
        segments = []
        for i, shot in enumerate(SHOTS):
            ink, (x, y1, y2, w, h) = plate(shot, i)
            ink.save(work / "type.png")
            segment = work / f"{i:02d}.mp4"
            # Both full 16:9 frames use identical scale and run at the screen saver's original speed.
            filters = (
                f"[0:v]scale={w}:{h}:flags=lanczos,setsar=1,pad={WIDTH}:{HEIGHT}:{x}:{y1}[top];"
                f"[1:v]scale={w}:{h}:flags=lanczos,setsar=1[lower];"
                f"[top][lower]overlay={x}:{y2}[pair];[pair][2:v]overlay=0:0,format=yuv420p[shot]"
            )
            ffmpeg(
                "-ss",
                shot.code_start,
                "-i",
                work / f"{shot.scene}-code.mp4",
                "-ss",
                shot.film_start,
                "-i",
                work / f"{shot.scene}-model.mp4",
                "-i",
                work / "type.png",
                "-filter_complex",
                filters,
                "-map",
                "[shot]",
                "-frames:v",
                round(shot.seconds * FPS),
                "-an",
                "-c:v",
                "libx264",
                "-profile:v",
                "high",
                "-level:v",
                "4.1",
                "-g",
                48,
                "-crf",
                18,
                "-maxrate",
                "12M",
                "-bufsize",
                "22M",
                "-preset",
                "fast",
                "-threads",
                5,
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                segment,
            )
            segments.append(f"file '{segment.name}'\n")
        (work / "reel.txt").write_text("".join(segments))
        soundtrack(work / "score.wav", [(s.scene, s.seconds) for s in SHOTS])
        ffmpeg(
            "-f",
            "concat",
            "-safe",
            0,
            "-i",
            work / "reel.txt",
            "-i",
            work / "score.wav",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-bsf:v",
            "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            work / "reel.mp4",
        )
        if poster:
            poster.parent.mkdir(parents=True, exist_ok=True)
            ffmpeg("-ss", 1, "-i", work / "reel.mp4", "-frames:v", 1, "-q:v", 2, poster)
        (work / "reel.mp4").replace(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--poster", type=Path)
    args = parser.parse_args()
    edit(args.bundle, args.output, args.poster)
